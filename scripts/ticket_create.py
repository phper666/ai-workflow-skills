#!/usr/bin/env python3
"""本地文件载体（local-file）Task/Subtask/Bug ticket 确定性创建（stdlib only）。

用法：
  python3 scripts/ticket_create.py create --repo <docs-repo> [--business <id|alias>] \
    --type Task|Subtask|Bug --module <模块> --title <标题> [--slug <需求标识>] \
    [--parent-story <父/关联 Story key 或 URL>] [--description ...] [--acceptance ...] \
    [--priority P0|P1|P2|...] [--assignee <成员id>] \
    [--environment <发现环境>] [--baseline <发布基线tag/commit>] \
    [--repro <复现步骤>] [--expected <期望结果>] [--actual <实际结果>] \
    [--evidence <日志/截图路径或链接>] [--impact <影响范围>] \
    [--confirm]

默认只预览（不落盘）；加 --confirm 才写入 `<docs_root>/<ticket 载体 id>/<KEY>.md`。
非 local-file 载体或外部 PM 平台请走 carrier adapter 的 createItem（本脚本不处理）。
退出码：0 成功；1 校验/错误；2 用法错误。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from workflow_config import ConfigError, resolve_business
from ticket_ai import local_ticket_dir, next_local_key, parse_ticket_file

BUG_REQUIRED = (
    ("environment", "发现环境"),
    ("baseline", "发布基线"),
    ("repro", "复现步骤"),
    ("expected", "期望结果"),
    ("actual", "实际结果"),
    ("evidence", "证据"),
)


def fail(code: str, message: str) -> dict:
    return {"ok": False, "error": code, "message": message}


def resolve_assignee(info: dict, member_id: str) -> tuple[str, str]:
    if not member_id:
        return "未指派", ""
    members = info.get("members") or {}
    member = members.get(member_id)
    if not member:
        raise ConfigError("UNKNOWN_MEMBER", f"未知成员 id: {member_id}")
    if member.get("status") != "active":
        raise ConfigError(
            "MEMBER_LEFT",
            f"成员 {member_id} 非在职（status={member.get('status')}），禁止新分配",
        )
    return str(member.get("name") or member_id), member_id


def build_markdown(
    *,
    key: str,
    ticket_type: str,
    module: str,
    slug: str,
    title: str,
    parent: str,
    priority: str,
    assignee: str,
    assignee_id: str,
    business_id: str,
    description: str,
    acceptance: str,
    environment: str,
    baseline: str,
    repro: str,
    expected: str,
    actual: str,
    evidence: str,
    impact: str,
) -> str:
    lines = [
        f"# [{key}][{module}][{slug}] {title}",
        "",
        f"- 编号：{key}",
        f"- 标题：{title}",
        f"- 类型：{ticket_type}",
        "- 角色：—",
        f"- 父 ticket：{parent or '—'}",
        f"- 模块：{module}",
        f"- 需求标识：{slug}",
        "- 工作流：—",
        "- 状态：Todo",
        f"- 优先级：{priority}",
        f"- 负责人：{assignee}",
        f"- 负责人ID：{assignee_id}",
        f"- 团队：{business_id}",
    ]
    if ticket_type == "Bug":
        lines += [
            f"- 发现环境：{environment}",
            f"- 发布基线：{baseline}",
            f"- 复现步骤：{repro}",
            f"- 期望结果：{expected}",
            f"- 实际结果：{actual}",
            f"- 证据：{evidence}",
            f"- 影响范围：{impact or '待确认'}",
            "",
            "## 1. 背景与影响",
            "",
            description or "待补充",
            "",
            "## 2. 复现步骤",
            "",
            repro,
            "",
            "## 3. 期望结果",
            "",
            expected,
            "",
            "## 4. 实际结果",
            "",
            actual,
            "",
            "## 5. 证据",
            "",
            evidence,
            "",
            "## 6. 影响范围",
            "",
            impact or "待确认",
            "",
        ]
    else:
        lines += [
            "",
            "## 描述",
            "",
            description or "待补充",
            "",
            "## 验收 / DoD",
            "",
            acceptance or "待补充",
            "",
        ]
    return "\n".join(lines)


def cmd_create(args: argparse.Namespace) -> int:
    try:
        info = resolve_business(Path(args.repo), business=args.business)
        team = info["team_config"]
        carrier = team["ticket"]
        if str(carrier.get("idType", "")).lower() not in {
            "local-file",
            "localfile",
        }:
            raise ConfigError(
                "LOCAL_FILE_ONLY",
                f"当前 ticket 载体 idType={carrier.get('idType')!r} 不是 local-file；请按 carrier adapter createItem 创建",
            )
        if not args.title.strip():
            raise ConfigError("MISSING_TITLE", "缺少 --title")
        if not args.module.strip():
            raise ConfigError("MISSING_MODULE", "缺少 --module")
        if args.type == "Bug":
            missing = [
                flag
                for attr, flag in BUG_REQUIRED
                if not str(getattr(args, attr)).strip()
            ]
            if missing:
                raise ConfigError(
                    "MISSING_BUG_FIELD",
                    "Bug ticket 缺少必填字段: " + ", ".join(missing),
                )
        slug = (args.slug or "").strip() or "—"
        parent = (args.parent_story or "").strip()
        if args.type == "Subtask" and not parent:
            raise ConfigError(
                "MISSING_PARENT_STORY",
                "Subtask 必填 --parent-story <父 Story key 或 URL>",
            )
        parent = parent or "—"
        priority = (args.priority or "").strip() or "待确认"
        assignee, assignee_id = resolve_assignee(info, (args.assignee or "").strip())
        ticket_dir = local_ticket_dir(info)
        key = next_local_key(ticket_dir, info["business_id"])
        path = ticket_dir / f"{key}.md"
        if path.exists():
            raise ConfigError("KEY_COLLISION", f"目标 ticket 文件已存在: {path}")
        text = build_markdown(
            key=key,
            ticket_type=args.type,
            module=args.module.strip(),
            slug=slug,
            title=args.title.strip(),
            parent=parent,
            priority=priority,
            assignee=assignee,
            assignee_id=assignee_id,
            business_id=info["business_id"],
            description=args.description.strip(),
            acceptance=args.acceptance.strip(),
            environment=args.environment.strip(),
            baseline=args.baseline.strip(),
            repro=args.repro.strip(),
            expected=args.expected.strip(),
            actual=args.actual.strip(),
            evidence=args.evidence.strip(),
            impact=args.impact.strip(),
        )
        payload = {
            "ok": True,
            "mode": "preview" if not args.confirm else "created",
            "requires_confirmation": not args.confirm,
            "business": info["business_id"],
            "carrier": carrier,
            "ticket": {
                "key": key,
                "path": str(path),
                "type": args.type,
                "module": args.module.strip(),
                "slug": slug,
                "title": args.title.strip(),
                "parent": parent,
                "parent_story": "" if parent == "—" else parent,
                "priority": priority,
                "assignee": assignee,
                "assignee_id": assignee_id,
                "environment": args.environment.strip(),
                "baseline": args.baseline.strip(),
            },
            "markdown": text,
        }
        if not args.confirm:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 0
        ticket_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        parsed = parse_ticket_file(path)
        expected_parent = "" if parent == "—" else parent
        ok = (
            parsed["key"] == key
            and parsed["kind"] == args.type
            and parsed["module"] == args.module.strip()
            and parsed["slug"] == slug
            and parsed["title"] == args.title.strip()
            and parsed["parent"] == expected_parent
        )
        if assignee_id:
            ok = ok and parsed["assignee_id"] == assignee_id
        if args.type == "Bug":
            ok = ok and all(
                token in parsed["text"]
                for token in (
                    args.environment.strip(),
                    args.repro.strip(),
                    args.evidence.strip(),
                )
            )
        if not ok:
            raise ConfigError("READBACK_MISMATCH", f"ticket 回读校验失败: {path}")
        payload["readback"] = {
            "key": parsed["key"],
            "kind": parsed["kind"],
            "status": parsed["status"],
            "path": parsed["path"],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    except ConfigError as exc:
        print(json.dumps(fail(exc.code, exc.message), ensure_ascii=False, indent=2))
        return 1


def build_args() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("create", help="创建 local-file Task/Subtask/Bug ticket")
    p.add_argument("--repo", default=".", help="文档仓目录")
    p.add_argument("--business", help="多业务标识/别名")
    p.add_argument("--type", required=True, choices=("Task", "Subtask", "Bug"))
    p.add_argument("--module", required=True)
    p.add_argument("--slug", default="", help="需求标识（独立 bug 可空）")
    p.add_argument("--title", required=True)
    p.add_argument(
        "--parent-story",
        "--parent",
        dest="parent_story",
        default="",
        help="父/关联 Story key 或 URL（Subtask 必填；Task/Bug 可选）",
    )
    p.add_argument("--description", default="")
    p.add_argument("--acceptance", default="", help="验收/DoD（Task/Subtask）")
    p.add_argument("--priority", default="")
    p.add_argument("--assignee", default="", help="成员 id（可选；未指定保持未指派）")
    p.add_argument("--environment", default="", help="发现/目标环境（Bug 必填）")
    p.add_argument("--baseline", default="", help="发布基线 tag/commit（Bug 必填）")
    p.add_argument("--repro", default="", help="复现步骤（Bug 必填）")
    p.add_argument("--expected", default="", help="期望结果（Bug 必填）")
    p.add_argument("--actual", default="", help="实际结果（Bug 必填）")
    p.add_argument("--evidence", default="", help="证据路径/链接（Bug 必填）")
    p.add_argument("--impact", default="", help="影响范围（Bug 可选）")
    p.add_argument("--confirm", action="store_true", help="确认写入 ticket 文件")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_args()
    args = parser.parse_args(argv)
    if args.command == "create":
        return cmd_create(args)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
