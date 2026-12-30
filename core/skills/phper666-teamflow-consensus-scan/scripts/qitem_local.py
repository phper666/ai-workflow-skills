#!/usr/bin/env python3
"""local-file Q-item CLI（确定性，stdlib only）。

把 local-file 载体的 Q-item 字段更新、三行回答、评论事件与结论状态做成原子操作。

用法：
  python3 qitem_local.py --repo . create --module coupon --req m1 --view BE \
    --answer-role PM --title "..." --question "..." --priority P0 \
    --consensus-version v1.2 --section "§8" --rule "CON-R-m1-004" \
    [--parent-story <关联 Story key 或 URL>]
  python3 qitem_local.py --repo . create-batch --json items.json
  python3 qitem_local.py --repo . answer --id Q-001 --conclusion "..." \
    --scope "..." --effective "..." [--by PM] [--date 2026-12-20]
  python3 qitem_local.py --repo . review --id Q-001 [--by PM] [--note "..."]
  python3 qitem_local.py --repo . close --id Q-001 [--by PM] [--location "..."]
  python3 qitem_local.py --repo . list
  python3 qitem_local.py --repo . check
  # 方案 A 多业务文档仓：按业务团队配置的 q-item 载体解析目录，默认编号加业务前缀
  python3 qitem_local.py --repo <docs-repo> --business <business|alias> create ...
退出码：0 成功；1 校验/状态错误；2 用法/IO 错误。
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys
from pathlib import Path
from typing import Any

FIELD_RE = re.compile(r"^- ([^：:]+)[：:](.*)$")
ID_RE = re.compile(r"^Q(?:-[A-Za-z0-9]+)*-\d{3}$")
ID_FILE_RE = re.compile(r"^Q(?:-[A-Za-z0-9]+)*-\d{3}\.md$")
PREFIX_RE = re.compile(r"^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$")
LEGACY_ID_FILE_RE = re.compile(r"^Q-(\d{3})\.md$")
PREFIXED_ID_FILE_RE = re.compile(r"^Q-([A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)-(\d{3})\.md$")


class QItemError(Exception):
    pass


def today() -> str:
    return _dt.date.today().isoformat()


def qitems_dir(repo: Path, override: str | None) -> Path:
    return Path(override).resolve() if override else repo / "docs/spec/q-items"


def parse_fields(lines: list[str]) -> dict[str, str]:
    fields: dict[str, str] = {}
    current: str | None = None
    for line in lines:
        match = FIELD_RE.match(line)
        if match:
            current = match.group(1).strip()
            fields[current] = match.group(2).strip()
            continue
        if current and line.startswith("  - "):
            continue
        if current and not line.startswith("#") and not line.startswith("- 评论"):
            if line.strip() and not fields[current]:
                fields[current] = line.strip()
            elif line.strip():
                fields[current] = f"{fields[current]}\n{line}".strip()
    return fields


def read_item(path: Path) -> tuple[list[str], dict[str, str]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return lines, parse_fields(lines)


def write_item(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def find_field_index(lines: list[str], name: str) -> int | None:
    prefix = f"- {name}："
    for index, line in enumerate(lines):
        if line.startswith(prefix) or line.startswith(f"- {name}:"):
            return index
    return None


def set_field(lines: list[str], name: str, value: str) -> None:
    index = find_field_index(lines, name)
    if index is None:
        raise QItemError(f"字段不存在: - {name}：")
    # 替换该字段及其续行（直到下一个顶级字段/评论区）
    end = index + 1
    while end < len(lines):
        line = lines[end]
        if line.startswith("- ") or line.startswith("## "):
            break
        if line.startswith("  - ") and name != "评论":
            break
        if name != "回答" and line.startswith("  "):
            break
        end += 1
    new_lines = value.splitlines() if value else [""]
    replacement = [f"- {name}：{new_lines[0]}", *new_lines[1:]]
    lines[index:end] = replacement


def get_field(lines: list[str], name: str) -> str:
    index = find_field_index(lines, name)
    if index is None:
        return ""
    end = index + 1
    while end < len(lines):
        line = lines[end]
        if line.startswith("- ") or line.startswith("## "):
            break
        if line.startswith("  - ") and name != "评论":
            break
        if name != "回答" and line.startswith("  "):
            break
        end += 1
    block = lines[index:end]
    inline = (
        block[0].split("：", 1)[-1] if "：" in block[0] else block[0].split(":", 1)[-1]
    )
    parts = [inline.strip()] + [line.strip() for line in block[1:] if line.strip()]
    return "\n".join(part for part in parts if part)


def append_comment(lines: list[str], envelope: str, body_lines: list[str]) -> None:
    index = find_field_index(lines, "评论")
    if index is None:
        lines.append("- 评论：")
        index = len(lines) - 1
    # 评论区固定位于文件末尾；先去掉尾部空行
    while lines and lines[-1] == "":
        lines.pop()
    lines.append(f"  - {envelope}")
    for body in body_lines:
        lines.append(f"    {body}")


def all_ids(repo: Path, override: str | None, prefix: str | None = None) -> list[int]:
    directory = qitems_dir(repo, override)
    if not directory.is_dir():
        return []
    ids: list[int] = []
    for path in directory.glob("Q-*.md"):
        if prefix:
            match = PREFIXED_ID_FILE_RE.match(path.name)
            if match and match.group(1) == prefix:
                ids.append(int(match.group(2)))
        else:
            match = LEGACY_ID_FILE_RE.match(path.name)
            if match:
                ids.append(int(match.group(1)))
    return sorted(ids)


def next_id(repo: Path, override: str | None, prefix: str | None = None) -> str:
    if prefix is not None and not PREFIX_RE.fullmatch(prefix):
        raise QItemError(f"Q-item 前缀不合法: {prefix}（仅字母/数字/连字符）")
    ids = all_ids(repo, override, prefix)
    seq = (max(ids) + 1) if ids else 1
    return f"Q-{prefix}-{seq:03d}" if prefix else f"Q-{seq:03d}"


def item_path(repo: Path, qid: str, override: str | None) -> Path:
    if not ID_RE.match(qid):
        raise QItemError(f"Q-item 编号格式不合法: {qid}（应如 Q-001）")
    return qitems_dir(repo, override) / f"{qid}.md"


def create_one(
    repo: Path,
    directory_override: str | None,
    spec: dict[str, Any],
    *,
    requested_id: str | None = None,
    force: bool = False,
    prefix: str | None = None,
) -> dict[str, Any]:
    qid = requested_id or spec.get("id") or next_id(repo, directory_override, prefix)
    if not ID_RE.match(qid):
        raise QItemError(f"Q-item 编号格式不合法: {qid}（应如 Q-001）")
    module = str(spec.get("module", "")).strip()
    req = str(spec.get("req", "")).strip()
    view = str(spec.get("view", "")).strip()
    answer_role = str(spec.get("answer_role", "")).strip()
    title = str(spec.get("title", "")).strip()
    question = str(spec.get("question", "")).strip()
    priority = str(spec.get("priority", "P1")).strip()
    consensus_version = str(spec.get("consensus_version", "")).strip()
    section = str(spec.get("section", "§8")).strip()
    rule = str(spec.get("rule", "")).strip() or "—"
    created_by = str(spec.get("created_by", "")).strip() or view
    parent_story = str(spec.get("parent_story", "")).strip()
    writeback = str(spec.get("writeback", "")).strip() or (
        f"docs/spec/共识-{module}-{req}.md {section} / §11"
    )
    missing = [
        name
        for name, value in [
            ("module", module),
            ("req", req),
            ("view", view),
            ("answer-role", answer_role),
            ("title", title),
            ("question", question),
            ("consensus-version", consensus_version),
        ]
        if not value
    ]
    if missing:
        raise QItemError(f"create 缺少必填项: {', '.join(missing)}")
    target = item_path(repo, qid, directory_override)
    if target.exists() and not force:
        raise QItemError(f"{qid} 已存在: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# [{qid}][{module}][{req}][{view}] {title}",
        "",
        f"- 编号：{qid}",
        f"- 问题：{question}",
        f"- 优先级：{priority}",
        f"- 待确认角色：{answer_role}",
        f"- 创建人：{created_by}",
        f"- 共识版本：{consensus_version}",
        f"- 章节：{section}",
        f"- 规则编号：{rule}",
        f"- 关联 Story：{parent_story or '—'}",
        "- 状态：open",
        "- 回答：",
        f"- 回写位置：{writeback}",
        "- 复核人：",
        "- 评论：",
    ]
    write_item(target, lines)
    return {
        "ok": True,
        "id": qid,
        "file": str(target),
        "status": "open",
        "parent_story": parent_story,
        "action": "create",
    }


def load_item(
    repo: Path, qid: str, override: str | None
) -> tuple[Path, list[str], dict[str, str]]:
    path = item_path(repo, qid, override)
    if not path.is_file():
        raise QItemError(f"Q-item 不存在: {path}")
    lines, fields = read_item(path)
    return path, lines, fields


def cmd_create(args: argparse.Namespace, repo: Path) -> dict[str, Any]:
    spec = {
        "id": args.id,
        "module": args.module,
        "req": args.req,
        "view": args.view,
        "answer_role": args.answer_role,
        "title": args.title,
        "question": args.question,
        "priority": args.priority,
        "consensus_version": args.consensus_version,
        "section": args.section,
        "rule": args.rule,
        "created_by": args.created_by,
        "writeback": args.writeback,
        "parent_story": args.parent_story,
    }
    return create_one(
        repo,
        args.dir,
        spec,
        requested_id=args.id,
        force=args.force,
        prefix=args.id_prefix,
    )


def cmd_create_batch(args: argparse.Namespace, repo: Path) -> dict[str, Any]:
    path = Path(args.json)
    if args.json == "-":
        payload = json.load(sys.stdin)
    else:
        payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise QItemError("create-batch --json 需要 JSON 数组")
    created: list[dict[str, Any]] = []
    for spec in payload:
        if not isinstance(spec, dict):
            raise QItemError("create-batch 数组元素必须是对象")
        created.append(
            create_one(
                repo,
                args.dir,
                spec,
                requested_id=spec.get("id"),
                force=args.force,
                prefix=spec.get("prefix", args.id_prefix),
            )
        )
    return {
        "ok": True,
        "action": "create-batch",
        "items": created,
        "count": len(created),
    }


def cmd_answer(args: argparse.Namespace, repo: Path) -> dict[str, Any]:
    path, lines, fields = load_item(repo, args.id, args.dir)
    status = fields.get("状态", "")
    if status == "closed" and not args.force:
        raise QItemError(f"{args.id} 已 closed，重新回答需 --force")
    for name, value in [
        ("--conclusion", args.conclusion),
        ("--scope", args.scope),
        ("--effective", args.effective),
    ]:
        if not value.strip():
            raise QItemError(f"answer 缺少 {name}")
    answer_text = (
        f"结论：{args.conclusion.strip()}\n"
        f"适用范围：{args.scope.strip()}\n"
        f"生效时间：{args.effective.strip()}"
    )
    set_field(lines, "状态", "answered")
    set_field(lines, "回答", answer_text)
    append_comment(
        lines,
        f"【回答】 {args.by} {args.date}",
        [
            f"结论：{args.conclusion.strip()}",
            f"适用范围：{args.scope.strip()}",
            f"生效时间：{args.effective.strip()}",
        ],
    )
    write_item(path, lines)
    return {
        "ok": True,
        "id": args.id,
        "status": "answered",
        "action": "answer",
        "file": str(path),
    }


def cmd_review(args: argparse.Namespace, repo: Path) -> dict[str, Any]:
    path, lines, fields = load_item(repo, args.id, args.dir)
    status = fields.get("状态", "")
    if status not in ("answered", "pending_review"):
        raise QItemError(f"{args.id} 当前状态为 {status}，需先 answered 才能 review")
    if not get_field(lines, "回答"):
        raise QItemError(f"{args.id} 缺少回答，不能 review")
    set_field(lines, "状态", "pending_review")
    set_field(lines, "复核人", args.by)
    append_comment(lines, f"【复核】 {args.by} {args.date}", [args.note.strip()])
    write_item(path, lines)
    return {
        "ok": True,
        "id": args.id,
        "status": "pending_review",
        "action": "review",
        "file": str(path),
    }


def cmd_close(args: argparse.Namespace, repo: Path) -> dict[str, Any]:
    path, lines, fields = load_item(repo, args.id, args.dir)
    status = fields.get("状态", "")
    if status != "pending_review":
        raise QItemError(
            f"{args.id} 当前状态为 {status}，需先 pending_review 才能 close"
        )
    if args.location:
        set_field(lines, "回写位置", args.location.strip())
    location = get_field(lines, "回写位置") or "（未填写回写位置）"
    set_field(lines, "状态", "closed")
    append_comment(lines, f"【回写确认】 {args.by} {args.date}", [f"已回写 {location}"])
    write_item(path, lines)
    return {
        "ok": True,
        "id": args.id,
        "status": "closed",
        "action": "close",
        "file": str(path),
    }


def cmd_list(args: argparse.Namespace, repo: Path) -> dict[str, Any]:
    directory = qitems_dir(repo, args.dir)
    rows: list[dict[str, Any]] = []
    if directory.is_dir():
        for path in sorted(directory.glob("Q-*.md")):
            if not ID_FILE_RE.match(path.name):
                continue
            lines, fields = read_item(path)
            title = lines[0].lstrip("# ").strip() if lines else path.stem
            rows.append(
                {
                    "id": fields.get("编号") or path.stem,
                    "status": fields.get("状态", ""),
                    "priority": fields.get("优先级", ""),
                    "answer_role": fields.get("待确认角色", ""),
                    "consensus_version": fields.get("共识版本", ""),
                    "title": title,
                    "file": str(path),
                }
            )
    return {"ok": True, "action": "list", "count": len(rows), "items": rows}


def check_item(lines: list[str], fields: dict[str, str]) -> list[dict[str, str]]:
    problems: list[dict[str, str]] = []
    qid = fields.get("编号", "?")
    for field in (
        "编号",
        "问题",
        "优先级",
        "待确认角色",
        "共识版本",
        "章节",
        "规则编号",
        "状态",
        "回写位置",
        "评论",
    ):
        if find_field_index(lines, field) is None:
            problems.append(
                {"id": qid, "code": "MISSING_FIELD", "message": f"缺少字段: {field}"}
            )
    status = fields.get("状态", "")
    if status not in {"open", "answered", "pending_review", "closed"}:
        problems.append(
            {"id": qid, "code": "INVALID_STATUS", "message": f"非法状态: {status}"}
        )
    text = "\n".join(lines)
    if status in {"answered", "pending_review", "closed"}:
        if not get_field(lines, "回答") or "【回答】" not in text:
            problems.append(
                {
                    "id": qid,
                    "code": "ANSWER_MISSING",
                    "message": f"{status} 需要回答字段与【回答】评论",
                }
            )
    if status in {"pending_review", "closed"}:
        if "【复核】" not in text:
            problems.append(
                {
                    "id": qid,
                    "code": "REVIEW_MISSING",
                    "message": f"{status} 需要【复核】评论",
                }
            )
    if status == "closed" and "【回写确认】" not in text:
        problems.append(
            {
                "id": qid,
                "code": "WRITEBACK_MISSING",
                "message": "closed 需要【回写确认】评论",
            }
        )
    return problems


def cmd_check(args: argparse.Namespace, repo: Path) -> dict[str, Any]:
    directory = qitems_dir(repo, args.dir)
    violations: list[dict[str, str]] = []
    count = 0
    if directory.is_dir():
        for path in sorted(directory.glob("Q-*.md")):
            if not ID_FILE_RE.match(path.name):
                continue
            count += 1
            lines, fields = read_item(path)
            for problem in check_item(lines, fields):
                problem["file"] = str(path)
                violations.append(problem)
    return {
        "ok": not violations,
        "action": "check",
        "count": count,
        "violations": violations,
    }


COMMANDS = {
    "create": cmd_create,
    "create-batch": cmd_create_batch,
    "answer": cmd_answer,
    "review": cmd_review,
    "close": cmd_close,
    "list": cmd_list,
    "check": cmd_check,
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--dir", help="Q-items 目录（默认 repo/docs/spec/q-items）")
    parser.add_argument(
        "--business",
        help="方案 A 多业务文档仓业务标识/别名；读取团队配置 q-item 载体并默认加业务前缀",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    create = sub.add_parser("create", help="创建单个 Q-item")
    create.add_argument("--id")
    create.add_argument("--id-prefix", help="项目/业务前缀，自动编号 Q-<prefix>-001")
    create.add_argument("--module", required=True)
    create.add_argument("--req", required=True)
    create.add_argument("--view", required=True)
    create.add_argument("--answer-role", required=True)
    create.add_argument("--title", required=True)
    create.add_argument("--question", required=True)
    create.add_argument("--priority", default="P1")
    create.add_argument("--consensus-version", required=True)
    create.add_argument("--section", default="§8")
    create.add_argument("--rule", default="")
    create.add_argument("--created-by", default="")
    create.add_argument("--writeback", default="")
    create.add_argument(
        "--parent-story", default="", help="关联父 Story key 或 URL（可选）"
    )
    create.add_argument("--force", action="store_true")

    batch = sub.add_parser("create-batch", help="从 JSON 数组批量创建 Q-item")
    batch.add_argument("--json", required=True, help="JSON 文件路径，或 - 读 stdin")
    batch.add_argument("--id-prefix", help="批默认前缀，自动编号 Q-<prefix>-001")
    batch.add_argument("--force", action="store_true")

    answer = sub.add_parser("answer", help="回答并置 answered")
    answer.add_argument("--id", required=True)
    answer.add_argument("--conclusion", required=True)
    answer.add_argument("--scope", required=True)
    answer.add_argument("--effective", required=True)
    answer.add_argument("--by", default="PM")
    answer.add_argument("--date", default=today())
    answer.add_argument("--force", action="store_true")

    review = sub.add_parser("review", help="复核并置 pending_review")
    review.add_argument("--id", required=True)
    review.add_argument("--by", default="PM")
    review.add_argument("--date", default=today())
    review.add_argument("--note", default="复核通过：回答单义，共识已回写。")

    close = sub.add_parser("close", help="回写确认并置 closed")
    close.add_argument("--id", required=True)
    close.add_argument("--by", default="PM")
    close.add_argument("--date", default=today())
    close.add_argument("--location", default="")

    sub.add_parser("list", help="列出 Q-items（JSON）")
    sub.add_parser("check", help="校验 Q-item 字段与状态/评论双证")
    return parser


def load_workflow_config():
    here = Path(__file__).resolve()
    for base in here.parents:
        candidate = base / "scripts" / "workflow_config.py"
        if candidate.is_file():
            if str(candidate.parent) not in sys.path:
                sys.path.insert(0, str(candidate.parent))
            import workflow_config

            return workflow_config
    raise QItemError(
        "WORKFLOW_CONFIG_NOT_FOUND: --business 需要 ai-workflow-skills 仓库的 scripts/workflow_config.py"
    )


def apply_business(args: argparse.Namespace, repo: Path) -> None:
    if not getattr(args, "business", None):
        return
    wc = load_workflow_config()
    try:
        info = wc.resolve_business(repo, business=args.business)
    except wc.ConfigError as exc:
        raise QItemError(f"{exc.code}: {exc.message}") from exc
    carrier = info["team_config"]["q_item"]
    if str(carrier.get("idType", "")).lower() not in {"local-file", "localfile"}:
        raise QItemError(
            f"Q_ITEM_NOT_LOCAL: 业务 {info['business_id']} 的 q-item 载体不是 local-file（{carrier.get('idType')}）"
        )
    docs_root = Path(info["docs_root"])
    raw = Path(carrier["id"])
    if raw.is_absolute():
        raise QItemError("INVALID_LOCAL_QITEM_DIR: q-item 载体 id 不能是绝对路径")
    target = (docs_root / raw).resolve()
    if not target.is_relative_to(docs_root):
        raise QItemError(f"INVALID_LOCAL_QITEM_DIR: q-item 目录逃逸业务 docs 根: {raw}")
    if not args.dir:
        args.dir = str(target)
    if hasattr(args, "id_prefix") and not args.id_prefix:
        args.id_prefix = info["business_id"]


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    try:
        apply_business(args, repo)
        result = COMMANDS[args.command](args, repo)
    except (QItemError, json.JSONDecodeError, OSError) as exc:
        print(
            json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2)
        )
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok", False) else 1


if __name__ == "__main__":
    raise SystemExit(main())
