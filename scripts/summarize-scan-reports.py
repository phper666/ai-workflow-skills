#!/usr/bin/env python3
"""Summarize consensus-scan prompt-pack reports (role reports + merge + adjudicate).

Usage:
  python3 scripts/summarize-scan-reports.py \
    --dir "$TMPDIR/scan-real" \
    --expected evals/scan-prompt-pack/real-case/expected.json \
    [--json-out /path/summary.json] [--markdown-out /path/summary.md]
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path


def split_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def get_section(text: str, heading_keyword: str) -> list[str]:
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        if line.startswith("#") and heading_keyword in line:
            start = i + 1
            break
    if start is None:
        return []
    out = []
    for line in lines[start:]:
        if line.startswith("## ") or line.startswith("### "):
            break
        out.append(line)
    return out


def parse_first_table(lines: list[str]) -> tuple[list[str], list[list[str]]]:
    table = [l for l in lines if l.strip().startswith("|")]
    if len(table) < 2:
        return [], []
    headers = split_row(table[0])
    data = []
    for row in table[2:]:
        cells = split_row(row)
        if any(cells):
            data.append(cells)
    return headers, data


def col(headers: list[str], *names: str) -> int | None:
    for name in names:
        for i, h in enumerate(headers):
            if name in h:
                return i
    return None


def get_cell(row: list[str], idx: int | None) -> str:
    if idx is None or idx >= len(row):
        return ""
    return row[idx].strip()


def meaningful(v: str) -> bool:
    return v not in ("", "-", "—", "无", "N/A", "n/a", "None", "/")


def role_stats(text: str) -> dict:
    cov_headers, cov_rows = parse_first_table(get_section(text, "覆盖清单"))
    status_idx = col(cov_headers, "状态")
    cov = Counter()
    for r in cov_rows:
        s = get_cell(r, status_idx).lower()
        for key in ("covered", "not_covered", "n/a"):
            if key in s:
                cov[key] += 1
                break

    f_headers, f_rows = parse_first_table(get_section(text, "扫描发现"))
    i_id = col(f_headers, "id")
    i_impact = col(f_headers, "契约影响")
    i_prio = col(f_headers, "建议优先级")
    i_ev = col(f_headers, "证据")
    i_test = col(f_headers, "建议测试场景")
    i_conf = col(f_headers, "置信度")
    impact = Counter()
    prio = Counter()
    evidence = test = conf = 0
    findings = 0
    for r in f_rows:
        if not meaningful(get_cell(r, i_id)):
            continue
        # Skip table placeholder rows like "| id | ... |"
        if get_cell(r, i_id).lower() in ("id", "merged_id"):
            continue
        findings += 1
        imp = get_cell(r, i_impact)
        for m in re.findall(r"BLOCKER|MAJOR|MINOR", imp):
            impact[m] += 1
        pri = get_cell(r, i_prio)
        for m in re.findall(r"P[012]", pri):
            prio[m] += 1
        if meaningful(get_cell(r, i_ev)):
            evidence += 1
        if meaningful(get_cell(r, i_test)):
            test += 1
        if meaningful(get_cell(r, i_conf)):
            conf += 1

    p_headers, p_rows = parse_first_table(get_section(text, "待确认问题"))
    p_id = col(p_headers, "id")
    questions = sum(1 for r in p_rows if meaningful(get_cell(r, p_id)))

    r_headers, r_rows = parse_first_table(get_section(text, "规则命中"))
    hit_idx = col(r_headers, "是否命中")
    rule_idx = col(r_headers, "规则编号")
    hits = []
    for r in r_rows:
        val = get_cell(r, hit_idx)
        if "是" in val or val.lower() in ("yes", "true", "hit"):
            hits.append(get_cell(r, rule_idx))

    summary_line = next((l.strip() for l in text.splitlines() if "发现数" in l), "")
    return {
        "lines": len(text.splitlines()),
        "chars": len(text),
        "coverage": dict(cov),
        "findings_rows": findings,
        "impact": dict(impact),
        "priority": dict(prio),
        "evidence_rows": evidence,
        "test_scenario_rows": test,
        "confidence_rows": conf,
        "pending_questions": questions,
        "rule_hits": hits,
        "summary_line": summary_line,
        "columns": f_headers,
    }


def merge_stats(text: str) -> dict:
    h, rows = parse_first_table(get_section(text, "合并发现集"))
    i_id = col(h, "merged_id", "id")
    i_src = col(h, "来源")
    merged = []
    cross = 0
    for r in rows:
        mid = get_cell(r, i_id)
        if not meaningful(mid):
            continue
        src = get_cell(r, i_src)
        merged.append({"id": mid, "sources": src})
        if "+" in src:
            cross += 1
    unmerged_h, unmerged_rows = parse_first_table(get_section(text, "未合并的分歧"))
    cov_h, cov_rows = parse_first_table(get_section(text, "视角覆盖汇总"))
    rescan_h, rescan_rows = parse_first_table(get_section(text, "需要复扫"))
    return {
        "lines": len(text.splitlines()),
        "merged_count": len(merged),
        "cross_role_merged": cross,
        "merged": merged,
        "unmerged_dissent_rows": len(unmerged_rows),
        "coverage_rows": len(cov_rows),
        "rescan_rows": len(rescan_rows),
    }


def adjudicate_stats(text: str) -> dict:
    h, rows = parse_first_table(get_section(text, "最终发现集"))
    i_id = col(h, "id")
    i_impact = col(h, "契约影响(裁决)")
    i_prio = col(h, "建议优先级(裁决)")
    final = 0
    impact = Counter()
    prio = Counter()
    for r in rows:
        if not meaningful(get_cell(r, i_id)):
            continue
        final += 1
        for m in re.findall(r"BLOCKER|MAJOR|MINOR", get_cell(r, i_impact)):
            impact[m] += 1
        for m in re.findall(r"P[012]", get_cell(r, i_prio)):
            prio[m] += 1
    dh, drows = parse_first_table(get_section(text, "降级/删除项"))
    th, trows = parse_first_table(get_section(text, "需人工分诊"))
    stat_lines = [l.strip() for l in text.splitlines() if l.strip().startswith("- ")]
    return {
        "lines": len(text.splitlines()),
        "final_count": final,
        "impact": dict(impact),
        "priority": dict(prio),
        "downgraded_rows": len(drows),
        "human_triage_rows": len(trows),
        "stats_lines": stat_lines,
    }


def keyword_matrix(expected: dict, texts: dict[str, str]) -> list[dict]:
    all_text = "\n".join(texts.values())
    out = []
    for f in expected.get("expected_findings", []):
        kws = f.get("keywords", [])
        hits = [k for k in kws if k in all_text]
        role_hits = {role: [k for k in kws if k in t] for role, t in texts.items()}
        out.append({
            "id": f.get("id"),
            "topic": f.get("topic"),
            "real_ref": f.get("real_ref"),
            "optional": bool(f.get("optional")),
            "keyword_hits": hits,
            "matched": bool(hits),
            "role_hits": {r: bool(v) for r, v in role_hits.items() if v},
        })
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--expected", type=Path, required=True)
    ap.add_argument("--json-out", type=Path)
    ap.add_argument("--markdown-out", type=Path)
    args = ap.parse_args()

    d = args.dir
    roles = {}
    for r in ("be", "fe", "qa"):
        p = d / f"{r}-report.md"
        if p.is_file():
            roles[r.upper()] = role_stats(p.read_text(encoding="utf-8"))
    merge = merge_stats((d / "merge-report.md").read_text(encoding="utf-8")) if (d / "merge-report.md").is_file() else {}
    adj = adjudicate_stats((d / "adjudicate-report.md").read_text(encoding="utf-8")) if (d / "adjudicate-report.md").is_file() else {}

    expected = json.loads(args.expected.read_text(encoding="utf-8"))
    files_for_match = {}
    for r in ("be", "fe", "qa"):
        p = d / f"{r}-report.md"
        if p.is_file():
            files_for_match[r.upper()] = p.read_text(encoding="utf-8")
    for name, fn in (("MERGE", "merge-report.md"), ("ADJUDICATE", "adjudicate-report.md")):
        p = d / fn
        if p.is_file():
            files_for_match[name] = p.read_text(encoding="utf-8")
    matches = keyword_matrix(expected, files_for_match)
    required = [m for m in matches if not m["optional"]]
    optional = [m for m in matches if m["optional"]]

    old_text = ""
    old_path = d / "old-report.md"
    if old_path.is_file():
        old_text = old_path.read_text(encoding="utf-8")
        old_matches = keyword_matrix(expected, {"OLD": old_text})
    else:
        old_matches = []

    summary = {
        "case": expected.get("case"),
        "commit": expected.get("commit"),
        "roles": roles,
        "merge": merge,
        "adjudicate": adj,
        "real_case_match": {
            "required_total": len(required),
            "required_matched": sum(1 for m in required if m["matched"]),
            "optional_total": len(optional),
            "optional_matched": sum(1 for m in optional if m["matched"]),
            "items": matches,
        },
        "old_baseline": {
            "present": bool(old_text),
            "lines": len(old_text.splitlines()),
            "chars": len(old_text),
            "prefix_counts": dict(Counter(re.findall(r"\[(BLOCKER|MAJOR|MINOR)\]", old_text))),
            "qid_mentions": len(set(re.findall(r"Q-\d+", old_text))),
            "rule_refs": sorted(set(re.findall(r"CON-R-[A-Za-z0-9-]+", old_text)))[:12],
            "matched_required": sum(1 for m in old_matches if not m["optional"] and m["matched"]),
            "items": old_matches,
        },
    }

    if args.json_out:
        args.json_out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    # Markdown summary
    lines = []
    lines.append(f"# Scan Report Summary — {summary['case']} ({summary['commit']})")
    lines.append("")
    lines.append("## 角色报告")
    lines.append("| 视角 | 行数 | 覆盖 | 发现 | 契约影响 | 优先级 | 证据 | 测试场景 | 置信度 | 待确认 | 规则命中 |")
    lines.append("|:--|--:|:--|--:|:--|:--|--:|--:|--:|--:|:--|")
    for r, s in roles.items():
        cov = s["coverage"]
        cov_s = f"c{cov.get('covered', 0)}/N{cov.get('n/a', 0)}/x{cov.get('not_covered', 0)}"
        lines.append(
            f"| {r} | {s['lines']} | {cov_s} | {s['findings_rows']} | {s['impact']} | {s['priority']} | "
            f"{s['evidence_rows']}/{s['findings_rows']} | {s['test_scenario_rows']}/{s['findings_rows']} | "
            f"{s['confidence_rows']}/{s['findings_rows']} | {s['pending_questions']} | {s['rule_hits']} |"
        )
    if merge:
        lines.append("")
        lines.append(f"## Merge：{merge.get('merged_count')} 条 merged，{merge.get('cross_role_merged')} 条跨视角合并，分歧 {merge.get('unmerged_dissent_rows')} 行，复扫 {merge.get('rescan_rows')} 行")
    if adj:
        lines.append("")
        lines.append(f"## Adjudicate：最终 {adj.get('final_count')}，{adj.get('impact')}，{adj.get('priority')}，降级/删除 {adj.get('downgraded_rows')} 行，人工分诊 {adj.get('human_triage_rows')} 行")
        for sl in adj.get("stats_lines", []):
            lines.append(f"- {sl[2:] if sl.startswith('- ') else sl}")
    lines.append("")
    lines.append("## Real-case 对照")
    lines.append("| id | real_ref | matched | keywords | topics |")
    lines.append("|:--|:--|:--|:--|:--|")
    for m in matches:
        lines.append(f"| {m['id']} | {m['real_ref']} | {'YES' if m['matched'] else 'no'}{' (optional)' if m['optional'] else ''} | {', '.join(m['keyword_hits'][:6])} | {m['topic']} |")
    lines.append("")
    lines.append(f"Required matched: **{summary['real_case_match']['required_matched']}/{summary['real_case_match']['required_total']}**; optional: {summary['real_case_match']['optional_matched']}/{summary['real_case_match']['optional_total']}")
    if old_text:
        ob = summary["old_baseline"]
        lines.append("")
        lines.append("## Old prompt baseline")
        lines.append(f"- lines={ob['lines']}, chars={ob['chars']}, prefix_counts={ob['prefix_counts']}, unique_Q_ids={ob['qid_mentions']}, rule_refs={ob['rule_refs']}")
        lines.append(f"- required matched (keyword approx): {ob['matched_required']}/{summary['real_case_match']['required_total']}")
    md = "\n".join(lines) + "\n"
    if args.markdown_out:
        args.markdown_out.write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
