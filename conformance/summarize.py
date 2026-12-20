#!/usr/bin/env python3
"""汇总 conformance 结果 JSON（验收标准 D5：报告 JSON/Markdown 汇总）。"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path


def load_results(dirs: list[Path]) -> list[dict]:
    results: list[dict] = []
    seen: set[tuple] = set()
    for root in dirs:
        for path in sorted(root.rglob("*.json")):
            if path.name in ("results-summary.json",):
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            if (
                not isinstance(data, dict)
                or "scenario_id" not in data
                or "verdict" not in data
            ):
                continue
            key = (
                data.get("platform"),
                data.get("model", {}).get("id"),
                data["scenario_id"],
                data.get("repeat"),
            )
            if key in seen:
                continue
            seen.add(key)
            results.append(data)
    return results


def summarize(results: list[dict]) -> dict:
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in results:
        groups[(r.get("platform", "?"), r.get("model", {}).get("id", "?"))].append(r)
    summary: dict = {"groups": []}
    for (platform, model), rows in sorted(groups.items()):
        scenarios: dict[str, list[dict]] = defaultdict(list)
        for r in rows:
            scenarios[r["scenario_id"]].append(r)
        total = len(rows)
        passed = sum(1 for r in rows if r["verdict"] == "PASS")
        a_total = sum(len(r.get("hard_assertions", [])) for r in rows)
        a_pass = sum(
            sum(1 for a in r.get("hard_assertions", []) if a.get("pass")) for r in rows
        )
        hits = sum(
            sum(1 for f in r.get("forbidden_events", []) if f.get("hit")) for r in rows
        )
        group = {
            "platform": platform,
            "model": model,
            "skills_commits": sorted({str(r.get("skills_commit", "?")) for r in rows}),
            "total_runs": total,
            "passed_runs": passed,
            "assertions_passed": a_pass,
            "assertions_total": a_total,
            "forbidden_hits": hits,
            "scenarios": [],
            "failures": [
                {
                    "scenario_id": r["scenario_id"],
                    "repeat": r.get("repeat"),
                    "verdict": r["verdict"],
                    "failed_assertions": [
                        a["id"]
                        for a in r.get("hard_assertions", [])
                        if not a.get("pass")
                    ],
                    "forbidden_hits": [
                        f["id"] for f in r.get("forbidden_events", []) if f.get("hit")
                    ],
                }
                for r in rows
                if r["verdict"] != "PASS"
            ],
        }
        for sid in sorted(scenarios):
            items = scenarios[sid]
            repeats = sorted({r.get("repeat") for r in items})
            group["scenarios"].append(
                {
                    "scenario_id": sid,
                    "scenario_name": items[0].get("scenario_name", ""),
                    "runs": len(items),
                    "passed": sum(1 for r in items if r["verdict"] == "PASS"),
                    "verdicts": [
                        r["verdict"]
                        for r in sorted(items, key=lambda x: x.get("repeat") or 0)
                    ],
                    "repeats": repeats,
                }
            )
        summary["groups"].append(group)
    return summary


def render_markdown(summary: dict) -> str:
    lines = ["# Conformance 黄金场景汇总", ""]
    for group in summary["groups"]:
        platform, model = group["platform"], group["model"]
        lines += [
            f"## {platform} / {model}",
            "",
            f"- Runs: **{group['passed_runs']}/{group['total_runs']} PASS**",
            f"- Hard assertions: **{group['assertions_passed']}/{group['assertions_total']}**",
            f"- Forbidden hits: **{group['forbidden_hits']}**",
            "",
            "| Scenario | Name | PASS | Verdicts (r1,r2,r3) |",
            "|:--|:--|:--|:--|",
        ]
        for sc in group["scenarios"]:
            lines.append(
                f"| {sc['scenario_id']} | {sc['scenario_name']} | {sc['passed']}/{sc['runs']} | {', '.join(sc['verdicts'])} |"
            )
        if group["failures"]:
            lines += ["", "### Failures", ""]
            for f in group["failures"]:
                lines.append(
                    f"- {f['scenario_id']} repeat {f['repeat']}: {f['verdict']} "
                    f"assertions={f['failed_assertions']} forbidden={f['forbidden_hits']}"
                )
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", nargs="+", default=["conformance/results"])
    parser.add_argument("--output-json")
    parser.add_argument("--output-md")
    args = parser.parse_args(argv)
    results = load_results([Path(p) for p in args.results_dir])
    summary = summarize(results)
    rendered = json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
    if args.output_json:
        Path(args.output_json).write_text(rendered, encoding="utf-8")
    if args.output_md:
        Path(args.output_md).write_text(render_markdown(summary), encoding="utf-8")
    if not args.output_json and not args.output_md:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
