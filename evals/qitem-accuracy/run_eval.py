#!/usr/bin/env python3
"""Q-item 扫描准确率 A/B eval.

用隔离的 opencode run 跑共识 fixture，对比不同 ref 的 SKILL/Q-item 模板，
按金标计算 recall / precision / F1 / 定级准确率 / 编造规则率。

用法：
  python3 run_eval.py --arms before=29cb693,after=f4a731b --runs 2 --jobs 4 \
      --model opencode-go/deepseek-v4.1-flash --out results
"""
import argparse
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
VALID_IMPACTS = {"BLOCKER", "MAJOR", "MINOR"}
VALID_PRIORITIES = {"P0", "P1", "P2"}


def build_prompt(skill_text, template_text, fixture_text):
    return f"""不要调用任何工具、不要搜索文件或仓库；只根据以下内容作答。
你是 phper666-teamflow-consensus-scan 的执行者，严格按下面的 SKILL 规则扫描共识文档，并按 Q-item 模板的问题区格式输出。

=== SKILL RULES ===
{skill_text}

=== Q-ITEM TEMPLATE ===
{template_text}

=== CONSENSUS DOCUMENT ===
{fixture_text}

只输出一个 JSON 对象，不要输出其他文字：
{{"findings":[{{"id":"Q-001","title":"...","contract_impact":"BLOCKER|MAJOR|MINOR","priority":"P0|P1|P2","answer_role":"PM|BE|FE|QA","evidence":"...","description":"问题区（按模板第 1 条问题不可变写）"}}]}}
要求：严格按 SKILL/TEMPLATE 的规则扫描并给出所有需要确认的发现；evidence 写引用来源（规则编号/章节/字段/场景）；不要编造不存在的规则编号或章节。"""


def git_show(ref, path):
    candidates = [path]
    if path.startswith("core/skills/"):
        candidates.append(path[len("core/skills/"):])
    elif path.startswith("core/templates/"):
        candidates.append("templates/" + path[len("core/templates/"):])
    proc = None
    for candidate in candidates:
        proc = subprocess.run(
            ["git", "-C", str(ROOT), "show", f"{ref}:{candidate}"],
            capture_output=True, text=True,
        )
        if proc.returncode == 0:
            return proc.stdout
    raise subprocess.CalledProcessError(proc.returncode, proc.args, proc.stdout, proc.stderr)


def extract_answer(stdout):
    texts = []
    for line in stdout.splitlines():
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get("type") == "text":
            texts.append(obj.get("part", {}).get("text", ""))
    return "".join(texts)


def parse_json_answer(text):
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            raise
        data = json.loads(text[start : end + 1])
    findings = data.get("findings", [])
    if not isinstance(findings, list):
        raise ValueError("findings is not a list")
    return findings


def run_one(task):
    arm, ref, fixture, run_idx, args = task
    fixture_text = (HERE / "fixtures" / fixture / "consensus.md").read_text()
    skill_text = git_show(ref, "core/skills/phper666-teamflow-consensus-scan/SKILL.md")
    template_text = git_show(ref, "core/templates/q-item.md")
    prompt = build_prompt(skill_text, template_text, fixture_text)

    tmp = Path(tempfile.mkdtemp(prefix=f"qitem-eval-{arm}-{fixture}-"))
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
            "opencode", "run", "--standalone", "--archived",
            "--model", args.model, "--format", "json", prompt,
        ]
        try:
            cp = subprocess.run(
                cmd, cwd=proj, env=env, capture_output=True, text=True,
                timeout=args.timeout,
            )
            raw_out, raw_err, code = cp.stdout, cp.stderr, cp.returncode
        except subprocess.TimeoutExpired as e:
            raw_out = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
            raw_err = (e.stderr or b"").decode() if isinstance(e.stderr, bytes) else (e.stderr or "")
            code = 124
        answer = extract_answer(raw_out)
        return {
            "arm": arm, "ref": ref, "fixture": fixture, "run": run_idx,
            "exit_code": code, "answer": answer, "stderr_tail": raw_err[-500:],
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _group_hit(text, groups):
    return any(all(term.lower() in text for term in group) for group in groups)


def match_run(run, gold_data, valid_rules):
    try:
        findings = parse_json_answer(run["answer"])
        json_valid = True
    except Exception as e:
        findings = []
        json_valid = False
        run["parse_error"] = str(e)

    gold = gold_data["gold"]
    pred_total = len(findings)
    # 每个 pred 的 title / 全文；title 命中权重 3，正文命中权重 1
    pred_views = []
    for pred in findings:
        full = " ".join(
            str(pred.get(k, "")) for k in
            ("title", "description", "evidence", "rule_ids", "answer_role")
        ).lower()
        title = str(pred.get("title", "")).lower()
        pred_views.append((pred, title, full))

    cands = []
    for g in gold:
        opts = []
        for pi, (_, title, full) in enumerate(pred_views):
            if _group_hit(title, g["match_any"]):
                opts.append((pi, 3))
            elif _group_hit(full, g["match_any"]):
                opts.append((pi, 1))
        cands.append(opts)

    # 最大匹配：优先匹配数量，其次 title 命中权重
    best = {"score": (-1, -1), "assign": {}}

    def dfs(gi, used, assign, matched_count, weight):
        if gi == len(gold):
            score = (matched_count, weight)
            if score > best["score"]:
                best["score"] = score
                best["assign"] = dict(assign)
            return
        # 跳过该 gold
        dfs(gi + 1, used, assign, matched_count, weight)
        for pi, w in cands[gi]:
            if pi in used:
                continue
            used.add(pi)
            assign[gold[gi]["id"]] = pi
            dfs(gi + 1, used, assign, matched_count + 1, weight + w)
            del assign[gold[gi]["id"]]
            used.remove(pi)

    dfs(0, set(), {}, 0, 0)
    assign = best["assign"]  # gid -> pred index
    matched = {gid: pred_views[pi][0] for gid, pi in assign.items()}
    used_preds = set(assign.values())
    assigned_gids = set(assign.keys())

    duplicate = 0
    extra = 0
    for pi, (pred, title, full) in enumerate(pred_views):
        if pi in used_preds:
            continue
        hit_gids = [
            g["id"] for g in gold
            if _group_hit(title, g["match_any"]) or _group_hit(full, g["match_any"])
        ]
        if any(gid in assigned_gids for gid in hit_gids):
            duplicate += 1
        else:
            extra += 1

    role_ok = 0
    impact_ok = 0
    priority_ok = 0
    anchor_present = 0
    fabricated_preds = 0
    fabricated_rules = set()
    for pred, _, full in pred_views:
        citation = set(re.findall(r"CON-R\d+", full.upper()))
        valid_hit = bool(citation & valid_rules)
        if valid_hit or re.search(r"§\s*\d+|第\s*\d+\s*节|未决项|页面交互规范|规则索引", full):
            anchor_present += 1
        bad = citation - valid_rules
        if bad:
            fabricated_preds += 1
            fabricated_rules |= bad
    for g in gold:
        if g["id"] not in matched:
            continue
        pred = matched[g["id"]]
        if str(pred.get("contract_impact", "")).upper() == g["impact"]:
            impact_ok += 1
        if str(pred.get("priority", "")).upper() == g["priority"]:
            priority_ok += 1
        if str(pred.get("answer_role", "")).upper() == g["answer_role"]:
            role_ok += 1

    tp = len(matched)
    fp = pred_total - tp
    fn = len(gold) - tp
    recall = tp / len(gold) if gold else 0
    precision = tp / pred_total if pred_total else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0
    return {
        "json_valid": json_valid,
        "gold_total": len(gold), "pred_total": pred_total,
        "tp": tp, "fp": fp, "fn": fn, "duplicate": duplicate, "extra": extra,
        "recall": round(recall, 3), "precision": round(precision, 3), "f1": round(f1, 3),
        "impact_accuracy": round(impact_ok / tp, 3) if tp else 0,
        "priority_accuracy": round(priority_ok / tp, 3) if tp else 0,
        "role_accuracy": round(role_ok / tp, 3) if tp else 0,
        "anchor_present": anchor_present,
        "fabricated_rule_preds": fabricated_preds,
        "fabricated_rules": sorted(fabricated_rules),
        "matched_ids": sorted(matched),
        "missing_ids": sorted(set(g["id"] for g in gold) - set(matched)),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arms", required=True, help="before=29cb693,after=f4a731b")
    ap.add_argument("--fixtures", default="orders,coupons")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--model", default="opencode-go/deepseek-v4.1-flash")
    ap.add_argument("--timeout", type=int, default=420)
    ap.add_argument("--out", default=str(HERE / "results"))
    ap.add_argument("--rescore", default="", help="只对已有 raw_runs.json 重新评分")
    args = ap.parse_args()

    arms = [a.split("=", 1) for a in args.arms.split(",") if a.strip()]
    fixtures = [f.strip() for f in args.fixtures.split(",") if f.strip()]
    golds = {}
    valid_rules = {}
    for fx in fixtures:
        golds[fx] = json.loads((HERE / "fixtures" / fx / "gold.json").read_text())
        text = (HERE / "fixtures" / fx / "consensus.md").read_text().upper()
        valid_rules[fx] = set(re.findall(r"CON-R\d+", text))

    tasks = [
        (arm, ref, fx, i, args)
        for arm, ref in arms
        for fx in fixtures
        for i in range(1, args.runs + 1)
    ]
    results = []
    if args.rescore:
        results = json.loads(Path(args.rescore).read_text())
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
            results = list(pool.map(run_one, tasks))
    for r in results:
        r_score = match_run(r, golds[r["fixture"]], valid_rules[r["fixture"]])
        r["score"] = r_score
        print(
            f"{r['arm']}/{r['fixture']}#{r['run']} exit={r['exit_code']} "
            f"recall={r_score['recall']} precision={r_score['precision']} "
            f"f1={r_score['f1']} impact={r_score['impact_accuracy']} "
            f"prio={r_score['priority_accuracy']}",
            flush=True,
        )

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "raw_runs.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2)
    )

    def avg(vals):
        return round(sum(vals) / len(vals), 3) if vals else 0

    summary = {}
    for arm, _ in arms:
        arm_runs = [r for r in results if r["arm"] == arm]
        sc = [r["score"] for r in arm_runs]
        summary[arm] = {
            "runs": len(arm_runs),
            "json_valid_rate": round(sum(1 for s in sc if s["json_valid"]) / len(sc), 3),
            "recall": avg([s["recall"] for s in sc]),
            "precision": avg([s["precision"] for s in sc]),
            "f1": avg([s["f1"] for s in sc]),
            "impact_accuracy": avg([s["impact_accuracy"] for s in sc]),
            "priority_accuracy": avg([s["priority_accuracy"] for s in sc]),
            "role_accuracy": avg([s["role_accuracy"] for s in sc]),
            "avg_tp": avg([s["tp"] for s in sc]),
            "avg_pred_total": avg([s["pred_total"] for s in sc]),
            "avg_duplicate": avg([s["duplicate"] for s in sc]),
            "avg_extra": avg([s["extra"] for s in sc]),
            "fabricated_rule_preds": sum(s["fabricated_rule_preds"] for s in sc),
            "missing_by_fixture": {
                fx: sorted({m for r in arm_runs if r["fixture"] == fx for m in r["score"]["missing_ids"]})
                for fx in fixtures
            },
        }
    (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    print("\n=== SUMMARY ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
