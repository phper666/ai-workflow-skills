#!/usr/bin/env python3
"""共享文档仓业务解析与团队配置校验（stdlib only）。

支持方案 A：
- 文档仓根 `workflow.config.json` 登记 businesses：business_id / docs_root / aliases /
  owners / code_repos（仅路由与元信息，不重复载体配置）。
- 每个业务根 `<docs_root>/docs/spec/团队配置.md` 是唯一载体事实源：
  platform / ticket 载体 / q-item 载体 / roles / 可选 ticket_automation 策略。

用法：
  python3 scripts/workflow_config.py resolve --repo <docs-repo> \
      [--business <id|alias>] [--ticket-key <KEY-123|URL>]
  python3 scripts/workflow_config.py validate --repo <docs-repo>
退出码：0 通过；1 校验失败；2 用法/解析失败。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

CARRIER_LINE_RE = re.compile(
    r"(?m)^\s*[-*]?\s*(ticket|q-item)\s*载体\s*[:：]\s*\{([^}]*)\}"
)
PLATFORM_RE = re.compile(r"(?m)^\s*[-*]?\s*platform\s*[:：]\s*([A-Za-z0-9_-]+)")
ROLE_RE = re.compile(r"(?m)^\s*(pm|be|fe|qa)\s*[:：]\s*\{([^}]*)\}", re.IGNORECASE)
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
        raise ConfigError("INVALID_WORKFLOW_CONFIG", "需要 businesses 对象: workflow.config.json")
    if not data["businesses"]:
        raise ConfigError("INVALID_WORKFLOW_CONFIG", "businesses 不能为空")
    return data


def parse_code_repos(text: str) -> dict[str, dict[str, str]]:
    match = CODE_REPO_SECTION_RE.search(text)
    if not match:
        return {}
    repos: dict[str, dict[str, str]] = {}
    for role, body in CODE_REPO_LINE_RE.findall(match.group(1)):
        kv = parse_kv_body(body)
        if kv:
            repos[role.lower()] = {key: value for key, value in kv.items() if value}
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
    roles: dict[str, dict[str, str]] = {}
    for role, body in ROLE_RE.findall(text):
        kv = parse_kv_body(body)
        roles[role.lower()] = {
            "name": kv.get("name", "").strip(),
            "account": kv.get("account", "").strip(),
        }
    policy = {"product_ticket": "confirm", "subtasks": "confirm", "close_ticket": "never"}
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
        if wanted in {str(name).strip().casefold() for name in names if str(name).strip()}:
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
        raise ConfigError("UNKNOWN_BUSINESS", f"ticket 前缀 {prefix!r} 未匹配任何业务别名")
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
        team_config_path = docs_root / "docs/spec/团队配置.md"
        team = parse_team_config(team_config_path)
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
        }

    # 单业务/直接项目根（无 workflow.config.json）
    docs_root = root
    team_config_path = docs_root / "docs/spec/团队配置.md"
    team = parse_team_config(team_config_path)
    if business and business.casefold() not in ("default", "current", root.name.casefold()):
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
    }


def resolve_scope(repo: Path, scope: str | None = None) -> tuple[Path, dict]:
    """解析 --scope <business>；没有 scope 且仓库有注册表时按解析规则（唯一业务）。"""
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


def _collect_path_warnings(
    business: str,
    cfg_repos: object,
    team: dict,
) -> list[dict]:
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


def validate_registry(repo: Path) -> dict:
    root = Path(repo).resolve()
    registry = load_registry(root)
    if registry is None:
        info = resolve_business(root)
        team = {}
        try:
            team = parse_team_config(Path(info["docs_root"]) / "docs/spec/团队配置.md")
        except ConfigError:
            pass
        return {
            "ok": True,
            "repo": str(root),
            "registry": False,
            "businesses": [info["business_id"]],
            "violations": [],
            "warnings": _collect_path_warnings(info["business_id"], {}, team),
        }
    violations: list[dict] = []
    warnings: list[dict] = []
    seen_names: dict[str, str] = {}
    seen_roots: dict[str, str] = {}
    business_ids: list[str] = []
    for key, item in sorted(registry["businesses"].items()):
        business_ids.append(key)
        if not isinstance(item, dict):
            violations.append({"code": "INVALID_BUSINESS", "message": f"{key} 不是对象"})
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
            warnings.extend(
                _collect_path_warnings(key, item.get("code_repos", {}), team)
            )
        except ConfigError as exc:
            violations.append({"code": exc.code, "message": exc.message})
    return {
        "ok": not violations,
        "repo": str(root),
        "registry": True,
        "businesses": business_ids,
        "violations": violations,
        "warnings": warnings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    resolve = sub.add_parser("resolve", help="解析业务与载体配置")
    resolve.add_argument("--repo", default=".")
    resolve.add_argument("--business")
    resolve.add_argument("--ticket-key")
    validate = sub.add_parser("validate", help="校验 workflow.config.json 与各业务团队配置")
    validate.add_argument("--repo", default=".")
    args = parser.parse_args(argv)
    try:
        if args.command == "resolve":
            result = {"ok": True, **resolve_business(Path(args.repo), args.business, args.ticket_key)}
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
    return 0 if result.get("ok", False) else 1


if __name__ == "__main__":
    raise SystemExit(main())
