#!/usr/bin/env python3
"""旧项目输入元数据回填草稿生成器（不直接标 accepted）。

扫描旧项目已有 docs/prd/<date>-<slug>-prd.md 与 docs/prototype/<date>-<slug>-prototype/，
在 docs/spec/inputs/ 生成 pending_changes 的输入草稿与回填审查记录，便于按 intake 流程补齐确认；
默认 plan/dry-run；apply --confirm 才写入；不覆盖已有 inputs，不标 accepted。
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

PRD_RE = re.compile(r"^(?:\d{4}-\d{2}-\d{2}-)?(.+)-prd\.md$")
PROTO_RE = re.compile(r"^(?:\d{4}-\d{2}-\d{2}-)?(.+)-prototype$")


def _now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def discover(repo: Path, only_slug: str | None = None) -> list[dict]:
    prd_map: dict[str, str] = {}
    proto_map: dict[str, str] = {}
    prd_dir = repo / "docs/prd"
    if prd_dir.is_dir():
        for path in sorted(prd_dir.glob("*-prd.md")):
            match = PRD_RE.match(path.name)
            slug = match.group(1) if match else path.name[: -len("-prd.md")]
            if only_slug and slug != only_slug:
                continue
            prd_map[slug] = path.relative_to(repo).as_posix()
    proto_dir = repo / "docs/prototype"
    if proto_dir.is_dir():
        for path in sorted(proto_dir.glob("*-prototype")):
            if not path.is_dir():
                continue
            match = PROTO_RE.match(path.name)
            slug = match.group(1) if match else path.name[: -len("-prototype")]
            if only_slug and slug != only_slug:
                continue
            proto_map[slug] = path.relative_to(repo).as_posix()
    slugs = sorted(set(prd_map) | set(proto_map))
    drafts = []
    for slug in slugs:
        input_rel = f"docs/spec/inputs/{slug}.json"
        existing = (repo / input_rel).is_file()
        drafts.append(
            {
                "slug": slug,
                "prd": prd_map.get(slug),
                "prototype": proto_map.get(slug),
                "input_path": input_rel,
                "review_path": f"docs/spec/inputs/{slug}-review.md",
                "exists": existing,
            }
        )
    return drafts


def build_draft(repo: Path, draft: dict) -> tuple[dict, str]:
    slug = draft["slug"]
    prd = draft["prd"]
    prototype = draft["prototype"]
    now = _now_iso()
    review_lines = [
        f"# 存量输入回填审查记录（{slug}）",
        "",
        f"- 发现历史 PRD：`{prd}`" if prd else "- 发现历史 PRD：无",
        f"- 发现历史原型：`{prototype}`" if prototype else "- 发现历史原型：无",
        "- 当前状态：`pending_changes`（迁移草稿，未 accepted）",
        f"- 更新时间：{now}",
        "",
        "> 本记录仅用于把历史项目纳入 intake 元数据；不会自动标 accepted，也不会改动现有 PRD/原型。",
        "",
        "## 待确认项",
        "",
        "| 编号 | 类型 | 问题与证据 | 修改要求 | 产品回复 | 处置 |",
        "|:--|:--|:--|:--|:--|:--|",
        "| R-001 | 历史输入 | 旧项目已有 PRD/原型但无 intake 元数据 | 产品/PM 确认当前版本、来源、负责人与验收口径；确认后按模板填写 baseline 与 acceptance | 待确认 | open |",
        "",
        "## 回填说明",
        "",
        "- 确认后由 AI 按 `input-metadata-template.json` 生成 accepted 元数据与真实 sha256；",
        f"- PRD：`{prd or '无'}`；原型：`{prototype or '无'}`；",
        "- 如原项目没有原型且为非 UI 需求，在产品确认后写 `prototype.status=not_applicable`。",
        "",
    ]
    data = {
        "schema": 2,
        "slug": slug,
        "module": "<待确认模块>",
        "title": f"历史需求迁移：{slug}",
        "source_mode": "external",
        "ui_impact": bool(prototype),
        "review": {
            "required": True,
            "status": "pending_changes",
            "record": draft["review_path"],
            "round": 1,
        },
        "owners": {},
        "acceptance": None,
        "baseline": None,
        "updated_at": now,
    }
    return data, "\n".join(review_lines) + "\n"


def cmd_plan(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    drafts = discover(repo, args.slug)
    print(
        json.dumps(
            {
                "ok": True,
                "applied": False,
                "drafts": drafts,
                "note": "仅扫描；apply --confirm 才写入 pending_changes 迁移草稿（不标 accepted）",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_apply(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    drafts = [d for d in discover(repo, args.slug) if not d["exists"]]
    payload = {
        "ok": True,
        "applied": False,
        "changed": False,
        "written": [],
        "skipped_existing": [
            d["input_path"] for d in discover(repo, args.slug) if d["exists"]
        ],
    }
    if not args.confirm:
        payload["would_write"] = [d["input_path"] for d in drafts]
        payload["message"] = "dry-run; pass --confirm to write"
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    written = []
    for draft in drafts:
        data, review_text = build_draft(repo, draft)
        input_path = repo / draft["input_path"]
        input_path.parent.mkdir(parents=True, exist_ok=True)
        input_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        review_path = repo / draft["review_path"]
        if not review_path.exists():
            review_path.write_text(review_text, encoding="utf-8")
        written.append(draft["input_path"])
    payload.update({"applied": True, "changed": bool(written), "written": written})
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    plan = sub.add_parser("plan", help="扫描旧项目已有 PRD/原型，列出回填草稿计划")
    plan.add_argument("--repo", default=".")
    plan.add_argument("--slug", default=None)
    plan.set_defaults(func=cmd_plan)
    apply = sub.add_parser("apply", help="写入 pending_changes 回填草稿")
    apply.add_argument("--repo", default=".")
    apply.add_argument("--slug", default=None)
    apply.add_argument("--confirm", action="store_true")
    apply.set_defaults(func=cmd_apply)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
