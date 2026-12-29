#!/usr/bin/env python3
"""共享文档仓成员目录、业务解析与团队配置校验（stdlib only，schema v2，无旧格式兼容）。

结构：
- 文档仓根 `团队成员目录.json`：全局成员（id/name/team/capabilities/accounts{platform}/status）。
- 文档仓根 `workflow.config.json`：`members` 指向成员目录 + `businesses` 路由（docs_root/aliases/code_repos）。
- 每个业务 `<docs_root>/docs/spec/团队配置.md`：
  `roles: { pm: [id], be: [id...], fe: [...], qa: [...] }`（仅 id 列表，无 {} 对象兼容）；
  platform / ticket 载体 / q-item 载体 / ticket_automation / 代码仓 remote。
- `inputs/<slug>.json` schema 2：owners(id)、lead、workstreams、cross_team、parent、baseline(shared PRD sections)。

用法：
  python3 scripts/workflow_config.py resolve --repo <docs-repo> [--business <id|alias>] [--ticket-key <KEY-123>]
  python3 scripts/workflow_config.py validate --repo <docs-repo>
  python3 scripts/workflow_config.py impact --repo <docs-repo> --member <id>
退出码：0 通过；1 校验失败；2 用法/解析失败。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from ticket_identity import TicketIdentityError, normalize_platform, validate_mapping  # noqa: E402

ROLE_KEYS = ("pm", "be", "fe", "qa")
CAPABILITY_KEYS = set(ROLE_KEYS)
STATUS_VALUES = {"active", "left"}
PRD_KINDS = {"external", "internal", "shared"}

CARRIER_LINE_RE = re.compile(
    r"(?m)^\s*[-*]?\s*(ticket|q-item)\s*载体\s*[:：]\s*\{([^}]*)\}"
)
PLATFORM_RE = re.compile(r"(?m)^\s*[-*]?\s*platform\s*[:：]\s*([A-Za-z0-9_-]+)")
POLICY_RE = re.compile(
    r"(?m)^\s*[-*]?\s*(product_ticket|subtasks|close_ticket)\s*[:：]\s*([A-Za-z0-9_-]+)"
)
KV_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\s*[:：]\s*(\"[^\"]*\"|'[^']*'|[^,}]+)")
TICKET_KEY_RE = re.compile(r"^([A-Za-z][A-Za-z0-9_]*)-(\d+)$")
URL_KEY_RE = re.compile(r"/(?:browse|issues?)/([A-Za-z][A-Za-z0-9_]*)-(\d+)")
CODE_REPO_SECTION_RE = re.compile(
    r"(?ms)^##\s*代码仓(?:本地路径)?[ \t]*\r?$\n?(.*?)(?=^##\s|\Z)"
)
CODE_REPO_LINE_RE = re.compile(
    r"(?m)^\s*[-*]?\s*(be|fe)\s*[:：]\s*\{(.+?)\}\s*(?:#.*)?$", re.IGNORECASE
)
CODE_REPO_NA_RE = re.compile(
    r"(?m)^\s*[-*]?\s*(be|fe)\s*[:：]\s*(N/?A.*)$", re.IGNORECASE
)
MEMBER_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


class ConfigError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def clean(value: str) -> str:
    return value.strip().strip('"').strip("'").strip()


def parse_kv_body(body: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for key, raw in KV_RE.findall(body):
        result[key.strip()] = clean(raw)
    return result


def load_registry(root: Path) -> dict | None:
    path = root / "workflow.config.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError("INVALID_WORKFLOW_CONFIG", f"{path}: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("businesses"), dict):
        raise ConfigError(
            "INVALID_WORKFLOW_CONFIG", "需要 businesses 对象: workflow.config.json"
        )
    if not data["businesses"]:
        raise ConfigError("INVALID_WORKFLOW_CONFIG", "businesses 不能为空")
    return data


def members_file_path(root: Path, registry: dict | None = None) -> Path:
    raw = "团队成员目录.json"
    if isinstance(registry, dict) and registry.get("members"):
        raw = str(registry["members"])
    path = (root / raw).resolve()
    if not path.is_relative_to(root):
        raise ConfigError("INVALID_MEMBERS_PATH", f"成员目录逃逸文档仓: {raw}")
    return path


def load_members(
    root: Path, registry: dict | None = None
) -> tuple[dict[str, dict], Path]:
    """加载顶层团队成员目录.json，返回 (id->member, path)。"""
    path = members_file_path(root, registry)
    if not path.is_file():
        raise ConfigError("MEMBERS_NOT_FOUND", f"缺少顶层成员目录: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError("INVALID_MEMBERS", f"{path}: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema") != 1:
        raise ConfigError("INVALID_MEMBERS", f"{path}: schema 必须为 1")
    rows = data.get("members")
    if not isinstance(rows, list):
        raise ConfigError("INVALID_MEMBERS", f"{path}: members 必须是数组")
    members: dict[str, dict] = {}
    for idx, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ConfigError("INVALID_MEMBERS", f"{path}: members[{idx}] 必须是对象")
        mid = row.get("id")
        if not isinstance(mid, str) or not MEMBER_ID_RE.fullmatch(mid):
            raise ConfigError(
                "INVALID_MEMBERS",
                f"{path}: members[{idx}].id 必须为小写字母/数字/连字符且以字母或数字开头",
            )
        if mid in members:
            raise ConfigError("INVALID_MEMBERS", f"{path}: 成员 id 重复: {mid}")
        name = row.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ConfigError("INVALID_MEMBERS", f"{path}: {mid}.name 必须为非空字符串")
        team = row.get("team")
        if not isinstance(team, str) or not team.strip():
            raise ConfigError("INVALID_MEMBERS", f"{path}: {mid}.team 必须为非空字符串")
        caps = row.get("capabilities")
        if (
            not isinstance(caps, list)
            or not caps
            or any(
                not isinstance(c, str) or c.lower() not in CAPABILITY_KEYS for c in caps
            )
        ):
            raise ConfigError(
                "INVALID_MEMBERS",
                f"{path}: {mid}.capabilities 必须为非空数组且元素属于 {sorted(CAPABILITY_KEYS)}",
            )
        accounts = row.get("accounts")
        if not isinstance(accounts, dict) or any(
            not isinstance(k, str)
            or not k.strip()
            or not isinstance(v, str)
            or not v.strip()
            for k, v in accounts.items()
        ):
            raise ConfigError(
                "INVALID_MEMBERS",
                f"{path}: {mid}.accounts 必须为 {{platform: account}} 对象（值非空字符串）",
            )
        status = row.get("status")
        if status not in STATUS_VALUES:
            raise ConfigError(
                "INVALID_MEMBERS", f"{path}: {mid}.status 必须为 active 或 left"
            )
        members[mid] = {
            "id": mid,
            "name": name.strip(),
            "team": team.strip(),
            "capabilities": [c.lower() for c in caps],
            "accounts": {k.strip(): v.strip() for k, v in accounts.items()},
            "status": status,
        }
    return members, path


def account_for_platform(member: dict, platform: str) -> str:
    """按业务载体平台取成员账号；local-file 用姓名显示。"""
    if platform == "local-file":
        return member.get("name", "")
    return str(member.get("accounts", {}).get(platform, ""))


def parse_team_roles(text: str, path: Path) -> dict[str, list[str]]:
    roles: dict[str, list[str]] = {key: [] for key in ROLE_KEYS}
    in_roles = False
    seen_roles = False
    for line in text.splitlines():
        if re.match(r"^\s*roles\s*[:：]\s*$", line):
            in_roles = True
            seen_roles = True
            continue
        if in_roles:
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            if not line[:1].isspace():
                in_roles = False
                continue
            match = re.match(
                r"^\s+(pm|be|fe|qa)\s*[:：]\s*\[(.*?)\]\s*(?:#.*)?$",
                line,
                re.IGNORECASE,
            )
            if match:
                raw = match.group(2)
                ids = [clean(item) for item in raw.split(",") if clean(item)]
                roles[match.group(1).lower()] = ids
                continue
            if re.match(r"^\s+(pm|be|fe|qa)\s*[:：]", line, re.IGNORECASE):
                raise ConfigError(
                    "LEGACY_TEAM_CONFIG",
                    f"{path}: roles 只支持 `角色: [id, ...]` 新格式（不兼容旧 {{name,account}} 对象）；"
                    "请迁移到顶层 团队成员目录.json 并删除旧写法",
                )
    if not seen_roles:
        raise ConfigError(
            "INVALID_TEAM_CONFIG",
            f"{path}: 缺少 roles 段（角色映射应为 pm/be/fe/qa 的 id 列表）",
        )
    for key, ids in roles.items():
        if len(set(ids)) != len(ids):
            raise ConfigError("INVALID_TEAM_CONFIG", f"{path}: roles.{key} 存在重复 id")
        for mid in ids:
            if not MEMBER_ID_RE.fullmatch(mid):
                raise ConfigError(
                    "INVALID_TEAM_CONFIG",
                    f"{path}: roles.{key} 含非法成员 id: {mid!r}（引用顶层成员目录 id）",
                )
    return roles


def parse_code_repos(text: str) -> dict[str, dict[str, str]]:
    match = CODE_REPO_SECTION_RE.search(text)
    if not match:
        return {}
    repos: dict[str, dict[str, str]] = {}
    for role, body in CODE_REPO_LINE_RE.findall(match.group(1)):
        kv = parse_kv_body(body)
        if kv:
            repos[role.lower()] = {key: value for key, value in kv.items() if value}
    for role, _body in CODE_REPO_NA_RE.findall(match.group(1)):
        repos.setdefault(role.lower(), {})
    return repos


def parse_team_config(path: Path) -> dict:
    text = read_text(path)
    if not text:
        raise ConfigError("TEAM_CONFIG_NOT_FOUND", f"团队配置不存在或为空: {path}")
    platform_match = PLATFORM_RE.search(text)
    platform = platform_match.group(1).strip() if platform_match else ""
    carriers: dict[str, dict[str, str]] = {}
    for kind, body in CARRIER_LINE_RE.findall(text):
        kv = parse_kv_body(body)
        if not kv.get("idType") or not kv.get("id"):
            raise ConfigError(
                "INVALID_TEAM_CONFIG",
                f"{path}: {kind} 载体需同时包含 idType 与 id",
            )
        carriers[kind] = {key: value for key, value in kv.items() if value}
    if not platform:
        raise ConfigError("INVALID_TEAM_CONFIG", f"{path}: 缺少 platform")
    if "ticket" not in carriers:
        raise ConfigError("INVALID_TEAM_CONFIG", f"{path}: 缺少 ticket 载体")
    if "q-item" not in carriers:
        raise ConfigError("INVALID_TEAM_CONFIG", f"{path}: 缺少 q-item 载体")
    roles = parse_team_roles(text, path)
    policy = {
        "product_ticket": "confirm",
        "subtasks": "confirm",
        "close_ticket": "never",
    }
    for key, value in POLICY_RE.findall(text):
        value = value.strip().lower()
        if key == "close_ticket" and value != "never":
            raise ConfigError(
                "INVALID_TICKET_POLICY",
                f"{path}: close_ticket 只能是 never，禁止自动关单",
            )
        if key in ("product_ticket", "subtasks") and value not in ("confirm", "auto"):
            raise ConfigError(
                "INVALID_TICKET_POLICY",
                f"{path}: {key} 只能是 confirm 或 auto，实际 {value}",
            )
        policy[key] = value
    return {
        "path": str(path),
        "platform": platform,
        "ticket": carriers["ticket"],
        "q_item": carriers["q-item"],
        "roles": roles,
        "ticket_automation": policy,
        "code_repos": parse_code_repos(text),
    }


def _business_entry(registry: dict, business: str) -> tuple[str, dict]:
    wanted = business.strip().casefold()
    matches = []
    for key, item in registry["businesses"].items():
        if not isinstance(item, dict):
            raise ConfigError("INVALID_WORKFLOW_CONFIG", f"business {key} 必须是对象")
        names = [key, item.get("display_name", "")]
        aliases = item.get("aliases", [])
        if isinstance(aliases, list):
            names.extend(str(a) for a in aliases)
        if wanted in {
            str(name).strip().casefold() for name in names if str(name).strip()
        }:
            matches.append((key, item))
    if not matches:
        raise ConfigError("UNKNOWN_BUSINESS", f"未知业务: {business}")
    if len(matches) > 1:
        raise ConfigError(
            "AMBIGUOUS_BUSINESS",
            f"业务标识 {business!r} 命中多个业务: {[m[0] for m in matches]}",
        )
    return matches[0]


def _key_prefix(ticket_key: str) -> str:
    raw = ticket_key.strip()
    match = TICKET_KEY_RE.match(raw)
    if match:
        return match.group(1)
    match = URL_KEY_RE.search(raw)
    if match:
        return match.group(1)
    raise ConfigError(
        "INVALID_TICKET_KEY",
        f"无法从 ticket/URL 解析项目前缀: {ticket_key!r}（示例 CXG-123 或 .../browse/CXG-123）",
    )


def _business_from_ticket_key(registry: dict, ticket_key: str) -> tuple[str, dict]:
    prefix = _key_prefix(ticket_key).casefold()
    matches = []
    for key, item in registry["businesses"].items():
        aliases = item.get("aliases", []) if isinstance(item, dict) else []
        names = {key.casefold(), str(item.get("display_name", "")).casefold()}
        if isinstance(aliases, list):
            names.update(str(a).strip().casefold() for a in aliases)
        if prefix in names:
            matches.append((key, item))
    if not matches:
        raise ConfigError(
            "UNKNOWN_BUSINESS", f"ticket 前缀 {prefix!r} 未匹配任何业务别名"
        )
    if len(matches) > 1:
        raise ConfigError(
            "AMBIGUOUS_BUSINESS",
            f"ticket 前缀 {prefix!r} 命中多个业务: {[m[0] for m in matches]}",
        )
    return matches[0]


def resolve_business(
    repo: Path,
    business: str | None = None,
    ticket_key: str | None = None,
) -> dict:
    root = Path(repo).resolve()
    if not root.is_dir():
        raise ConfigError("REPO_NOT_FOUND", f"repo not found: {root}")
    registry = load_registry(root)
    members, members_path = load_members(root, registry)

    if registry is not None:
        chosen_from_key = None
        if ticket_key:
            chosen_from_key = _business_from_ticket_key(registry, ticket_key)
        if business:
            chosen = _business_entry(registry, business)
            if chosen_from_key and chosen[0] != chosen_from_key[0]:
                raise ConfigError(
                    "BUSINESS_MISMATCH",
                    f"指定业务 {chosen[0]} 与 ticket {ticket_key} 所属业务 {chosen_from_key[0]} 不一致",
                )
            key, item = chosen
        elif chosen_from_key:
            key, item = chosen_from_key
        elif len(registry["businesses"]) == 1:
            key, item = next(iter(registry["businesses"].items()))
        else:
            raise ConfigError(
                "BUSINESS_REQUIRED",
                "多业务文档仓需要 --business 或能解析业务/项目前缀的 ticket key",
            )
        docs_root_raw = item.get("docs_root", key)
        docs_root = (root / docs_root_raw).resolve()
        if not docs_root.is_relative_to(root):
            raise ConfigError(
                "INVALID_DOCS_ROOT",
                f"business {key} 的 docs_root 逃逸文档仓: {docs_root_raw}",
            )
        if not docs_root.is_dir():
            raise ConfigError("DOCS_ROOT_NOT_FOUND", f"业务文档目录不存在: {docs_root}")
        team = parse_team_config(docs_root / "docs/spec/团队配置.md")
        return {
            "repo": str(root),
            "business_id": key,
            "display_name": item.get("display_name", key),
            "aliases": item.get("aliases", []),
            "docs_root": str(docs_root),
            "docs_root_rel": docs_root.relative_to(root).as_posix(),
            "team_config": team,
            "owners": item.get("owners", {}),
            "code_repos": item.get("code_repos", {}),
            "members": members,
            "members_file": str(members_path),
            "registry": registry,
        }

    docs_root = root
    team = parse_team_config(docs_root / "docs/spec/团队配置.md")
    if business and business.casefold() not in (
        "default",
        "current",
        root.name.casefold(),
    ):
        raise ConfigError(
            "UNKNOWN_BUSINESS",
            f"该仓库没有 workflow.config.json，无法解析业务 {business!r}（使用单项目根或补注册表）",
        )
    return {
        "repo": str(root),
        "business_id": business or "default",
        "display_name": business or root.name,
        "aliases": [],
        "docs_root": str(docs_root),
        "docs_root_rel": ".",
        "team_config": team,
        "owners": {},
        "code_repos": {},
        "members": members,
        "members_file": str(members_path),
        "registry": registry,
    }


def resolve_scope(repo: Path, scope: str | None = None) -> tuple[Path, dict]:
    root = Path(repo).resolve()
    registry = load_registry(root)
    if registry is None:
        if not scope:
            return root, {
                "business_id": "default",
                "display_name": root.name,
                "docs_root": str(root),
                "docs_root_rel": ".",
            }
        return root, resolve_business(root, business=scope)
    if scope:
        business = scope.split("/", 1)[0]
        info = resolve_business(root, business=business)
    else:
        info = resolve_business(root)
    return Path(info["docs_root"]), info


def _looks_like_local_path(value: object) -> bool:
    if not isinstance(value, str):
        return False
    v = value.strip()
    if not v:
        return False
    if "://" in v or v.startswith("git@") or re.match(r"^[\w.-]+@[\w.-]+:", v):
        return False
    return True


def _collect_path_warnings(business: str, cfg_repos: object, team: dict) -> list[dict]:
    warnings: list[dict] = []
    if isinstance(cfg_repos, dict):
        for role, value in cfg_repos.items():
            if _looks_like_local_path(value):
                warnings.append(
                    {
                        "code": "LOCAL_PATH_IN_CODE_REPOS",
                        "business": business,
                        "message": f"{business}.code_repos.{role} 是本机路径，共享配置只应写 remote URL（本机路径放 .workflow/local-repos.json）",
                    }
                )
    team_repos = team.get("code_repos", {}) if isinstance(team, dict) else {}
    if isinstance(team_repos, dict):
        for role, entry in team_repos.items():
            if not isinstance(entry, dict):
                continue
            if not entry.get("remote") and not any(
                entry.get(k) for k in ("local_path", "local")
            ):
                warnings.append(
                    {
                        "code": "MISSING_REPO_REMOTE",
                        "business": business,
                        "message": f"{business} 团队配置 {role} 未登记 remote URL（N/A 或空值）：多机无法 clone/remote 校验，请向负责人确认 git 地址",
                    }
                )
            for key in ("local_path", "local"):
                if entry.get(key) and _looks_like_local_path(str(entry[key])):
                    warnings.append(
                        {
                            "code": "LOCAL_PATH_IN_TEAM_CONFIG",
                            "business": business,
                            "message": f"{business} 团队配置 {role}.{key} 是本机路径，建议删除并改用 .workflow/local-repos.json / layout_setup.py where",
                        }
                    )
    return warnings


def _roles_owner_list(value: object) -> list[str]:
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    return []


def normalize_owners(data: dict) -> dict[str, list[str]]:
    """返回 role -> id 列表（pm 缺省回退 acceptance.accepted_by）。"""
    raw = data.get("owners") if isinstance(data.get("owners"), dict) else {}
    owners: dict[str, list[str]] = {}
    for role in ROLE_KEYS:
        owners[role] = _roles_owner_list(raw.get(role))
    if not owners["pm"]:
        accepted = (
            data.get("acceptance", {}).get("accepted_by")
            if isinstance(data.get("acceptance"), dict)
            else ""
        )
        if isinstance(accepted, str) and accepted.strip():
            owners["pm"] = [accepted.strip()]
    return owners


def validate_input_data(
    data: dict,
    *,
    path: Path,
    business_id: str,
    docs_root: Path,
    root: Path,
    members: dict[str, dict],
    registry: dict | None,
    platform: str = "",
) -> tuple[list[dict], list[dict]]:
    violations: list[dict] = []
    warnings: list[dict] = []

    def bad(code: str, message: str) -> None:
        violations.append(
            {"code": code, "message": f"{path}: {message}", "file": str(path)}
        )

    def warn(code: str, message: str) -> None:
        warnings.append(
            {"code": code, "message": f"{path}: {message}", "file": str(path)}
        )

    def check_member(mid: str, role: str | None, field: str) -> bool:
        member = members.get(mid)
        if not member:
            bad("UNKNOWN_MEMBER", f"{field} 引用未知成员 id: {mid}")
            return False
        if member.get("status") != "active":
            bad(
                "MEMBER_LEFT",
                f"{field} 引用非在职成员: {mid}（status={member.get('status')}）",
            )
        if role and role in ROLE_KEYS and role not in member.get("capabilities", []):
            warn("CAPABILITY_MISMATCH", f"{field} 成员 {mid} 能力不含角色 {role}")
        return True

    if not isinstance(data, dict):
        bad("INTAKE_OBJECT", "输入元数据必须是 JSON object")
        return violations, warnings
    if data.get("schema") != 2:
        bad("INTAKE_SCHEMA", "schema 必须为 2（新格式，不兼容 schema 1）")
    for field in ("module", "title"):
        if not isinstance(data.get(field), str) or not data[field].strip():
            bad("INTAKE_FIELD", f"{field} 必须为非空字符串")
    slug = data.get("slug")
    if not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug or ""):
        bad("INTAKE_SLUG", "slug 必须为小写字母/数字/连字符")
    elif path.name != f"{slug}.json":
        bad("INTAKE_SLUG", f"文件名应为 {slug}.json")
    review = data.get("review")
    if not isinstance(review, dict) or not isinstance(review.get("required"), bool):
        bad("INTAKE_REVIEW", "缺少 review 对象（required 必须为布尔值）")
    review_status = review.get("status") if isinstance(review, dict) else None
    needs_baseline = review_status != "pending_changes"
    acc = data.get("acceptance")
    accepted_by = ""
    if not isinstance(acc, dict):
        if needs_baseline:
            bad("INTAKE_ACCEPTANCE", "缺少 acceptance 对象")
        acc = {}
    accepted_by = acc.get("accepted_by") if isinstance(acc, dict) else ""
    if needs_baseline and (not isinstance(accepted_by, str) or not accepted_by.strip()):
        bad("INTAKE_ACCEPTANCE", "acceptance.accepted_by 必须为非空成员 id")
    elif isinstance(accepted_by, str) and accepted_by.strip():
        check_member(accepted_by.strip(), "pm", "acceptance.accepted_by")
    if not isinstance(data.get("updated_at"), str) or not data["updated_at"].strip():
        bad("INTAKE_TIME", "updated_at 必须为 ISO8601 字符串")
    if data.get("source_mode") not in {"external", "internal", "mixed"}:
        bad("INTAKE_SOURCE_MODE", "source_mode 必须为 external / internal / mixed")
    if "ui_impact" in data and not isinstance(data["ui_impact"], bool):
        bad("INTAKE_UI_IMPACT", "ui_impact 必须为布尔值")

    owners_obj = data.get("owners")
    if not isinstance(owners_obj, dict):
        if needs_baseline:
            bad(
                "MISSING_OWNERS",
                "缺少 owners 对象（pm/be/fe/qa -> 成员 id 或 id 数组）",
            )
        owners_obj = {}
    for role in owners_obj:
        if role not in ROLE_KEYS:
            bad("INVALID_OWNER_ROLE", f"owners 含非法角色 {role!r}（仅 pm/be/fe/qa）")
    owners = normalize_owners(data)
    for role in ROLE_KEYS:
        raw = owners_obj.get(role)
        if raw is not None and not isinstance(raw, (str, list)):
            bad("INVALID_OWNERS", f"owners.{role} 必须为成员 id 或 id 数组")
        for idx, mid in enumerate(owners[role]):
            check_member(mid, role, f"owners.{role}[{idx}]")
    if needs_baseline and not any(owners[r] for r in ROLE_KEYS):
        bad("MISSING_OWNERS", "owners 至少需配置一个角色负责人")
    if platform and platform != "local-file":
        for role in ROLE_KEYS:
            for mid in owners.get(role, []):
                member = members.get(mid)
                if (
                    member
                    and member.get("status") == "active"
                    and not account_for_platform(member, platform)
                ):
                    warn(
                        "MISSING_PLATFORM_ACCOUNT",
                        f"owners.{role} 成员 {mid} 缺少平台 {platform} 账号（团队成员目录.json accounts）",
                    )
    if not owners.get("pm") and isinstance(accepted_by, str) and accepted_by.strip():
        owners["pm"] = [accepted_by.strip()]
    if owners.get("pm"):
        check_member(owners["pm"][0], "pm", "owners.pm / accepted_by")

    multi_roles = [role for role in ROLE_KEYS if len(owners.get(role, [])) > 1]
    lead = data.get("lead")
    all_owner_ids = {mid for ids in owners.values() for mid in ids}
    if multi_roles:
        if not isinstance(lead, str) or not lead.strip():
            bad(
                "MISSING_LEAD",
                f"同角色多人（{','.join(multi_roles)}）必须填 lead（技术/设计负责人成员 id）",
            )
        else:
            if lead.strip() not in all_owner_ids:
                bad("INVALID_LEAD", f"lead={lead!r} 必须是本需求 owners 成员之一")
            check_member(lead.strip(), None, "lead")
        if not isinstance(data.get("workstreams"), list) or not data.get("workstreams"):
            bad(
                "MISSING_WORKSTREAMS",
                "同角色多人必须填 workstreams 明确分工；若两块可独立验收请拆成两个 slug",
            )
    elif lead is not None:
        if not isinstance(lead, str) or lead.strip() not in all_owner_ids:
            bad("INVALID_LEAD", "lead 必须为本需求 owners 成员 id 字符串")
        else:
            check_member(lead.strip(), None, "lead")

    workstreams = data.get("workstreams")
    covered: dict[str, set[str]] = {role: set() for role in ROLE_KEYS}
    if workstreams is not None:
        if not isinstance(workstreams, list):
            bad("INVALID_WORKSTREAMS", "workstreams 必须为数组")
        else:
            seen_ws: set[str] = set()
            for idx, ws in enumerate(workstreams):
                if not isinstance(ws, dict):
                    bad("INVALID_WORKSTREAMS", f"workstreams[{idx}] 必须为对象")
                    continue
                wid = ws.get("id")
                if not isinstance(wid, str) or not wid.strip():
                    bad(
                        "INVALID_WORKSTREAMS", f"workstreams[{idx}].id 必须为非空字符串"
                    )
                elif wid in seen_ws:
                    bad("INVALID_WORKSTREAMS", f"workstreams id 重复: {wid}")
                else:
                    seen_ws.add(wid)
                for field in ("name", "scope"):
                    if not isinstance(ws.get(field), str) or not ws[field].strip():
                        bad(
                            "INVALID_WORKSTREAMS",
                            f"workstreams[{idx}].{field} 必须为非空字符串",
                        )
                ws_owners = ws.get("owners")
                if not isinstance(ws_owners, dict) or not ws_owners:
                    bad(
                        "INVALID_WORKSTREAMS",
                        f"workstreams[{idx}].owners 必须为非空对象",
                    )
                    continue
                for role, val in ws_owners.items():
                    if role not in ROLE_KEYS:
                        bad(
                            "INVALID_WORKSTREAMS",
                            f"workstreams[{idx}].owners 含非法角色 {role!r}",
                        )
                        continue
                    ids = _roles_owner_list(val)
                    if not ids:
                        bad(
                            "INVALID_WORKSTREAMS",
                            f"workstreams[{idx}].owners.{role} 不能为空",
                        )
                    for mid in ids:
                        if mid not in owners.get(role, []):
                            bad(
                                "WORKSTREAM_OWNER_NOT_IN_OWNERS",
                                f"workstreams[{idx}].owners.{role} 的 {mid} 不在需求 owners.{role} 中",
                            )
                        check_member(mid, role, f"workstreams[{idx}].owners.{role}")
                        covered[role].add(mid)
            for role in multi_roles:
                for mid in owners.get(role, []):
                    if mid not in covered[role]:
                        bad(
                            "WORKSTREAM_MISSING_OWNER",
                            f"owners.{role} 的 {mid} 未出现在任何 workstream 分工中",
                        )

    cross = data.get("cross_team")
    if cross is not None:
        if not isinstance(cross, list):
            bad("INVALID_CROSS_TEAM", "cross_team 必须为数组")
        else:
            known_businesses = (
                set(registry.get("businesses", {}).keys())
                if isinstance(registry, dict)
                else {business_id}
            )
            seen_sub: set[str] = set()
            for idx, item in enumerate(cross):
                if not isinstance(item, dict):
                    bad("INVALID_CROSS_TEAM", f"cross_team[{idx}] 必须为对象")
                    continue
                for field in ("sub_slug", "role", "contact", "our_contact", "scope"):
                    if not isinstance(item.get(field), str) or not item[field].strip():
                        bad(
                            "INVALID_CROSS_TEAM",
                            f"cross_team[{idx}].{field} 必须为非空字符串",
                        )
                role = str(item.get("role", "")).lower()
                if role not in ROLE_KEYS:
                    bad(
                        "INVALID_CROSS_TEAM",
                        f"cross_team[{idx}].role 必须为 pm/be/fe/qa",
                    )
                sub_slug = item.get("sub_slug")
                if isinstance(sub_slug, str) and sub_slug.strip():
                    if sub_slug in seen_sub and not item.get("business"):
                        bad(
                            "INVALID_CROSS_TEAM",
                            f"cross_team sub_slug 重复: {sub_slug}",
                        )
                    seen_sub.add(sub_slug)
                biz = item.get("business")
                if biz is not None:
                    if not isinstance(biz, str) or not biz.strip():
                        bad(
                            "INVALID_CROSS_TEAM",
                            f"cross_team[{idx}].business 必须为非空字符串或省略",
                        )
                    elif biz not in known_businesses:
                        bad(
                            "UNKNOWN_BUSINESS",
                            f"cross_team[{idx}].business 未在 workflow.config.json 登记: {biz}",
                        )
                for field, role_hint in (("contact", role), ("our_contact", None)):
                    mid = item.get(field)
                    if isinstance(mid, str) and mid.strip():
                        check_member(
                            mid.strip(),
                            role_hint if field == "contact" else None,
                            f"cross_team[{idx}].{field}",
                        )
                if "backup_contact" in item:
                    bad(
                        "LEGACY_FIELD",
                        f"cross_team[{idx}].backup_contact 已移除（无 backup）",
                    )

    parent = data.get("parent")
    if parent is not None:
        if not isinstance(parent, dict):
            bad("INVALID_PARENT", "parent 必须为对象 {business?, slug}")
        else:
            pslug = parent.get("slug")
            if not isinstance(pslug, str) or not pslug.strip():
                bad("INVALID_PARENT", "parent.slug 必须为非空字符串")
            pbiz = parent.get("business")
            known_businesses = (
                set(registry.get("businesses", {}).keys())
                if isinstance(registry, dict)
                else {business_id}
            )
            if pbiz is not None and (
                not isinstance(pbiz, str) or pbiz not in known_businesses
            ):
                bad("INVALID_PARENT", f"parent.business 未登记: {pbiz}")
            if pbiz in (None, business_id) and isinstance(pslug, str) and pslug == slug:
                bad("INVALID_PARENT", "parent 不能指向自身")

    baseline = data.get("baseline")
    if needs_baseline and (
        not isinstance(baseline, dict) or not isinstance(baseline.get("prd"), dict)
    ):
        bad("INTAKE_BASELINE", "缺少 baseline.prd 对象")
    if (
        not needs_baseline
        or not isinstance(baseline, dict)
        or not isinstance(baseline.get("prd"), dict)
    ):
        pass
    else:
        prd = baseline["prd"]
        kind = prd.get("kind")
        if kind not in PRD_KINDS:
            bad(
                "INTAKE_PRD_KIND",
                "baseline.prd.kind 必须为 external / internal / shared",
            )
        if not isinstance(prd.get("path"), str) or not prd["path"].strip():
            bad("INTAKE_PRD_PATH", "baseline.prd.path 必须为非空字符串")
        if not isinstance(prd.get("sha256"), str) or not re.fullmatch(
            r"[0-9a-f]{64}", prd.get("sha256", "")
        ):
            bad("INTAKE_PRD_SHA", "baseline.prd.sha256 必须为 64 位小写 hex")
        pbiz = prd.get("business")
        known_businesses = (
            set(registry.get("businesses", {}).keys())
            if isinstance(registry, dict)
            else {business_id}
        )
        if pbiz is not None and (
            not isinstance(pbiz, str) or pbiz not in known_businesses
        ):
            bad("INVALID_PRD_BUSINESS", f"baseline.prd.business 未登记: {pbiz}")
        if kind == "shared":
            sections = prd.get("sections")
            if (
                not isinstance(sections, list)
                or not sections
                or any(not isinstance(s, str) or not s.strip() for s in sections)
            ):
                bad(
                    "INTAKE_PRD_SECTIONS",
                    "shared PRD 必须提供非空 sections（章节标题/编号/锚点数组）",
                )
        elif "business" in prd and pbiz not in (None, business_id):
            bad("INVALID_PRD_BUSINESS", "非 shared PRD 不应引用其他业务 PRD")
    ticket = data.get("ticket")
    if ticket is not None:
        for err in validate_mapping(ticket, expected_platform=platform or None):
            bad(err["code"], f"ticket: {err['message']}")
        if isinstance(ticket, dict) and platform:
            try:
                normalized = normalize_platform(platform)
            except TicketIdentityError:
                normalized = platform
            if normalized != "local-file" and not ticket.get("url"):
                warn(
                    "TICKET_URL_MISSING",
                    "ticket.url 为空（建议填写可点击 URL 供 commit/PR Refs 使用）",
                )
    return violations, warnings


def _validate_team_refs(
    business: str, team: dict, members: dict[str, dict], platform: str
) -> tuple[list[dict], list[dict]]:
    violations: list[dict] = []
    warnings: list[dict] = []
    for role, ids in team.get("roles", {}).items():
        for mid in ids:
            member = members.get(mid)
            if not member:
                violations.append(
                    {
                        "code": "UNKNOWN_MEMBER",
                        "business": business,
                        "message": f"{business} roles.{role} 引用未知成员 id: {mid}",
                    }
                )
                continue
            if member.get("status") != "active":
                violations.append(
                    {
                        "code": "MEMBER_LEFT",
                        "business": business,
                        "message": f"{business} roles.{role} 引用非在职成员: {mid}（status={member.get('status')}）",
                    }
                )
            if role in ROLE_KEYS and role not in member.get("capabilities", []):
                warnings.append(
                    {
                        "code": "CAPABILITY_MISMATCH",
                        "business": business,
                        "message": f"{business} roles.{role} 成员 {mid} 能力不含角色 {role}",
                    }
                )
            if platform != "local-file" and not account_for_platform(member, platform):
                warnings.append(
                    {
                        "code": "MISSING_PLATFORM_ACCOUNT",
                        "business": business,
                        "message": f"{business} roles.{role} 成员 {mid} 缺少平台 {platform} 账号",
                    }
                )
    return violations, warnings


def _validate_business_inputs(
    root: Path,
    business: str,
    docs_root: Path,
    members: dict[str, dict],
    registry: dict | None,
    platform: str = "",
) -> tuple[list[dict], list[dict]]:
    violations: list[dict] = []
    warnings: list[dict] = []
    inputs_dir = docs_root / "docs/spec/inputs"
    if not inputs_dir.is_dir():
        return violations, warnings
    import importlib.util

    lib_path = Path(__file__).resolve().parent / "validate" / "validate_lib.py"
    spec = importlib.util.spec_from_file_location("_validate_lib", lib_path)
    if spec is None or spec.loader is None:
        raise ConfigError("VALIDATOR_NOT_FOUND", f"无法加载校验库: {lib_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for path in sorted(inputs_dir.glob("*.json")):
        for item in module.validate_intake(path, root):
            entry = {"business": business, **item}
            violations.append(entry)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        _v, w = validate_input_data(
            data,
            path=path,
            business_id=business,
            docs_root=docs_root,
            root=root,
            members=members,
            registry=registry,
            platform=platform,
        )
        for item in w:
            warnings.append({"business": business, **item})
    return violations, warnings


def validate_registry(repo: Path) -> dict:
    root = Path(repo).resolve()
    registry = load_registry(root)
    violations: list[dict] = []
    warnings: list[dict] = []
    members: dict[str, dict] = {}
    members_path = members_file_path(root, registry)
    try:
        members, members_path = load_members(root, registry)
    except ConfigError as exc:
        violations.append({"code": exc.code, "message": exc.message})

    if registry is None:
        try:
            info = resolve_business(root)
            team = info["team_config"]
            v, w = _validate_team_refs(
                info["business_id"], team, members, team["platform"]
            )
            violations.extend(v)
            warnings.extend(w)
            warnings.extend(_collect_path_warnings(info["business_id"], {}, team))
            iv, iw = _validate_business_inputs(
                root,
                info["business_id"],
                Path(info["docs_root"]),
                members,
                None,
                team["platform"],
            )
            violations.extend(iv)
            warnings.extend(iw)
        except ConfigError as exc:
            violations.append({"code": exc.code, "message": exc.message})
        return {
            "ok": not violations,
            "repo": str(root),
            "registry": False,
            "members": str(members_path),
            "businesses": ["default"],
            "violations": violations,
            "warnings": warnings,
        }

    seen_names: dict[str, str] = {}
    seen_roots: dict[str, str] = {}
    business_ids: list[str] = []
    for key, item in sorted(registry["businesses"].items()):
        business_ids.append(key)
        if not isinstance(item, dict):
            violations.append(
                {"code": "INVALID_BUSINESS", "message": f"{key} 不是对象"}
            )
            continue
        docs_root_raw = item.get("docs_root", key)
        names = [key, item.get("display_name", "")] + list(item.get("aliases", []))
        for name in names:
            text = str(name).strip()
            if not text:
                continue
            folded = text.casefold()
            if folded in seen_names and seen_names[folded] != key:
                violations.append(
                    {
                        "code": "DUPLICATE_BUSINESS_ALIAS",
                        "message": f"别名/名称 {text!r} 同时属于 {seen_names[folded]} 与 {key}",
                    }
                )
            seen_names[folded] = key
        docs_root = (root / docs_root_raw).resolve()
        if not docs_root.is_relative_to(root):
            violations.append(
                {
                    "code": "INVALID_DOCS_ROOT",
                    "message": f"business {key} docs_root 逃逸: {docs_root_raw}",
                }
            )
            continue
        root_text = docs_root.relative_to(root).as_posix()
        if root_text in seen_roots:
            violations.append(
                {
                    "code": "DUPLICATE_DOCS_ROOT",
                    "message": f"business {key} 与 {seen_roots[root_text]} 共用 docs_root {root_text}",
                }
            )
        seen_roots[root_text] = key
        try:
            team = parse_team_config(docs_root / "docs/spec/团队配置.md")
            if not team["ticket"]["id"]:
                violations.append(
                    {"code": "MISSING_TARGET", "message": f"{key} 缺少 ticket 目标"}
                )
            v, w = _validate_team_refs(key, team, members, team["platform"])
            violations.extend(v)
            warnings.extend(w)
            warnings.extend(
                _collect_path_warnings(key, item.get("code_repos", {}), team)
            )
            iv, iw = _validate_business_inputs(
                root, key, docs_root, members, registry, team["platform"]
            )
            violations.extend(iv)
            warnings.extend(iw)
        except ConfigError as exc:
            violations.append(
                {"code": exc.code, "business": key, "message": exc.message}
            )
    return {
        "ok": not violations,
        "repo": str(root),
        "registry": True,
        "members": str(members_path),
        "businesses": business_ids,
        "violations": violations,
        "warnings": warnings,
    }


def member_impact(repo: Path, member_id: str) -> dict:
    """列出指定成员在团队配置/inputs/本地 ticket 中的所有引用（只读）。"""
    root = Path(repo).resolve()
    registry = load_registry(root)
    refs: list[dict] = []
    business_ids = list(registry["businesses"].keys()) if registry else ["default"]
    for business in business_ids:
        try:
            info = resolve_business(
                root, business=None if registry is None else business
            )
        except ConfigError:
            continue
        docs_root = Path(info["docs_root"])
        for role, ids in info["team_config"].get("roles", {}).items():
            if member_id in ids:
                refs.append(
                    {
                        "where": "team_config.roles",
                        "business": business,
                        "role": role,
                        "file": info["team_config"]["path"],
                    }
                )
        inputs_dir = docs_root / "docs/spec/inputs"
        for path in sorted(inputs_dir.glob("*.json")) if inputs_dir.is_dir() else []:
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            if not isinstance(data, dict):
                continue
            for role, ids in normalize_owners(data).items():
                if member_id in ids:
                    refs.append(
                        {
                            "where": "inputs.owners",
                            "business": business,
                            "role": role,
                            "slug": data.get("slug"),
                            "file": str(path),
                        }
                    )
            if data.get("lead") == member_id:
                refs.append(
                    {
                        "where": "inputs.lead",
                        "business": business,
                        "slug": data.get("slug"),
                        "file": str(path),
                    }
                )
            for ws in data.get("workstreams") or []:
                if not isinstance(ws, dict):
                    continue
                for role, val in (ws.get("owners") or {}).items():
                    if member_id in _roles_owner_list(val):
                        refs.append(
                            {
                                "where": "inputs.workstreams.owners",
                                "business": business,
                                "slug": data.get("slug"),
                                "workstream": ws.get("id"),
                                "role": role,
                                "file": str(path),
                            }
                        )
            for idx, item in enumerate(data.get("cross_team") or []):
                if not isinstance(item, dict):
                    continue
                for field in ("contact", "our_contact"):
                    if item.get(field) == member_id:
                        refs.append(
                            {
                                "where": f"inputs.cross_team[{idx}].{field}",
                                "business": business,
                                "slug": data.get("slug"),
                                "file": str(path),
                            }
                        )
        ticket_dir = docs_root / (info["team_config"]["ticket"].get("id") or "")
        if ticket_dir.is_dir():
            for path in sorted(ticket_dir.glob("T-*.md")):
                text = read_text(path)
                m = re.search(r"(?m)^- 负责人ID[：:]\s*(\S+)", text)
                assignee_id = m.group(1).strip() if m else ""
                if not assignee_id:
                    m2 = re.search(r"(?m)^- 负责人[：:]\s*([^\s（(]+)", text)
                    assignee_id = m2.group(1).strip() if m2 else ""
                if assignee_id == member_id:
                    status_m = re.search(r"(?m)^- 状态[：:]\s*(\S+)", text)
                    refs.append(
                        {
                            "where": "ticket.assignee",
                            "business": business,
                            "ticket": path.stem,
                            "status": status_m.group(1) if status_m else "",
                            "file": str(path),
                        }
                    )
    return {"ok": True, "repo": str(root), "member": member_id, "references": refs}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    resolve = sub.add_parser("resolve", help="解析业务与载体配置")
    resolve.add_argument("--repo", default=".")
    resolve.add_argument("--business")
    resolve.add_argument("--ticket-key")
    validate = sub.add_parser("validate", help="校验成员目录、团队配置与 inputs")
    validate.add_argument("--repo", default=".")
    impact = sub.add_parser(
        "impact", help="列出某成员在团队配置/inputs/ticket 中的引用"
    )
    impact.add_argument("--repo", default=".")
    impact.add_argument("--member", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "resolve":
            result = {
                "ok": True,
                **resolve_business(Path(args.repo), args.business, args.ticket_key),
            }
        elif args.command == "impact":
            result = member_impact(Path(args.repo), args.member)
        else:
            result = validate_registry(Path(args.repo))
    except ConfigError as exc:
        print(
            json.dumps(
                {"ok": False, "error": exc.code, "message": exc.message},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2 if args.command == "resolve" else 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.command == "impact":
        return 0
    return 0 if result.get("ok", False) else 1


if __name__ == "__main__":
    raise SystemExit(main())
