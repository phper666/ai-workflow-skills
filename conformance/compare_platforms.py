#!/usr/bin/env python3
"""跨平台一致性对比：opencode / dsh-harness / pi / claude-code 同场景同 repeat 的语义签名/门禁/产物差异。"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

PLATFORMS = ("opencode", "dsh", "pi", "claude-code")
PLATFORM_LABELS = {
    "opencode": "opencode",
    "dsh": "dsh-harness",
    "pi": "pi",
    "claude-code": "claude-code",
}
# Pi 以本地模型展示名 dsv4.1flash-1214 指向同一 API 模型 deepseek-v4.1-flash。
MODEL_ALIASES = {
    "opencode-go/dsv4.1flash-1214": "opencode-go/deepseek-v4.1-flash",
}
FILE_SET_KEYS = ("created_files", "modified_files", "removed_files")


def normalize_model(model_id: str | None) -> str | None:
    if not isinstance(model_id, str):
        return model_id
    return MODEL_ALIASES.get(model_id, model_id)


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
            platform = data.get("platform")
            if platform not in PLATFORMS:
                continue
            model = normalize_model(data.get("model", {}).get("id"))
            key = (model, platform, data["scenario_id"], data.get("repeat"))
            if key in seen:
                continue
            seen.add(key)
            rows.append(data)
    return rows


def assertion_vector(row: dict) -> list[tuple]:
    return [(a.get("id"), bool(a.get("pass"))) for a in row.get("hard_assertions", [])]


def compare(rows: list[dict], platforms: tuple[str, ...] = PLATFORMS) -> dict:
    by_key: dict[tuple, dict[str, dict]] = defaultdict(dict)
    for r in rows:
        platform = r.get("platform")
        if platform not in platforms:
            continue
        model = normalize_model(r.get("model", {}).get("id"))
        by_key[(model, r["scenario_id"], r.get("repeat"))][platform] = r

    scenarios: dict[tuple[str, str], dict] = {}
    for (model, sid, repeat), group in sorted(by_key.items()):
        entry = scenarios.setdefault(
            (model, sid),
            {
                "model": model,
                "scenario_id": sid,
                "platforms": list(platforms),
                "pairs": 0,
                "missing": [],
                "missing_detail": [],
                "verdict_match": 0,
                "assertion_match": 0,
                "semantic_match": 0,
                "files_match": 0,
                "semantic_diffs": [],
                "assertion_diffs": [],
                "file_diffs": [],
                "verdict_diffs": [],
            },
        )
        absent = [p for p in platforms if p not in group]
        if absent:
            entry["missing"].append(repeat)
            entry["missing_detail"].append({"repeat": repeat, "platforms": absent})
            continue

        entry["pairs"] += 1
        verdicts = {p: group[p].get("verdict") for p in platforms}
        if len(set(verdicts.values())) == 1:
            entry["verdict_match"] += 1
        else:
            entry["verdict_diffs"].append({"repeat": repeat, "platforms": verdicts})

        assertions = {p: assertion_vector(group[p]) for p in platforms}
        if len({tuple(v) for v in assertions.values()}) == 1:
            entry["assertion_match"] += 1
        else:
            entry["assertion_diffs"].append({"repeat": repeat, "platforms": assertions})

        signatures = {
            p: (group[p].get("artifact_signature") or {}).get("semantic") or {}
            for p in platforms
        }
        if len({json.dumps(v, sort_keys=True) for v in signatures.values()}) == 1:
            entry["semantic_match"] += 1
        else:
            entry["semantic_diffs"].append({"repeat": repeat, "platforms": signatures})

        files = {p: (group[p].get("artifact_signature") or {}) for p in platforms}
        diff_keys = [
            k
            for k in FILE_SET_KEYS
            if len({tuple(files[p].get(k, [])) for p in platforms}) > 1
        ]
        if not diff_keys:
            entry["files_match"] += 1
        else:
            entry["file_diffs"].append(
                {
                    "repeat": repeat,
                    "different_keys": diff_keys,
                    "files": {
                        p: {k: sorted(files[p].get(k, [])) for k in diff_keys}
                        for p in platforms
                    },
                }
            )

    return {"platforms": list(platforms), "scenarios": list(scenarios.values())}


def scenario_ok(sc: dict) -> bool:
    return not (
        sc["pairs"] == 0
        or sc["missing"]
        or sc["verdict_match"] != sc["pairs"]
        or sc["assertion_match"] != sc["pairs"]
        or sc["semantic_match"] != sc["pairs"]
    )


def render_markdown(summary: dict) -> str:
    platforms = summary.get("platforms", list(PLATFORMS))
    labels = " vs ".join(PLATFORM_LABELS.get(p, p) for p in platforms)
    lines = [
        f"# 跨平台一致性对比（{labels}）",
        "",
        "对比口径：同场景同 repeat 的 **门禁 verdict、硬断言布尔向量、语义签名（artifact_signature.semantic）**；",
        "Pi 模型展示名 `dsv4.1flash-1214` 归一化为同一 API 模型 `deepseek-v4.1-flash`；",
        "文件变更集合（created/modified/removed）作为补充观察项，不因措辞/可选产物不同直接判失败。",
        "",
        "| 场景 | paired repeats | verdict 一致 | 断言一致 | 语义签名一致 | 文件集合一致 | 缺失平台 |",
        "|:--|:--:|:--:|:--:|:--:|:--:|:--|",
    ]
    all_ok = True
    for sc in summary["scenarios"]:
        missing = (
            ",".join(
                f"r{d['repeat']}:{'+'.join(d['platforms'])}"
                for d in sc.get("missing_detail", [])
            )
            or "-"
        )
        lines.append(
            f"| {sc['scenario_id']} | {sc['pairs']} | {sc['verdict_match']}/{sc['pairs']} | "
            f"{sc['assertion_match']}/{sc['pairs']} | {sc['semantic_match']}/{sc['pairs']} | "
            f"{sc['files_match']}/{sc['pairs']} | {missing} |"
        )
        if not scenario_ok(sc):
            all_ok = False
    lines.append("")
    for sc in summary["scenarios"]:
        if sc["semantic_diffs"]:
            lines.append(f"## {sc['scenario_id']} 语义差异")
            lines.append("")
            for diff in sc["semantic_diffs"]:
                lines.append(
                    f"- repeat {diff['repeat']}: {json.dumps(diff['platforms'], ensure_ascii=False)}"
                )
            lines.append("")
        if sc.get("assertion_diffs"):
            lines.append(f"## {sc['scenario_id']} 断言差异")
            lines.append("")
            for diff in sc["assertion_diffs"]:
                lines.append(
                    f"- repeat {diff['repeat']}: {json.dumps(diff['platforms'], ensure_ascii=False)}"
                )
            lines.append("")
        if sc["verdict_diffs"]:
            lines.append(f"## {sc['scenario_id']} verdict 差异")
            lines.append("")
            for diff in sc["verdict_diffs"]:
                lines.append(
                    f"- repeat {diff['repeat']}: {json.dumps(diff['platforms'], ensure_ascii=False)}"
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
    parser.add_argument(
        "--platforms",
        default=",".join(PLATFORMS),
        help="comma-separated platforms (default: opencode,dsh,pi,claude-code)",
    )
    parser.add_argument("--output-json")
    parser.add_argument("--output-md")
    args = parser.parse_args(argv)
    platforms = tuple(p.strip() for p in args.platforms.split(",") if p.strip())
    rows = load_results([Path(p) for p in args.results_dir])
    summary = compare(rows, platforms=platforms)
    rendered = json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
    if args.output_json:
        Path(args.output_json).write_text(rendered, encoding="utf-8")
    if args.output_md:
        Path(args.output_md).write_text(render_markdown(summary), encoding="utf-8")
    ok = all(scenario_ok(sc) for sc in summary["scenarios"])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
