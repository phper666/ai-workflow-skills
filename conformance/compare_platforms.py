#!/usr/bin/env python3
"""跨平台一致性对比：opencode vs dsh-harness 同场景同 repeat 的语义签名/门禁/产物差异。"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

PLATFORMS = ("opencode", "dsh")


def load_results(dirs: list[Path]) -> list[dict]:
    rows: list[dict] = []
    seen: set[tuple] = set()
    for root in dirs:
        if not root.exists():
            continue
        for path in sorted(root.rglob("*.json")):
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
            rows.append(data)
    return rows


def compare(rows: list[dict]) -> dict:
    by_key: dict[tuple, dict[str, dict]] = defaultdict(dict)
    for r in rows:
        platform = r.get("platform")
        if platform not in PLATFORMS:
            continue
        by_key[(r.get("model", {}).get("id"), r["scenario_id"], r.get("repeat"))][
            platform
        ] = r
    scenarios: dict[tuple[str, str], dict] = {}
    for (model, sid, repeat), pair in sorted(by_key.items()):
        entry = scenarios.setdefault(
            (model, sid),
            {
                "model": model,
                "scenario_id": sid,
                "pairs": 0,
                "missing": [],
                "verdict_match": 0,
                "assertion_match": 0,
                "semantic_match": 0,
                "files_match": 0,
                "semantic_diffs": [],
                "file_diffs": [],
                "verdict_diffs": [],
            },
        )
        if not all(p in pair for p in PLATFORMS):
            entry["missing"].append(repeat)
            continue
        oc, dsh = pair["opencode"], pair["dsh"]
        entry["pairs"] += 1
        verdict_ok = oc.get("verdict") == dsh.get("verdict")
        if verdict_ok:
            entry["verdict_match"] += 1
        else:
            entry["verdict_diffs"].append(
                {
                    "repeat": repeat,
                    "opencode": oc.get("verdict"),
                    "dsh": dsh.get("verdict"),
                }
            )
        a_oc = [
            (a.get("id"), bool(a.get("pass"))) for a in oc.get("hard_assertions", [])
        ]
        a_dsh = [
            (a.get("id"), bool(a.get("pass"))) for a in dsh.get("hard_assertions", [])
        ]
        if a_oc == a_dsh:
            entry["assertion_match"] += 1
        sig_oc = (oc.get("artifact_signature") or {}).get("semantic") or {}
        sig_dsh = (dsh.get("artifact_signature") or {}).get("semantic") or {}
        if sig_oc == sig_dsh:
            entry["semantic_match"] += 1
        else:
            entry["semantic_diffs"].append(
                {"repeat": repeat, "opencode": sig_oc, "dsh": sig_dsh}
            )
        f_oc = oc.get("artifact_signature") or {}
        f_dsh = dsh.get("artifact_signature") or {}
        file_sets = ("created_files", "modified_files", "removed_files")
        if all(f_oc.get(k, []) == f_dsh.get(k, []) for k in file_sets):
            entry["files_match"] += 1
        else:
            entry["file_diffs"].append(
                {
                    "repeat": repeat,
                    **{
                        k: {
                            "only_opencode": sorted(
                                set(f_oc.get(k, [])) - set(f_dsh.get(k, []))
                            ),
                            "only_dsh": sorted(
                                set(f_dsh.get(k, [])) - set(f_oc.get(k, []))
                            ),
                        }
                        for k in file_sets
                        if f_oc.get(k, []) != f_dsh.get(k, [])
                    },
                }
            )
    return {"scenarios": list(scenarios.values())}


def render_markdown(summary: dict) -> str:
    lines = [
        "# 跨平台一致性对比（opencode vs dsh-harness）",
        "",
        "对比口径：同场景同 repeat 的 **门禁 verdict、硬断言布尔向量、语义签名（artifact_signature.semantic）**；",
        "文件变更集合（created/modified/removed）作为补充观察项，不因措辞/可选产物不同直接判失败。",
        "",
        "| 场景 | paired repeats | verdict 一致 | 断言一致 | 语义签名一致 | 文件集合一致 | 缺失平台 |",
        "|:--|:--:|:--:|:--:|:--:|:--:|:--|",
    ]
    all_ok = True
    for sc in summary["scenarios"]:
        lines.append(
            f"| {sc['scenario_id']} | {sc['pairs']} | {sc['verdict_match']}/{sc['pairs']} | "
            f"{sc['assertion_match']}/{sc['pairs']} | {sc['semantic_match']}/{sc['pairs']} | "
            f"{sc['files_match']}/{sc['pairs']} | {','.join(map(str, sc['missing'])) or '-'} |"
        )
        if (
            sc["pairs"] == 0
            or sc["missing"]
            or sc["verdict_match"] != sc["pairs"]
            or sc["assertion_match"] != sc["pairs"]
            or sc["semantic_match"] != sc["pairs"]
        ):
            all_ok = False
    lines.append("")
    for sc in summary["scenarios"]:
        if sc["semantic_diffs"]:
            lines.append(f"## {sc['scenario_id']} 语义差异")
            lines.append("")
            for diff in sc["semantic_diffs"]:
                lines.append(
                    f"- repeat {diff['repeat']}: opencode={diff['opencode']} vs dsh={diff['dsh']}"
                )
            lines.append("")
        if sc["file_diffs"]:
            lines.append(f"## {sc['scenario_id']} 文件集合差异（观察项）")
            lines.append("")
            for diff in sc["file_diffs"]:
                lines.append(
                    f"- repeat {diff['repeat']}: {json.dumps(diff, ensure_ascii=False)}"
                )
            lines.append("")
    lines.append(
        f"**一致性结论**：{'全部场景 verdict/硬断言/语义签名一致' if all_ok else '存在差异，详见上方'}"
    )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", nargs="+", required=True)
    parser.add_argument("--output-json")
    parser.add_argument("--output-md")
    args = parser.parse_args(argv)
    rows = load_results([Path(p) for p in args.results_dir])
    summary = compare(rows)
    rendered = json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
    if args.output_json:
        Path(args.output_json).write_text(rendered, encoding="utf-8")
    if args.output_md:
        Path(args.output_md).write_text(render_markdown(summary), encoding="utf-8")
    # exit non-zero only when paired count missing or not all paired verdict/assertion/semantic match
    ok = True
    for sc in summary["scenarios"]:
        if (
            sc["pairs"] == 0
            or sc["missing"]
            or sc["verdict_match"] != sc["pairs"]
            or sc["assertion_match"] != sc["pairs"]
            or sc["semantic_match"] != sc["pairs"]
        ):
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
