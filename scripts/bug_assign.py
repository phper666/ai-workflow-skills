#!/usr/bin/env python3
"""BUG 归属候选与指派（schema v2，stdlib only，AI 只提议不拍板）。

流程：QA 提单 -> AI 读需求负责人/工作流（或角色名册）提议候选 -> QA/负责人确认
-> 按成员目录 accounts[platform] 取账号指派（local-file 改工单文件；外部载体输出 adapter 载荷）。

用法：
  python3 scripts/bug_assign.py propose --repo <docs-repo> --business <id|alias> [--slug <slug>] [--module <module>] [--role be|fe|qa|pm] [--ticket-key <KEY>]
  python3 scripts/bug_assign.py assign --repo <docs-repo> --business <id|alias> --member <id> --ticket-key <KEY> [--confirm]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from workflow_config import (
    ConfigError,
    ROLE_KEYS,
    account_for_platform,
    normalize_owners,
    resolve_business,
    validate_input_data,
)


def fail(code: str, message: str, **extra: object) -> dict:
    return {"ok": False, "error": code, "message": message, **extra}


def _input_path(info: dict, slug: str) -> Path:
    return Path(info["docs_root"]) / "docs/spec/inputs" / f"{slug}.json"


def _load_input(info: dict, slug: str) -> dict:
    path = _input_path(info, slug)
    if not path.is_file():
        raise ConfigError("INPUT_NOT_FOUND", f"缺少需求输入基线: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError("INVALID_INPUT", f"{path}: JSON 解析失败: {exc}") from exc
    violations, _ = validate_input_data(
        data,
        path=path,
        business_id=info["business_id"],
        docs_root=Path(info["docs_root"]),
        root=Path(info["repo"]),
        members=info["members"],
        registry=info.get("registry"),
        platform=info["team_config"]["platform"],
    )
    if violations:
        detail = "; ".join(f"{v['code']}: {v['message']}" for v in violations[:5])
        raise ConfigError("INVALID_INPUT", detail)
    return data


def _ids(value: object) -> list[str]:
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    return []


def _candidate(info: dict, member_id: str, platform: str, source: str, role: str, workstream: str) -> dict:
    member = info["members"].get(member_id)
    if not member:
        return {
            "member": member_id,
            "name": "",
            "role": role,
            "workstream": workstream,
            "source": source,
            "status": "unknown",
            "account": "",
            "can_assign": False,
            "reason": "UNKNOWN_MEMBER",
        }
    account = account_for_platform(member, platform)
    can_assign = member.get("status") == "active" and bool(account)
    reason = ""
    if member.get("status") != "active":
        reason = "MEMBER_LEFT"
    elif not account:
        reason = "MISSING_PLATFORM_ACCOUNT"
    return {
        "member": member_id,
        "name": member["name"],
        "role": role,
        "workstream": workstream,
        "source": source,
        "status": member.get("status"),
        "account": account,
        "can_assign": can_assign,
        "reason": reason,
    }


def propose(info: dict, args: argparse.Namespace) -> dict:
    platform = info["team_config"]["platform"]
    roles_filter = [args.role] if args.role else list(ROLE_KEYS)
    candidates: list[dict] = []
    if args.slug:
        data = _load_input(info, args.slug)
        owners = normalize_owners(data)
        for ws in data.get("workstreams") or []:
            if not isinstance(ws, dict):
                continue
            for role, val in (ws.get("owners") or {}).items():
                if role not in roles_filter:
                    continue
                for mid in _ids(val):
                    candidates.append(
                        _candidate(info, mid, platform, "inputs.workstreams", role, str(ws.get("id", "")))
                    )
        for role in roles_filter:
            for mid in owners.get(role, []):
                candidates.append(_candidate(info, mid, platform, "inputs.owners", role, ""))
        basis = f"inputs/{args.slug}.json owners/workstreams"
    else:
        for role in roles_filter:
            for mid in info["team_config"].get("roles", {}).get(role, []):
                candidates.append(_candidate(info, mid, platform, "team_config.roles", role, ""))
        basis = "team_config.roles 候选名册（独立 bug，未绑定需求）"
    seen: set[tuple[str, str]] = set()
    unique: list[dict] = []
    for item in candidates:
        key = (item["member"], item["role"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    current_assignee = ""
    if args.ticket_key and platform == "local-file":
        from ticket_ai import local_ticket_dir, parse_ticket_file

        for ticket_path in sorted(local_ticket_dir(info).glob("T-*.md")):
            parsed = parse_ticket_file(ticket_path)
            if parsed["key"] == args.ticket_key:
                current_assignee = parsed.get("assignee_id") or parsed.get("assignee", "")
                break
    return {
        "ok": True,
        "mode": "proposal",
        "requires_confirmation": True,
        "business": info["business_id"],
        "platform": platform,
        "ticket_key": args.ticket_key or "",
        "current_assignee": current_assignee,
        "basis": basis,
        "candidates": unique,
        "note": "AI 只给候选与依据，需 QA/负责人确认后调用 assign；不自动指派",
    }


def assign(info: dict, args: argparse.Namespace) -> dict:
    platform = info["team_config"]["platform"]
    member = info["members"].get(args.member)
    if not member:
        raise ConfigError("UNKNOWN_MEMBER", f"未知成员 id: {args.member}")
    if member.get("status") != "active":
        raise ConfigError(
            "MEMBER_LEFT", f"成员 {args.member} 非在职（status={member.get('status')}），禁止新分配"
        )
    account = account_for_platform(member, platform)
    if platform != "local-file" and not account:
        raise ConfigError(
            "MISSING_PLATFORM_ACCOUNT",
            f"成员 {args.member} 缺少平台 {platform} 账号（团队成员目录.json accounts）",
        )
    ticket_key = args.ticket_key
    if platform != "local-file":
        target = {
            "platform": platform,
            "idType": info["team_config"]["ticket"]["idType"],
            "id": info["team_config"]["ticket"]["id"],
        }
        payload = {
            "action": "updateItem",
            "key": ticket_key,
            "target": target,
            "fields": {
                "assignee": account,
                "assigneeId": account,
                "assigneeName": member["name"],
                "assigneeMemberId": member["id"],
                "team": info["business_id"],
            },
        }
        if not args.confirm:
            return {
                "ok": True,
                "mode": "assign_preview",
                "requires_confirmation": True,
                "ticket_key": ticket_key,
                "member": member["id"],
                "account": account,
                "payload": payload,
            }
        raise ConfigError(
            "ASSIGN_ADAPTER_REQUIRED",
            f"外部载体 {platform} 需平台 adapter 执行 assign；已生成载荷: {json.dumps(payload, ensure_ascii=False)}",
        )
    from ticket_ai import local_ticket_dir, parse_ticket_file

    match_path = None
    for ticket_path in sorted(local_ticket_dir(info).glob("T-*.md")):
        if parse_ticket_file(ticket_path)["key"] == ticket_key:
            match_path = ticket_path
            break
    if match_path is None:
        raise ConfigError("TICKET_NOT_FOUND", f"ticket 不存在: {ticket_key}")
    before = parse_ticket_file(match_path)
    preview = {
        "ok": True,
        "mode": "assign_preview",
        "requires_confirmation": not args.confirm,
        "ticket_key": ticket_key,
        "from": before.get("assignee_id") or before.get("assignee", ""),
        "to": member["id"],
        "to_name": member["name"],
        "account": account,
    }
    if not args.confirm:
        return preview
    lines = match_path.read_text(encoding="utf-8").splitlines()
    replaced_name = replaced_id = False
    for idx, line in enumerate(lines):
        if re.match(r"^- 负责人[：:]\s*", line):
            lines[idx] = f"- 负责人：{member['name']}"
            replaced_name = True
        elif re.match(r"^- 负责人ID[：:]\s*", line):
            lines[idx] = f"- 负责人ID：{member['id']}"
            replaced_id = True
    if not replaced_name:
        lines.append(f"- 负责人：{member['name']}")
    if not replaced_id:
        lines.append(f"- 负责人ID：{member['id']}")
    match_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    after = parse_ticket_file(match_path)
    if after.get("assignee_id") != member["id"]:
        raise ConfigError("READBACK_MISMATCH", f"负责人回读不一致: {ticket_key}")
    return {**preview, "mode": "assigned", "requires_confirmation": False}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    prop = sub.add_parser("propose")
    prop.add_argument("--repo", default=".")
    prop.add_argument("--business", required=True)
    prop.add_argument("--slug")
    prop.add_argument("--module")
    prop.add_argument("--role", choices=list(ROLE_KEYS))
    prop.add_argument("--ticket-key")
    assign_p = sub.add_parser("assign")
    assign_p.add_argument("--repo", default=".")
    assign_p.add_argument("--business", required=True)
    assign_p.add_argument("--member", required=True)
    assign_p.add_argument("--ticket-key", required=True)
    assign_p.add_argument("--confirm", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        info = resolve_business(Path(args.repo), business=args.business)
        result = propose(info, args) if args.action == "propose" else assign(info, args)
    except ConfigError as exc:
        print(json.dumps(fail(exc.code, exc.message), ensure_ascii=False, indent=2))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
