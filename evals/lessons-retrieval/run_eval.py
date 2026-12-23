#!/usr/bin/env python3
"""Lessons retrieval eval: deterministic ranking + real LLM rerank rounds.

Deterministic: calls phper666-teamflow-lesson-deposit/scripts/lessons_tool.py find
for every golden query and computes P@1 / P@3 / Recall@3 / MRR and no-match FP.

LLM rerank: feeds deterministic top-N candidates to a real `opencode run`
standalone session and evaluates selected IDs (precision/recall/F1/no-match)
across multiple rounds and repeats.

Usage:
  python3 evals/lessons-retrieval/run_eval.py --mode deterministic
  python3 evals/lessons-retrieval/run_eval.py --mode llm --runs 3 --jobs 3
  python3 evals/lessons-retrieval/run_eval.py --mode all --runs 3 --jobs 3
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOL = ROOT / "core" / "skills" / "phper666-teamflow-lesson-deposit" / "scripts" / "lessons_tool.py"
GOLDEN = HERE / "golden_queries.json"
FIXTURE = HERE / "fixtures" / "project"


def extract_answer(stdout: str) -> str:
    texts: list[str] = []
    for line in stdout.splitlines():
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get("type") == "text":
            texts.append(obj.get("part", {}).get("text", ""))
    return "".join(texts)


def parse_json_answer(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            raise
        return json.loads(text[start : end + 1])


def run_find(query: dict[str, Any], limit: int) -> list[dict[str, Any]]:
    cmd = [
        sys.executable,
        str(TOOL),
        "find",
        "--repo",
        str(FIXTURE),
        "--module",
        query.get("module", ""),
        "--text",
        query.get("text", ""),
        "--limit",
        str(limit),
        "--json",
    ]
    if query.get("paths"):
        cmd += ["--paths", ",".join(query["paths"])]
    if query.get("deps"):
        cmd += ["--deps", ",".join(query["deps"])]
    cp = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(cp.stdout)
    return data.get("results", [])


def score_ids(
    returned: list[str], expected: list[str], k: int | None = None
) -> dict[str, Any]:
    exp = set(expected)
    pred = list(returned[:k] if k else returned)
    if not exp:
        return {
            "expected_empty": True,
            "returned": len(pred),
            "no_match_ok": len(pred) == 0,
            "false_positives": len(pred),
        }
    hits = [x for x in pred if x in exp]
    top1_ok = bool(pred and pred[0] in exp)
    precision = len(hits) / len(pred) if pred else 0.0
    recall = len(hits) / len(exp)
    mrr = 0.0
    for idx, item in enumerate(pred, 1):
        if item in exp:
            mrr = 1.0 / idx
            break
    return {
        "expected_empty": False,
        "returned": len(pred),
        "hits": len(hits),
        "expected": len(exp),
        "top1_ok": top1_ok,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "mrr": round(mrr, 3),
    }


def aggregate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    nonempty = [r for r in rows if not r["expected_empty"]]
    empty = [r for r in rows if r["expected_empty"]]

    def avg(key: str, items: list[dict[str, Any]]) -> float:
        vals = [float(x.get(key, 0)) for x in items]
        return round(sum(vals) / len(vals), 3) if vals else 0.0

    return {
        "queries": len(rows),
        "nonempty_queries": len(nonempty),
        "empty_queries": len(empty),
        "top1_accuracy": avg(
            "top1_ok", [{"top1_ok": int(x["top1_ok"])} for x in nonempty]
        ),
        "precision_at_3": avg(
            "precision", [{"precision": x["precision_at_3"]} for x in nonempty]
        )
        if nonempty and "precision_at_3" in nonempty[0]
        else None,
        "precision": avg("precision", nonempty),
        "recall": avg("recall", nonempty),
        "mrr": avg("mrr", nonempty),
        "no_match_fp_rate": avg(
            "false_positives",
            [{"false_positives": 1 if x["false_positives"] > 0 else 0} for x in empty],
        )
        if empty
        else None,
    }


def mode_deterministic(limit: int = 10) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    rows: list[dict[str, Any]] = []
    round_summaries: dict[str, Any] = {}
    for rnd in golden["rounds"]:
        rrows = []
        for q in rnd["queries"]:
            results = run_find(q, limit)
            ids = [r["id"] for r in results]
            top3 = ids[:3]
            s3 = score_ids(top3, q.get("expected", []))
            s_all = score_ids(ids, q.get("expected", []))
            row = {
                "round": rnd["id"],
                "query": q,
                "returned_ids": ids,
                "returned_top3": top3,
                "scores": results,
                **s_all,
                "precision_at_3": s3.get("precision", 0.0),
                "top1_ok": s_all.get("top1_ok", False),
                "false_positives": s_all.get("false_positives", 0),
            }
            # For overall precision use top3 precision (like P@3). Keep all-returned in raw scores.
            row["precision"] = row["precision_at_3"]
            rrows.append(row)
            rows.append(row)
            print(
                f"[det] {rnd['id']}/{q['id']} top3={top3} exp={q.get('expected', [])} p3={row['precision']:.2f} r3={s3.get('recall', 0):.2f}",
                flush=True,
            )
        agg_rows = [
            {
                "expected_empty": r["expected_empty"],
                "top1_ok": r.get("top1_ok", False),
                "precision_at_3": r.get("precision_at_3", 0.0),
                "precision": r.get("precision", 0.0),
                "recall": r.get("recall", 0.0),
                "mrr": r.get("mrr", 0.0),
                "false_positives": r.get("false_positives", 0),
            }
            for r in rrows
        ]
        round_summaries[rnd["id"]] = aggregate(agg_rows)
    agg_rows = [
        {
            "expected_empty": r["expected_empty"],
            "top1_ok": r.get("top1_ok", False),
            "precision_at_3": r.get("precision_at_3", 0.0),
            "precision": r.get("precision", 0.0),
            "recall": r.get("recall", 0.0),
            "mrr": r.get("mrr", 0.0),
            "false_positives": r.get("false_positives", 0),
        }
        for r in rows
    ]
    summary = {"rounds": round_summaries, "overall": aggregate(agg_rows)}
    return rows, summary


def build_llm_prompt(
    round_data: dict[str, Any], candidates_by_q: dict[str, list[dict[str, Any]]]
) -> str:
    blocks = []
    for q in round_data["queries"]:
        cands = candidates_by_q[q["id"]]
        lines = [
            f"### query {q['id']}",
            f"module: {q.get('module') or '(none)'}",
            f"text: {q['text']}",
        ]
        if q.get("paths"):
            lines.append("changed_paths: " + ", ".join(q["paths"]))
        if q.get("deps"):
            lines.append("deps: " + ", ".join(q["deps"]))
        lines.append("candidates:")
        if not cands:
            lines.append("- (none)")
        for c in cands:
            line = (
                f"- {c['id']} | {c['title']} | module={c['module']} type={c['type']} "
                f"tags={','.join(c['tags'])}"
            )
            if c.get("promoted_to"):
                line += f" | promoted_to={','.join(c['promoted_to'])}"
            line += f" | {c['summary']}"
            lines.append(line)
        blocks.append("\n".join(lines))

    return (
        "你是经验库 lessons 的检索精排器（LLM rerank）。不要调用工具、不要搜索文件；只根据下面的 query 与候选 lessons 作答。\n"
        "判断标准：候选是否真正能帮助解决当前 query；结合 module、tags、标题/summary、错误码/依赖/代码路径锚点与适用范围。\n"
        "宁缺毋滥：不确定或无真正相关时返回空数组；最多选 3 条；不得输出候选之外的 ID。\n"
        "promoted_to 非空表示该经验已升级为规则/测试，如果候选相关仍可选，但要知道它已升级。\n\n"
        + "\n\n".join(blocks)
        + "\n\n只输出一个 JSON 对象，不要输出解释或 markdown：\n"
        '{"decisions":{"<query-id>":["<L-xxxx>", ...]}}\n'
        "必须为每个 query id 输出一个键（无相关则为空数组 []）。"
    )


def run_llm_once(
    task: tuple[
        str,
        str,
        dict[str, Any],
        dict[str, list[dict[str, Any]]],
        int,
        argparse.Namespace,
    ],
) -> dict[str, Any]:
    round_id, round_title, round_data, candidates_by_q, run_idx, args = task
    prompt = build_llm_prompt(round_data, candidates_by_q)
    tmp = Path(tempfile.mkdtemp(prefix=f"lessons-eval-{round_id}-{run_idx}-"))
    try:
        cfg = tmp / "cfg"
        proj = tmp / "proj"
        (cfg / "skills").mkdir(parents=True)
        proj.mkdir()
        for name in ("opencode.jsonc", "opencode.json"):
            src = Path.home() / ".config/opencode" / name
            if src.exists():
                shutil.copy2(src, cfg / name)
        subprocess.run(["git", "init", "-q", str(proj)], check=True)
        env = os.environ.copy()
        env["OPENCODE_CONFIG_DIR"] = str(cfg)
        cmd = [
            args.opencode,
            "run",
            "--standalone",
            "--archived",
            "--model",
            args.model,
            "--format",
            "json",
            prompt,
        ]
        try:
            cp = subprocess.run(
                cmd,
                cwd=proj,
                env=env,
                capture_output=True,
                text=True,
                timeout=args.timeout,
            )
            raw_out, raw_err, code = cp.stdout, cp.stderr, cp.returncode
        except subprocess.TimeoutExpired as exc:
            raw_out = (
                (exc.stdout or b"").decode()
                if isinstance(exc.stdout, bytes)
                else (exc.stdout or "")
            )
            raw_err = (
                (exc.stderr or b"").decode()
                if isinstance(exc.stderr, bytes)
                else (exc.stderr or "")
            )
            code = 124
        answer = extract_answer(raw_out)
        decisions: dict[str, list[str]] = {}
        parse_error = ""
        try:
            parsed = parse_json_answer(answer)
            raw_decisions = parsed.get("decisions", parsed)
            if isinstance(raw_decisions, dict):
                for qid, ids in raw_decisions.items():
                    if isinstance(ids, list):
                        decisions[str(qid)] = [str(x) for x in ids]
            else:
                parse_error = "decisions not a dict"
        except Exception as exc:
            parse_error = str(exc)
        return {
            "round": round_id,
            "run": run_idx,
            "exit_code": code,
            "parse_error": parse_error,
            "decisions": decisions,
            "answer": answer,
            "prompt_chars": len(prompt),
            "stderr_tail": raw_err[-400:],
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def mode_llm(args: argparse.Namespace) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    # Build candidates deterministically once (top N)
    candidates_by_round: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for rnd in golden["rounds"]:
        candidates_by_round[rnd["id"]] = {
            q["id"]: run_find(q, args.candidates) for q in rnd["queries"]
        }
    tasks = [
        (rnd["id"], rnd["title"], rnd, candidates_by_round[rnd["id"]], run_idx, args)
        for rnd in golden["rounds"]
        for run_idx in range(1, args.runs + 1)
    ]
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        raw_runs = list(pool.map(run_llm_once, tasks))

    # Score
    scored_runs = []
    for run in raw_runs:
        rnd = next(r for r in golden["rounds"] if r["id"] == run["round"])
        rows = []
        for q in rnd["queries"]:
            selected = run["decisions"].get(q["id"], [])
            # filter candidates-only (invented IDs count as FP)
            allowed = {c["id"] for c in candidates_by_round[run["round"]][q["id"]]}
            selected_clean = [x for x in selected if x in allowed]
            invented = [x for x in selected if x not in allowed]
            expected = q.get("expected", [])
            acceptable = q.get("acceptable", [])
            relevant = set(expected) | set(acceptable)
            if not expected:
                row = {
                    "query_id": q["id"],
                    "selected": selected,
                    "invented": invented,
                    "expected_empty": True,
                    "expected": [],
                    "precision": 1.0 if not selected else 0.0,
                    "strict_precision": 1.0 if not selected else 0.0,
                    "recall": 1.0 if not selected else 0.0,
                    "f1": 1.0 if not selected else 0.0,
                    "no_match_ok": len(selected) == 0,
                    "false_positives": len(selected),
                }
            else:
                strict_hits = [x for x in selected_clean if x in expected]
                relevant_hits = [x for x in selected_clean if x in relevant]
                strict_precision = len(strict_hits) / len(selected) if selected else 0.0
                precision = len(relevant_hits) / len(selected) if selected else 0.0
                recall = len(strict_hits) / len(expected)
                f1 = (
                    2 * precision * recall / (precision + recall)
                    if (precision + recall)
                    else 0.0
                )
                row = {
                    "query_id": q["id"],
                    "selected": selected,
                    "invented": invented,
                    "expected_empty": False,
                    "expected": expected,
                    "acceptable": acceptable,
                    "hits": len(strict_hits),
                    "relevant_hits": len(relevant_hits),
                    "precision": round(precision, 3),
                    "strict_precision": round(strict_precision, 3),
                    "recall": round(recall, 3),
                    "f1": round(f1, 3),
                    "false_positives": len(selected_clean)
                    - len(relevant_hits)
                    + len(invented),
                    "strict_false_positives": len(selected_clean)
                    - len(strict_hits)
                    + len(invented),
                    "invented_ids": invented,
                }
            rows.append(row)
        nonempty = [r for r in rows if not r["expected_empty"]]
        empty = [r for r in rows if r["expected_empty"]]

        def avg(key, xs):
            vals = [float(x[key]) for x in xs]
            return round(sum(vals) / len(vals), 3) if vals else 0.0

        scored_runs.append(
            {
                **{
                    k: run[k]
                    for k in (
                        "round",
                        "run",
                        "exit_code",
                        "parse_error",
                        "prompt_chars",
                    )
                },
                "rows": rows,
                "summary": {
                    "queries": len(rows),
                    "nonempty_queries": len(nonempty),
                    "empty_queries": len(empty),
                    "precision": avg("precision", nonempty),
                    "strict_precision": avg("strict_precision", nonempty),
                    "recall": avg("recall", nonempty),
                    "f1": avg("f1", nonempty),
                    "no_match_accuracy": avg("no_match_ok", empty)
                    if empty and "no_match_ok" in empty[0]
                    else None,
                    "invented_ids": sum(len(r.get("invented", [])) for r in rows),
                    "false_positives": sum(r.get("false_positives", 0) for r in rows),
                    "strict_false_positives": sum(
                        r.get("strict_false_positives", 0) for r in rows
                    ),
                },
            }
        )
        print(
            f"[llm] {run['round']}#{run['run']} exit={run['exit_code']} "
            f"err={run['parse_error'][:40]!r} decisions={len(run['decisions'])}",
            flush=True,
        )

    # Aggregate
    def mean_over_runs(key: str) -> float:
        vals = [
            r["summary"][key] for r in scored_runs if r["summary"].get(key) is not None
        ]
        return round(sum(vals) / len(vals), 3) if vals else 0.0

    round_agg = {}
    for rnd in golden["rounds"]:
        rr = [r for r in scored_runs if r["round"] == rnd["id"]]
        no_match_vals = [
            x["summary"]["no_match_accuracy"]
            for x in rr
            if x["summary"].get("no_match_accuracy") is not None
        ]
        round_agg[rnd["id"]] = {
            "runs": len(rr),
            "precision": round(sum(x["summary"]["precision"] for x in rr) / len(rr), 3),
            "strict_precision": round(
                sum(x["summary"]["strict_precision"] for x in rr) / len(rr), 3
            ),
            "recall": round(sum(x["summary"]["recall"] for x in rr) / len(rr), 3),
            "f1": round(sum(x["summary"]["f1"] for x in rr) / len(rr), 3),
            "no_match_accuracy": round(sum(no_match_vals) / len(no_match_vals), 3)
            if no_match_vals
            else None,
            "parse_errors": sum(
                1 for x in rr if x["parse_error"] or x["exit_code"] != 0
            ),
        }
    summary = {
        "model": args.model,
        "rounds": round_agg,
        "overall": {
            "runs": len(scored_runs),
            "precision": mean_over_runs("precision"),
            "strict_precision": mean_over_runs("strict_precision"),
            "recall": mean_over_runs("recall"),
            "f1": mean_over_runs("f1"),
            "no_match_accuracy": mean_over_runs("no_match_accuracy"),
            "parse_errors": sum(
                1 for x in scored_runs if x["parse_error"] or x["exit_code"] != 0
            ),
        },
    }
    return scored_runs, summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["deterministic", "llm", "all"], default="all")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--candidates", type=int, default=8)
    ap.add_argument("--model", default="opencode-go/deepseek-v4.1-flash")
    ap.add_argument("--opencode", default=os.environ.get("OPENCODE_BIN", "opencode"))
    ap.add_argument("--timeout", type=int, default=420)
    ap.add_argument("--out", default=str(HERE / "results"))
    args = ap.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.mode in ("deterministic", "all"):
        rows, summary = mode_deterministic(limit=10)
        (out_dir / "deterministic_raw.json").write_text(
            json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (out_dir / "deterministic_summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print("\n=== DETERMINISTIC SUMMARY ===")
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.mode in ("llm", "all"):
        rows, summary = mode_llm(args)
        (out_dir / "llm_raw_runs.json").write_text(
            json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (out_dir / "llm_summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print("\n=== LLM SUMMARY ===")
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
