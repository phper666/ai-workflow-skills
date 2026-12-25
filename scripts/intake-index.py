#!/usr/bin/env python3
"""由 docs/spec/inputs/*.json 生成或校验 docs/spec/输入索引.md。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

INDEX_REL = "docs/spec/输入索引.md"
HEADER = (
    "# 需求输入索引\n\n"
    "> 由 `docs/spec/inputs/*.json` 自动生成，请勿手工修改；"
    "更新命令：`python3 scripts/intake-index.py generate --repo .`\n\n"
    "| 需求标识 | 模块 | 来源类型 | 审查状态 | PRD 基线 | 原型基线 | 更新时间 |\n"
    "|:--|:--|:--|:--|:--|:--|:--|\n"
)


def cell(value: object) -> str:
    text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\n", " ").strip()


def render_index(repo: Path) -> tuple[str, list[dict]]:
    inputs_dir = repo / "docs/spec/inputs"
    rows: list[str] = []
    violations: list[dict] = []
    if inputs_dir.is_dir():
        for path in sorted(inputs_dir.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                violations.append(
                    {
                        "code": "INTAKE_INDEX_INPUT",
                        "message": f"JSON 解析失败: {exc}",
                        "location": path.relative_to(repo).as_posix(),
                    }
                )
                continue
            if not isinstance(data, dict):
                violations.append(
                    {
                        "code": "INTAKE_INDEX_INPUT",
                        "message": "输入元数据必须是 JSON object",
                        "location": path.relative_to(repo).as_posix(),
                    }
                )
                continue
            slug = data.get("slug") or path.stem
            module = data.get("module") or ""
            source_mode = data.get("source_mode") or ""
            review = data.get("review") if isinstance(data.get("review"), dict) else {}
            review_status = review.get("status") or ""
            baseline = (
                data.get("baseline") if isinstance(data.get("baseline"), dict) else {}
            )
            prd = baseline.get("prd") if isinstance(baseline.get("prd"), dict) else {}
            prototype = (
                baseline.get("prototype")
                if isinstance(baseline.get("prototype"), dict)
                else {}
            )
            prd_path = prd.get("path") or "—"
            if prototype.get("status") == "not_applicable":
                proto_path = "不涉及"
            else:
                proto_path = prototype.get("path") or "—"
            updated_at = data.get("updated_at") or ""
            rows.append(
                "| {slug} | {module} | {mode} | {status} | `{prd}` | `{proto}` | {updated} |".format(
                    slug=cell(slug),
                    module=cell(module),
                    mode=cell(source_mode),
                    status=cell(review_status),
                    prd=cell(prd_path),
                    proto=cell(proto_path),
                    updated=cell(updated_at),
                )
            )
    return HEADER + "\n".join(rows) + ("\n" if rows else ""), violations


def payload(ok: bool, repo: Path, violations: list[dict], **extra: object) -> dict:
    return {
        "ok": ok,
        "index": INDEX_REL,
        "repo": str(repo),
        "violations": violations,
        **extra,
    }


def cmd_generate(repo: Path) -> int:
    text, violations = render_index(repo)
    if violations:
        print(
            json.dumps(payload(False, repo, violations), ensure_ascii=False, indent=2)
        )
        return 1
    target = repo / INDEX_REL
    target.parent.mkdir(parents=True, exist_ok=True)
    old = target.read_text(encoding="utf-8") if target.is_file() else None
    if old != text:
        target.write_text(text, encoding="utf-8")
    print(
        json.dumps(
            payload(True, repo, [], written=old != text),
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_check(repo: Path) -> int:
    text, violations = render_index(repo)
    target = repo / INDEX_REL
    if not target.is_file():
        violations.append(
            {
                "code": "INTAKE_INDEX_MISSING",
                "message": f"缺少 {INDEX_REL}；运行 intake-index.py generate",
                "location": INDEX_REL,
            }
        )
    elif target.read_text(encoding="utf-8") != text:
        violations.append(
            {
                "code": "INTAKE_INDEX_DRIFT",
                "message": f"{INDEX_REL} 与 docs/spec/inputs/*.json 不一致",
                "location": INDEX_REL,
            }
        )
    print(
        json.dumps(
            payload(not violations, repo, violations), ensure_ascii=False, indent=2
        )
    )
    return 0 if not violations else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("generate", "check"):
        p = sub.add_parser(name)
        p.add_argument("--repo", default=".", help="项目根目录")
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    if args.command == "generate":
        return cmd_generate(repo)
    return cmd_check(repo)


if __name__ == "__main__":
    raise SystemExit(main())
