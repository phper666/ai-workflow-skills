#!/usr/bin/env python3
"""AI 工单拆解自动化（std-lib only）。

按 ticket-ai-sop.md：
  解析 business -> 校验团队配置 target -> 生成产品 ticket + BE/FE/QA 子任务草稿
  -> 预览（默认）-> 确认/策略校验 -> 创建 -> 回读校验 -> 防重复。
status：仅 local-file 载体，--confirm 后原子更新 T-*.md 状态、追加状态变更行并回读校验；同状态 noop。

载体支持：
- local-file：直接读写 <docs_root>/<team ticket 载体 id>/T-*.md（内置实现）；
- 其他载体（Jira/TAPD/飞书任务/GitHub/Linear/OpenProject）：plan 输出标准 operations；
  apply 需通过 --adapter-command "<cmd>" 把每个 operation JSON 从 stdin 传给外部 adapter，
  adapter stdout 返回 JSON：
    listItems: {"ok":true,"items":[{"key":"CXG-1","kind":"product_ticket","module":"...","slug":"...","role":"PM","parent":null}]}
    createItem: {"ok":true,"key":"...","url":"..."}
    readItem: {"ok":true,"item":{"key":"...","parent":"...","title":"..."}}
  带 --adapter-command 时先 listItems 按 module/slug 复用已有产品 ticket/子任务（重复执行不重复建单），
  创建后逐项 readItem 回读校验 key/parent；没有 --adapter-command 时 apply 明确拒绝。

示例：
  python3 scripts/ticket_ai.py plan --repo docs-repo --business cxg \
    --module coupon --slug m1 --title "优惠券自动选券" --parent CXG-100 --design <path>
  python3 scripts/ticket_ai.py apply --repo docs-repo --business cxg ... --confirm
  python3 scripts/ticket_ai.py status --repo docs-repo --business cxg \
    --ticket-key T-cxg-002 --status Done --confirm --note "上线验收通过"
退出码：0 成功/预览/状态更新；1 业务/校验/执行失败；2 用法/配置错误。
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
import sys
from datetime import date
from pathlib import Path

from workflow_config import ConfigError, resolve_business

TICKET_ID_RE = re.compile(r"^T(?:-[A-Za-z0-9]+)*-\d{3}$")
TICKET_STATUSES = ("Backlog", "Todo", "In Progress", "Verify", "Done", "Blocked")
ROLES = ("BE", "FE", "QA")
ROLE_CONFIG_KEY = {"BE": "be", "FE": "fe", "QA": "qa", "PM": "pm"}


def fail(code: str, message: str) -> dict:
    return {"ok": False, "error": code, "message": message}


def local_ticket_dir(info: dict) -> Path:
    team = info["team_config"]
    docs_root = Path(info["docs_root"])
    carrier = team["ticket"]
    raw = Path(carrier["id"])
    if raw.is_absolute():
        raise ConfigError(
            "INVALID_LOCAL_TICKET_DIR", "local-file ticket 载体 id 不能是绝对路径"
        )
    target = (docs_root / raw).resolve()
    if not target.is_relative_to(docs_root):
        raise ConfigError(
            "INVALID_LOCAL_TICKET_DIR", f"ticket 目录逃逸业务 docs 根: {raw}"
        )
    return target


def parse_ticket_file(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    title_line = next((line[2:].strip() for line in lines if line.startswith("# ")), "")
    header = re.match(
        r"^\[(T(?:-[A-Za-z0-9]+)*-\d{3})\]\[([^\]]+)\]\[([^\]]+)\]\s*(.*)$", title_line
    )
    fields: dict[str, str] = {}
    for line in lines:
        match = re.match(r"^- ([^：:]+)[：:]\s*(.*)$", line)
        if match and match.group(1) not in fields:
            fields[match.group(1).strip()] = match.group(2).strip()
    return {
        "path": str(path),
        "key": fields.get("编号") or (header.group(1) if header else path.stem),
        "module": fields.get("模块") or (header.group(2) if header else ""),
        "slug": fields.get("需求标识") or (header.group(3) if header else ""),
        "title": fields.get("标题") or (header.group(4) if header else title_line),
        "kind": fields.get("类型", ""),
        "role": fields.get("角色", ""),
        "parent": ""
        if fields.get("父 ticket", "") in ("—", "-")
        else fields.get("父 ticket", ""),
        "status": fields.get("状态", ""),
        "assignee": fields.get("负责人", ""),
        "text": text,
    }


def scan_tickets(ticket_dir: Path) -> list[dict]:
    if not ticket_dir.is_dir():
        return []
    return [parse_ticket_file(path) for path in sorted(ticket_dir.glob("T-*.md"))]


def next_local_key(ticket_dir: Path, business_id: str) -> str:
    prefix = f"T-{re.sub(r'[^A-Za-z0-9]+', '-', business_id).strip('-')}-"
    max_num = 0
    if ticket_dir.is_dir():
        for path in ticket_dir.glob("T-*.md"):
            if not path.name.startswith(prefix):
                continue
            match = re.match(rf"^{re.escape(prefix)}(\d{{3}})\.md$", path.name)
            if match:
                max_num = max(max_num, int(match.group(1)))
    return f"{prefix}{max_num + 1:03d}"


def link_lines(args: argparse.Namespace) -> list[str]:
    links = []
    for label, value in (
        ("PRD", args.prd),
        ("共识", args.consensus),
        ("Design Review", args.design),
        ("契约/OpenAPI", args.contract),
        ("QA 验收用例", args.qa),
    ):
        if value:
            links.append(f"  - {label}：{value}")
    return links or ["  - 待补充（创建时未提供文档链接）"]


def assignee_for(team: dict, role: str) -> str:
    record = team.get("roles", {}).get(ROLE_CONFIG_KEY[role], {})
    return record.get("name", "") if isinstance(record, dict) else ""


def product_description(args: argparse.Namespace) -> str:
    links = "\n".join(link_lines(args))
    return (
        f"## 1. 背景目标\n\n{args.title}\n\n"
        f"## 2. 范围\n\n- 模块：{args.module}\n- 需求标识：{args.slug}\n\n"
        "## 3. 验收\n\n- 按共识/验收标准（AC）与 QA 验收用例验证（待补充具体 AC）\n\n"
        "## 4. 依赖与待确认项\n\n- 无（如有 P0 必须先关闭）\n\n"
        f"## 5. 产物与导航\n\n{links}\n\n"
        "## 6. DoD\n\n- 设计/契约/QA 四件套齐全\n- BE/FE/QA 子任务完成并验收通过\n"
    )


def subtask_description(role: str, args: argparse.Namespace) -> str:
    links = "\n".join(link_lines(args))
    if role == "BE":
        scope = (
            "- 后端实现：接口/数据/逻辑/错误码/鉴权/幂等/测试，按 Design/契约/共识执行"
        )
        dod = "- 后端单元/接口测试通过；实现记录留痕；代码/PR CI 通过"
    elif role == "FE":
        scope = (
            "- 前端实现与联调：页面/状态/接口对接/错误与空态，按 Design/契约/UI规范执行"
        )
        dod = "- 前端测试/构建/PR CI 通过；联调通过；UI 规范检查通过"
    else:
        scope = "- QA 测试与验收：按 QA 验收用例矩阵执行场景/边界/异常测试"
        dod = "- 用例 PASS/FAIL/BLOCKED + 证据；缺陷跟踪闭环；QA 准出"
    return (
        f"## 1. 背景目标\n\n{args.title}（{args.module}/{args.slug}）\n\n"
        f"## 2. 范围\n\n{scope}\n\n"
        "## 3. 验收\n\n- 绑定父产品 ticket 的 AC/共识规则/QA 用例\n\n"
        "## 4. 依赖与待确认项\n\n- 开发前 Design Review 文档 + 契约均须 frozen；P0 待确认项 = 0\n\n"
        f"## 5. 产物与导航\n\n{links}\n\n"
        f"## 6. DoD\n\n{dod}\n"
    )


def ticket_markdown(
    *,
    key: str,
    module: str,
    slug: str,
    title: str,
    kind: str,
    role: str,
    parent: str,
    assignee: str,
    priority: str,
    description: str,
    business_id: str,
) -> str:
    return (
        f"# [{key}][{module}][{slug}] {title}\n\n"
        f"- 编号：{key}\n"
        f"- 标题：{title}\n"
        f"- 类型：{kind}\n"
        f"- 角色：{role}\n"
        f"- 父 ticket：{parent}\n"
        f"- 模块：{module}\n"
        f"- 需求标识：{slug}\n"
        f"- 状态：Todo\n"
        f"- 优先级：{priority}\n"
        f"- 负责人：{assignee}\n"
        f"- 业务：{business_id}\n\n"
        f"{description}"
    )


def plan_local(info: dict, args: argparse.Namespace) -> dict:
    ticket_dir = local_ticket_dir(info)
    team = info["team_config"]
    tickets = scan_tickets(ticket_dir)
    business_id = info["business_id"]
    policy = team["ticket_automation"]

    parent_ticket: dict | None = None
    if args.parent:
        if not TICKET_ID_RE.fullmatch(args.parent):
            raise ConfigError(
                "INVALID_PARENT", f"local-file parent 编号不合法: {args.parent}"
            )
        matches = [t for t in tickets if t["key"] == args.parent]
        if not matches:
            raise ConfigError("PARENT_NOT_FOUND", f"父 ticket 不存在: {args.parent}")
        parent_ticket = matches[0]
        if parent_ticket.get("parent"):
            raise ConfigError(
                "INVALID_PARENT",
                f"父 ticket {args.parent} 本身是子任务，必须传产品 ticket",
            )

    product_key = parent_ticket["key"] if parent_ticket else None
    product_action = "reuse"
    product_needs_create = False
    operations: list[dict] = []

    if parent_ticket is None:
        existing_product = [
            t
            for t in tickets
            if t.get("role") == "PM"
            and t.get("kind") == "Story"
            and t.get("module") == args.module
            and t.get("slug") == args.slug
        ]
        if existing_product:
            parent_ticket = existing_product[0]
            product_key = parent_ticket["key"]
        else:
            product_key = next_local_key(ticket_dir, business_id)
            product_action = "create"
            product_needs_create = True
            operations.append(
                {
                    "action": "createItem",
                    "kind": "product_ticket",
                    "role": "PM",
                    "target": {
                        "platform": team["platform"],
                        "idType": team["ticket"]["idType"],
                        "id": team["ticket"]["id"],
                    },
                    "key": product_key,
                    "fields": {
                        "title": args.title,
                        "type": "Story",
                        "module": args.module,
                        "slug": args.slug,
                        "description": product_description(args),
                    },
                }
            )

    role_items: list[dict] = []
    for role in ROLES:
        existing = [
            t
            for t in tickets
            if t.get("kind") == "Subtask"
            and t.get("role") == role
            and t.get("parent") == product_key
            and t.get("module") == args.module
            and t.get("slug") == args.slug
        ]
        if existing:
            role_items.append(
                {
                    "kind": "subtask",
                    "role": role,
                    "action": "reuse",
                    "key": existing[0]["key"],
                    "parent": product_key,
                }
            )
            continue
        key = next_local_key(ticket_dir, business_id)
        used = {op["key"] for op in operations} | {
            r.get("key") for r in role_items if r.get("key")
        }
        while key in used:
            numeric = int(key.rsplit("-", 1)[1]) + 1
            key = key.rsplit("-", 1)[0] + f"-{numeric:03d}"
        role_items.append(
            {
                "kind": "subtask",
                "role": role,
                "action": "create",
                "key": key,
                "parent": product_key,
            }
        )
        operations.append(
            {
                "action": "createItem",
                "kind": "subtask",
                "role": role,
                "target": {
                    "platform": team["platform"],
                    "idType": team["ticket"]["idType"],
                    "id": team["ticket"]["id"],
                },
                "key": key,
                "parent": product_key,
                "fields": {
                    "title": f"[{role}] {args.module}-{args.slug}：{args.title}",
                    "type": "Subtask",
                    "module": args.module,
                    "slug": args.slug,
                    "description": subtask_description(role, args),
                },
            }
        )
    return {
        "ok": True,
        "mode": "preview",
        "business": {
            "id": info["business_id"],
            "display_name": info["display_name"],
            "docs_root": info["docs_root_rel"],
        },
        "target": target_summary(info),
        "carrier": {
            "platform": team["platform"],
            "ticket": team["ticket"],
            "q_item": team["q_item"],
        },
        "policy": policy,
        "parent_ticket": product_key,
        "product_action": product_action,
        "product_needs_create": product_needs_create,
        "subtrees": role_items,
        "operations": operations,
        "requires_confirmation": product_needs_create
        or any(o["action"] == "createItem" for o in operations),
        "ticket_dir": str(ticket_dir),
    }


def apply_local(info: dict, args: argparse.Namespace, plan: dict) -> dict:
    policy = info["team_config"]["ticket_automation"]
    ticket_dir = Path(plan["ticket_dir"])
    team = info["team_config"]
    business_id = info["business_id"]
    created: list[dict] = []
    reused: list[dict] = []

    def check_policy(kind: str) -> bool:
        return not (policy.get(kind) == "confirm" and not args.confirm)

    # policy + confirm gate
    if plan["product_needs_create"] and not check_policy("product_ticket"):
        raise ConfigError(
            "CONFIRM_REQUIRED",
            "ticket_automation.product_ticket=confirm，创建产品 ticket 需 --confirm",
        )
    if any(s["action"] == "create" for s in plan["subtrees"]) and not check_policy(
        "subtasks"
    ):
        raise ConfigError(
            "CONFIRM_REQUIRED",
            "ticket_automation.subtasks=confirm，创建子任务需 --confirm",
        )
    ticket_dir.mkdir(parents=True, exist_ok=True)

    # create product first
    for op in plan["operations"]:
        key = op["key"]
        path = ticket_dir / f"{key}.md"
        if path.exists():
            if op["kind"] == "product_ticket":
                reused.append(
                    {
                        "kind": "product_ticket",
                        "key": key,
                        "data": parse_ticket_file(path),
                    }
                )
                continue
            raise ConfigError(
                "KEY_COLLISION", f"目标 ticket 文件已存在但非预期复用: {path}"
            )
        if op["kind"] == "product_ticket":
            assignee = assignee_for(team, "PM")
            priority = args.priority or "待确认"
            text = ticket_markdown(
                key=key,
                module=args.module,
                slug=args.slug,
                title=args.title,
                kind="Story",
                role="PM",
                parent="—",
                assignee=assignee,
                priority=priority,
                description=op["fields"]["description"],
                business_id=business_id,
            )
        else:
            role = op["role"]
            assignee = assignee_for(team, role)
            priority = args.priority or "待确认"
            text = ticket_markdown(
                key=key,
                module=args.module,
                slug=args.slug,
                title=op["fields"]["title"],
                kind="Subtask",
                role=role,
                parent=op["parent"],
                assignee=assignee,
                priority=priority,
                description=op["fields"]["description"],
                business_id=business_id,
            )
        path.write_text(text, encoding="utf-8")
        created.append(
            {"kind": op["kind"], "role": op["role"], "key": key, "path": str(path)}
        )

    for sub in plan["subtrees"]:
        if sub["action"] == "reuse":
            reused.append(
                {
                    "kind": "subtask",
                    "role": sub["role"],
                    "key": sub["key"],
                    "parent": sub["parent"],
                }
            )

    # readback verification
    readback: list[dict] = []
    for item in created:
        parsed = parse_ticket_file(Path(item["path"]))
        is_product = item["kind"] == "product_ticket"
        expected_parent = "—" if is_product else (plan["parent_ticket"] or "")
        if is_product:
            ok = (
                parsed["key"] == item["key"]
                and parsed["kind"] == "Story"
                and parsed["role"] == "PM"
                and parsed["module"] == args.module
                and parsed["slug"] == args.slug
                and "## 5. 产物与导航" in parsed["text"]
            )
        else:
            ok = (
                parsed["key"] == item["key"]
                and parsed["kind"] == "Subtask"
                and parsed["role"] == item["role"]
                and parsed["parent"] == plan["parent_ticket"]
                and parsed["module"] == args.module
                and parsed["slug"] == args.slug
                and "## 6. DoD" in parsed["text"]
            )
        readback.append({"key": item["key"], "ok": ok, "parent": parsed["parent"]})
        if not ok:
            raise ConfigError(
                "READBACK_MISMATCH",
                f"回读校验失败: {item['key']} expected_parent={expected_parent}",
            )
    return {
        **plan,
        "mode": "applied",
        "created": created,
        "reused": reused,
        "readback": readback,
        "requires_confirmation": False,
    }


PROJECT_KEY_TYPES = {"project_key", "projectkey", "project"}


def target_summary(info: dict) -> dict:
    team = info["team_config"]
    ticket = team["ticket"]
    q_item = team["q_item"]
    is_project = ticket.get("idType", "").lower() in PROJECT_KEY_TYPES
    return {
        "business": info["business_id"],
        "display_name": info.get("display_name", info["business_id"]),
        "docs_root": info.get("docs_root_rel", "."),
        "platform": team["platform"],
        "site": ticket.get("site") or q_item.get("site") or "",
        "project_key": ticket.get("id") if is_project else None,
        "ticket": ticket,
        "q_item": q_item,
    }


def _remote_item_matches(item: dict, args: argparse.Namespace) -> bool:
    labels = item.get("labels")
    labels = [str(x) for x in labels] if isinstance(labels, list) else []
    module = str(item.get("module") or (args.module if args.module in labels else ""))
    slug = str(item.get("slug") or (args.slug if args.slug in labels else ""))
    return module == args.module and slug == args.slug


def _remote_role(item: dict) -> str:
    role = str(item.get("role", "")).upper()
    if role in ROLES:
        return role
    labels = item.get("labels")
    if isinstance(labels, list):
        for label in labels:
            if str(label).upper() in ROLES:
                return str(label).upper()
    return ""


def _remote_is_product(item: dict) -> bool:
    kind = str(item.get("kind", "")).lower()
    typ = str(item.get("type", "")).lower()
    if kind in {"product_ticket", "product", "story"}:
        return True
    return not item.get("parent") and typ == "story"


def list_existing_remote(
    info: dict, args: argparse.Namespace, target: dict
) -> list[dict]:
    listing = adapter_exec(
        args.adapter_command,
        {
            "action": "listItems",
            "target": target,
            "filters": {
                "business": info["business_id"],
                "module": args.module,
                "slug": args.slug,
            },
        },
    )
    items = listing.get("items")
    if not isinstance(items, list):
        raise ConfigError("ADAPTER_BAD_RESPONSE", "listItems 返回需包含 items 数组")
    project_id = target["id"] if target["idType"].lower() in PROJECT_KEY_TYPES else ""
    result = []
    for item in items:
        if not isinstance(item, dict):
            raise ConfigError("ADAPTER_BAD_RESPONSE", "listItems items 必须是对象")
        key = str(item.get("key", "")).strip()
        if not key:
            raise ConfigError("ADAPTER_BAD_RESPONSE", "listItems item 缺少 key")
        if project_id and not key.upper().startswith(project_id.upper() + "-"):
            raise ConfigError(
                "TARGET_PROJECT_MISMATCH",
                f"listItems 返回非目标项目 ticket: {key}（期望 {project_id}）",
            )
        if _remote_item_matches(item, args):
            result.append(item)
    return result


def plan_remote(info: dict, args: argparse.Namespace) -> dict:
    team = info["team_config"]
    target = {
        "platform": team["platform"],
        "idType": team["ticket"]["idType"],
        "id": team["ticket"]["id"],
    }
    policy = team["ticket_automation"]
    project_target = target["idType"].lower() in PROJECT_KEY_TYPES
    existing = list_existing_remote(info, args, target) if args.adapter_command else []

    parent = args.parent
    if parent:
        match = re.match(r"^([A-Za-z][A-Za-z0-9_]*)-(\d+)$", parent)
        if not match:
            raise ConfigError("INVALID_PARENT", f"ticket key 格式不合法: {parent}")
        prefix = match.group(1)
        if project_target and prefix.casefold() != target["id"].casefold():
            raise ConfigError(
                "TARGET_PROJECT_MISMATCH",
                f"父 ticket {parent} 项目前缀 {prefix} 不属于业务 {info['business_id']} 的允许目标 {target['id']}",
            )

    operations: list[dict] = []
    reused: list[dict] = []
    product_key = parent
    product_needs_create = False
    if parent:
        product_action = "reuse"
    else:
        existing_product = next(
            (item for item in existing if _remote_is_product(item)), None
        )
        if existing_product:
            product_key = str(existing_product["key"])
            product_action = "reuse"
            reused.append(
                {
                    "kind": "product_ticket",
                    "role": "PM",
                    "key": product_key,
                    "parent": None,
                }
            )
        else:
            product_action = "create"
            product_needs_create = True
            operations.append(
                {
                    "action": "createItem",
                    "kind": "product_ticket",
                    "role": "PM",
                    "index": 0,
                    "target": target,
                    "fields": {
                        "title": args.title,
                        "type": "Story",
                        "projectKey": target["id"] if project_target else None,
                        "description": product_description(args),
                        "labels": [info["business_id"], args.module, args.slug],
                        "assignee": assignee_for(team, "PM") or None,
                    },
                }
            )

    existing_subtasks: dict[str, str] = {}
    if product_key:
        for item in existing:
            if _remote_is_product(item):
                continue
            returned_parent = item.get("parent")
            if returned_parent and str(returned_parent) != product_key:
                continue
            role = _remote_role(item)
            if role and role not in existing_subtasks:
                existing_subtasks[role] = str(item["key"])

    role_items = []
    for role in ROLES:
        if role in existing_subtasks:
            key = existing_subtasks[role]
            reused.append(
                {
                    "kind": "subtask",
                    "role": role,
                    "key": key,
                    "parent": product_key,
                }
            )
            role_items.append(
                {
                    "kind": "subtask",
                    "role": role,
                    "action": "reuse",
                    "key": key,
                    "parent": product_key,
                }
            )
            continue
        op = {
            "action": "createItem",
            "kind": "subtask",
            "role": role,
            "target": target,
            "parent": product_key,
            "parent_from_operation": 0 if product_needs_create else None,
            "fields": {
                "title": f"[{role}] {args.module}-{args.slug}：{args.title}",
                "type": "Sub-task",
                "projectKey": target["id"] if project_target else None,
                "parent": product_key,
                "description": subtask_description(role, args),
                "labels": [info["business_id"], args.module, args.slug, role],
                "assignee": assignee_for(team, role) or None,
            },
        }
        operations.append(op)
        role_items.append({"kind": "subtask", "role": role, "action": "create"})
    return {
        "ok": True,
        "mode": "preview",
        "business": {
            "id": info["business_id"],
            "display_name": info["display_name"],
            "docs_root": info["docs_root_rel"],
        },
        "target": target_summary(info),
        "carrier": {
            "platform": team["platform"],
            "ticket": team["ticket"],
            "q_item": team["q_item"],
        },
        "policy": policy,
        "parent_ticket": product_key,
        "product_action": product_action,
        "product_needs_create": product_needs_create,
        "subtrees": role_items,
        "reused": reused,
        "operations": operations,
        "requires_confirmation": product_needs_create
        or any(item["action"] == "create" for item in role_items),
        "readback_required": True,
    }


def adapter_exec(adapter_cmd: str, operation: dict) -> dict:
    proc = subprocess.run(
        shlex.split(adapter_cmd),
        input=json.dumps(operation, ensure_ascii=False),
        capture_output=True,
        text=True,
        timeout=60,
    )
    if proc.returncode != 0:
        raise ConfigError(
            "ADAPTER_FAILED",
            f"adapter 命令失败 ({proc.returncode}): {proc.stderr.strip() or proc.stdout.strip()}",
        )
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise ConfigError(
            "ADAPTER_BAD_RESPONSE", f"adapter 输出非 JSON: {proc.stdout[:200]}"
        ) from exc
    if not isinstance(data, dict) or not data.get("ok"):
        raise ConfigError("ADAPTER_ERROR", f"adapter 返回失败: {data}")
    return data


def apply_remote(info: dict, args: argparse.Namespace, plan: dict) -> dict:
    policy = plan["policy"]
    needs_create = bool(plan["operations"])
    if needs_create and (
        (
            plan["product_needs_create"]
            and policy["product_ticket"] == "confirm"
            and not args.confirm
        )
        or (
            any(o["role"] != "PM" for o in plan["operations"])
            and policy["subtasks"] == "confirm"
            and not args.confirm
        )
    ):
        raise ConfigError(
            "CONFIRM_REQUIRED", "ticket_automation 策略为 confirm，创建工单需 --confirm"
        )
    if not args.adapter_command:
        return {
            **plan,
            "ok": False,
            "error": "ADAPTER_COMMAND_REQUIRED",
            "message": "非 local-file 载体 apply 需 --adapter-command（由平台 adapter/MCP 执行 operations 并回读）；已返回预览与待执行 operations。",
            "operations": plan["operations"],
        }

    created: list[dict] = []
    readback: list[dict] = []
    created_product_key = plan["parent_ticket"]
    for op in plan["operations"]:
        op_payload = json.loads(json.dumps(op))
        if op.get("parent_from_operation") is not None:
            op_payload["fields"]["parent"] = created_product_key
            op_payload["parent"] = created_product_key
        result = adapter_exec(args.adapter_command, op_payload)
        key = result.get("key")
        if not key:
            raise ConfigError(
                "ADAPTER_BAD_RESPONSE", f"createItem 未返回 key: {result}"
            )
        if op.get("kind") == "product_ticket" and plan["product_needs_create"]:
            created_product_key = key
        # target project allowlist check on returned key where applicable
        if plan["carrier"]["ticket"]["idType"].lower() in {
            "project_key",
            "projectkey",
            "project",
        }:
            expected_prefix = plan["carrier"]["ticket"]["id"]
            if not str(key).upper().startswith(expected_prefix.upper() + "-"):
                raise ConfigError(
                    "CREATED_TARGET_MISMATCH",
                    f"adapter 创建的 key {key} 不属于允许项目 {expected_prefix}",
                )
        created.append(
            {
                "kind": op["kind"],
                "role": op["role"],
                "key": key,
                "url": result.get("url", ""),
            }
        )
        # readback
        read = adapter_exec(
            args.adapter_command,
            {
                "action": "readItem",
                "key": key,
                "target": plan["carrier"]["ticket"],
            },
        )
        item = read.get("item") if isinstance(read.get("item"), dict) else read
        if item.get("key") is None or str(item.get("key")) != str(key):
            raise ConfigError(
                "READBACK_MISMATCH",
                f"回读 key 不一致: {key} vs {item.get('key')}",
            )
        if op.get("kind") == "subtask":
            expected_parent = (
                created_product_key
                if plan["product_needs_create"]
                else plan["parent_ticket"]
            )
            returned_parent = item.get("parent")
            if returned_parent and str(returned_parent) != str(expected_parent):
                raise ConfigError(
                    "READBACK_MISMATCH",
                    f"子任务 {key} 的 parent={returned_parent} 不等于 {expected_parent}",
                )
        readback.append({"key": key, "ok": True, "parent": item.get("parent")})
    return {
        **plan,
        "mode": "applied",
        "created": created,
        "reused": plan.get("reused", []),
        "readback": readback,
        "parent_ticket": created_product_key,
        "requires_confirmation": False,
    }


def status_local(info: dict, args: argparse.Namespace) -> dict:
    if not args.confirm:
        raise ConfigError("CONFIRM_REQUIRED", "更新 ticket 状态需 --confirm")
    ticket_dir = local_ticket_dir(info)
    matches = [t for t in scan_tickets(ticket_dir) if t["key"] == args.ticket_key]
    if not matches:
        raise ConfigError("TICKET_NOT_FOUND", f"ticket 不存在: {args.ticket_key}")
    item = matches[0]
    path = Path(item["path"])
    old_status = item.get("status", "")
    if old_status == args.status:
        return {
            "ok": True,
            "mode": "noop",
            "ticket_key": args.ticket_key,
            "status": args.status,
            "path": item["path"],
        }
    if args.status == "Done":
        if old_status != "Verify":
            raise ConfigError(
                "INVALID_STATUS_TRANSITION",
                f"Done 仅允许从 Verify 流转（当前 {old_status or '未知'}）；先完成交付就绪核验/上线验收",
            )
        if not args.note.strip():
            raise ConfigError(
                "NOTE_REQUIRED",
                "改为 Done 必须提供 --note（上线验收通过/确认依据）；--confirm 不替代人工确认",
            )
    lines = path.read_text(encoding="utf-8").splitlines()
    replaced = False
    for idx, line in enumerate(lines):
        if re.match(r"^- 状态[：:]\s*", line):
            lines[idx] = f"- 状态：{args.status}"
            replaced = True
            break
    if not replaced:
        raise ConfigError("STATUS_FIELD_MISSING", f"ticket 缺少状态字段: {path}")
    note = args.note.strip() or "状态更新"
    lines.append(
        f"- 状态变更：{old_status or '未知'} → {args.status}（{date.today().isoformat()}；{note}）"
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    readback = parse_ticket_file(path)
    if readback["status"] != args.status:
        raise ConfigError("READBACK_MISMATCH", "状态回读不一致")
    return {
        "ok": True,
        "mode": "updated",
        "ticket_key": args.ticket_key,
        "from": old_status,
        "to": args.status,
        "path": item["path"],
        "readback": {"status": readback["status"]},
    }


def build_args() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("plan", "apply"):
        p = sub.add_parser(action)
        p.add_argument("--repo", default=".")
        p.add_argument("--business")
        p.add_argument(
            "--parent", help="已有产品 ticket key（父 ticket）；省略则创建产品 ticket"
        )
        p.add_argument("--ticket-key", help="用于从 URL/key 反查 business")
        p.add_argument("--module", required=True)
        p.add_argument("--slug", required=True)
        p.add_argument("--title", required=True)
        p.add_argument("--prd")
        p.add_argument("--consensus")
        p.add_argument("--design")
        p.add_argument("--contract")
        p.add_argument("--qa")
        p.add_argument("--priority", help="优先级（省略写待确认，不猜测）")
        p.add_argument(
            "--confirm", action="store_true", help="确认创建（policy=confirm 时必须）"
        )
        p.add_argument(
            "--adapter-command",
            help="外部工单平台 adapter 命令（stdin JSON operation，stdout JSON）",
        )
    status = sub.add_parser("status")
    status.add_argument("--repo", default=".")
    status.add_argument("--business")
    status.add_argument("--ticket-key", required=True)
    status.add_argument("--status", required=True, choices=TICKET_STATUSES)
    status.add_argument("--note", default="")
    status.add_argument(
        "--confirm", action="store_true", help="确认更新 local-file ticket 状态"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_args()
    args = parser.parse_args(argv)
    try:
        resolved_ticket_key = None if args.action == "status" else args.ticket_key
        info = resolve_business(
            Path(args.repo), business=args.business, ticket_key=resolved_ticket_key
        )
        platform = info["team_config"]["platform"]
        is_local = (
            platform == "local-file"
            or info["team_config"]["ticket"]["idType"] == "local-file"
        )
        if args.action == "status":
            if not is_local:
                raise ConfigError(
                    "STATUS_LOCAL_ONLY",
                    "仅 local-file 支持 status；外部载体请用平台 adapter",
                )
            result = status_local(info, args)
        elif args.action == "plan":
            result = plan_local(info, args) if is_local else plan_remote(info, args)
        else:
            if is_local:
                plan = plan_local(info, args)
                result = apply_local(info, args, plan)
            else:
                plan = plan_remote(info, args)
                result = apply_remote(info, args, plan)
            if not result.get("ok", False):
                print(json.dumps(result, ensure_ascii=False, indent=2))
                return 1
            # close_ticket is always never and never performed by this tool
    except ConfigError as exc:
        result = fail(exc.code, exc.message)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
