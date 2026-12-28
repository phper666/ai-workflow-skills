#!/usr/bin/env python3
"""Change propagation 引用图扫描（stdlib only，不依赖 LLM/外部服务）。

用途（G5）：共识规则变更时，沿规则编号扫描 docs/ 下所有引用，产出可复核的
影响清单骨架，避免只靠人工 grep 漏掉契约/QA/设计/记录引用。

用法：
  python3 ref_scan.py scan --repo . --rule CON-R-m1-001 --json
  python3 ref_scan.py scan --repo . --rule CON-R-m1-001 --write-impact
  python3 ref_scan.py scan --repo . --rules-file changed-rules.txt --json
  python3 ref_scan.py scan --repo . --git-diff main --write-impact
  python3 ref_scan.py scan --repo . --rule CON-R-m1-001 --refresh-impact

纪律：
- 只扫描 docs/ 下的文本文件（默认 md/yaml/yml/json/jsonc/txt）；跳过 `影响清单-*.md` 自身；
- `--write-impact` 已存在的 `docs/spec/影响清单-<rule>.md` 默认不覆盖（保护人工补齐的责任人/状态），
  需显式 `--force` 才覆盖；
- 引用缺失/编号未登记时仍由调用方按 skill 规则退化人工确认（本脚本不替代责任人判断）。
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

DEFAULT_INCLUDES = (
    "docs/**/*.md",
    "docs/**/*.yaml",
    "docs/**/*.yml",
    "docs/**/*.json",
    "docs/**/*.jsonc",
    "docs/**/*.txt",
)
IGNORED_DIRS = {".git", "node_modules", "__pycache__", "dist", "build", ".next"}
MAX_FILE_BYTES = 2 * 1024 * 1024


def safe_rule_name(rule: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", rule).strip("_") or "rule"


def rule_pattern(rule: str) -> re.Pattern[str]:
    escape = re.escape(rule)
    return re.compile(rf"(?<![A-Za-z0-9_-]){escape}(?![A-Za-z0-9_-])")


def classify(path: Path, repo: Path) -> str:
    rel = path.relative_to(repo).as_posix()
    if rel.startswith("docs/api/"):
        return "api"
    if rel.startswith("docs/qa/"):
        return "qa"
    if rel.startswith("docs/design/"):
        return "design"
    if rel.startswith("docs/records/"):
        return "records"
    if rel.startswith("docs/prd/"):
        return "prd"
    if rel.startswith("docs/prototype/"):
        return "prototype"
    if rel.startswith("docs/ui/"):
        return "ui"
    if rel.startswith("docs/lessons/"):
        return "lessons"
    if rel.startswith("docs/spec/"):
        if "tickets" in path.parts:
            return "ticket"
        name = path.name
        if name.startswith("共识-") or name.startswith("共识_"):
            return "consensus"
        if name.startswith("变更摘要"):
            return "change-summary"
        if name.startswith("影响清单"):
            return "impact-list"
        if name.startswith("规则索引"):
            return "rule-index"
        return "spec"
    if rel.startswith("docs/"):
        return "doc"
    return "other"


def collect_files(repo: Path, includes: list[str]) -> list[Path]:
    seen: set[Path] = set()
    for pattern in includes:
        for path in repo.glob(pattern):
            if not path.is_file() or path.is_symlink():
                continue
            try:
                rel_parts = path.relative_to(repo).parts
            except ValueError:
                continue
            if any(part in IGNORED_DIRS for part in rel_parts):
                continue
            if path.name.startswith("影响清单-"):
                continue
            try:
                if path.stat().st_size > MAX_FILE_BYTES:
                    continue
            except OSError:
                continue
            seen.add(path)
    return sorted(seen)


def load_rules(args: argparse.Namespace) -> list[str]:
    rules = list(args.rule or [])
    rules_file = getattr(args, "rules_file", None)
    if rules_file:
        path = Path(rules_file)
        if not path.is_file():
            raise FileNotFoundError(f"rules file not found: {path}")
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                rules.append(line)
    deduped: list[str] = []
    for rule in rules:
        if rule and rule not in deduped:
            deduped.append(rule)
    return deduped


def scan(repo: Path, rules: list[str], includes: list[str]) -> dict:
    patterns = {rule: rule_pattern(rule) for rule in rules}
    files = collect_files(repo, includes)
    references: list[dict] = []
    for path in files:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if not any(pat.search(text) for pat in patterns.values()):
            continue
        rel = path.relative_to(repo).as_posix()
        kind = classify(path, repo)
        for lineno, line in enumerate(text.splitlines(), 1):
            snippet = line.strip()[:200]
            for rule in rules:
                if patterns[rule].search(line):
                    references.append(
                        {
                            "rule": rule,
                            "kind": kind,
                            "path": rel,
                            "line": lineno,
                            "snippet": snippet,
                        }
                    )
    summary: dict[str, dict] = {}
    for rule in rules:
        rows = [r for r in references if r["rule"] == rule]
        by_kind: dict[str, int] = {}
        for row in rows:
            by_kind[row["kind"]] = by_kind.get(row["kind"], 0) + 1
        summary[rule] = {
            "total": len(rows),
            "by_kind": dict(sorted(by_kind.items())),
            "paths": sorted({row["path"] for row in rows}),
        }
    return {
        "repo": str(repo),
        "generated_at": date.today().isoformat(),
        "rules": rules,
        "scanned_files": len(files),
        "references": references,
        "summary": summary,
    }


def load_members_map(start: Path) -> dict[str, str]:
    """向上查找顶层 团队成员目录.json，返回 id -> name。"""
    for base in [start, *start.parents]:
        candidate = base / "团队成员目录.json"
        if not candidate.is_file():
            continue
        try:
            data = json.loads(candidate.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}
        members = data.get("members") if isinstance(data, dict) else None
        if not isinstance(members, list):
            return {}
        result: dict[str, str] = {}
        for row in members:
            if isinstance(row, dict) and isinstance(row.get("id"), str):
                result[row["id"]] = str(row.get("name") or row["id"])
        return result
    return {}


def parse_team_roles(repo: Path, team_config: str) -> dict[str, str]:
    """解析 roles 的 id 列表并映射为姓名（取该角色首个 id；schema v2 无旧对象写法）。"""
    path = Path(team_config)
    if not path.is_absolute():
        path = repo / path
    if not path.is_file():
        return {}
    members = load_members_map(path.parent)
    roles: dict[str, str] = {}
    in_roles = False
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if re.match(r"^\s*roles\s*[:：]\s*$", line):
            in_roles = True
            continue
        if in_roles:
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            if not line[:1].isspace():
                in_roles = False
                continue
            match = re.match(
                r"^\s+(pm|be|fe|qa)\s*:\s*\[(.*?)\]\s*(?:#.*)?$", line, re.IGNORECASE
            )
            if not match:
                continue
            role = match.group(1).lower()
            ids = [item.strip().strip("\"'") for item in match.group(2).split(",") if item.strip()]
            if ids:
                first = ids[0]
                roles[role] = members.get(first, first)
    return roles


def owner_for_kinds(kinds: list[str], roles: dict[str, str]) -> str:
    kind_set = set(kinds)
    if kind_set & {"api", "design", "records"}:
        role = "be"
    elif "qa" in kind_set:
        role = "qa"
    else:
        role = "pm"
    return roles.get(role) or roles.get("pm") or "待指派"


def parse_existing_impact(target: Path) -> dict[str, dict[str, str]]:
    if not target.is_file():
        return {}
    meta: dict[str, dict[str, str]] = {}
    for line in target.read_text(encoding="utf-8", errors="ignore").splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6:
            continue
        first = cells[0]
        if not (first.startswith("`") and first.endswith("`")):
            continue
        path = first.strip("`")
        meta[path] = {
            "handling": cells[3],
            "owner": cells[4],
            "status": cells[5],
        }
    return meta


def render_impact(
    rule: str,
    rows: list[dict],
    today: str,
    roles: dict[str, str] | None = None,
    existing_meta: dict[str, dict[str, str]] | None = None,
) -> str:
    roles = roles or {}
    existing_meta = existing_meta or {}
    lines = [
        f"# 影响清单（{rule} 变更）",
        "",
        f"> 生成：{today}；工具：`ref_scan.py`；状态为「待复核」的产物在责任人确认前不得宣称交付完成。"
        "责任人按 `docs/spec/团队配置.md` 角色映射补齐；处理方式由责任人/PM 分级确认。",
        "",
        "| 受影响产物 | 路径/行 | 类型 | 处理方式 | 责任人 | 状态 |",
        "|:--|:--|:--|:--|:--|:--|",
    ]
    if not rows:
        lines.append("| （未扫描到文档引用） | — | — | 人工确认影响清单 | — | 待复核 |")
        return "\n".join(lines) + "\n"
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        grouped.setdefault(row["path"], []).append(row)
    for path in sorted(grouped):
        items = grouped[path]
        line_refs = ", ".join(str(item["line"]) for item in items)
        kinds = sorted({item["kind"] for item in items})
        old = existing_meta.get(path, {})
        handling = old.get("handling") or "待评估"
        owner = old.get("owner") or owner_for_kinds(kinds, roles)
        status = old.get("status") or "待复核"
        lines.append(
            f"| `{path}` | `{path}:{line_refs}` | {', '.join(kinds)} | {handling} | {owner} | {status} |"
        )
    return "\n".join(lines) + "\n"


def write_impacts(
    result: dict,
    repo: Path,
    impact_dir: Path,
    force: bool,
    refresh: bool = False,
    roles: dict[str, str] | None = None,
) -> tuple[list[str], list[str], list[str]]:
    written: list[str] = []
    skipped: list[str] = []
    refreshed: list[str] = []
    impact_dir.mkdir(parents=True, exist_ok=True)
    today = result["generated_at"]
    for rule in result["rules"]:
        rows = [r for r in result["references"] if r["rule"] == rule]
        target = impact_dir / f"影响清单-{safe_rule_name(rule)}.md"
        if target.exists() and refresh:
            existing_meta = parse_existing_impact(target)
            target.write_text(
                render_impact(rule, rows, today, roles, existing_meta), encoding="utf-8"
            )
            refreshed.append(str(target))
            continue
        if target.exists() and not force:
            skipped.append(str(target))
            continue
        target.write_text(render_impact(rule, rows, today, roles), encoding="utf-8")
        written.append(str(target))
    return written, skipped, refreshed


def discover_changed_rules(repo: Path, base: str) -> list[str]:
    proc = subprocess.run(
        ["git", "-C", str(repo), "diff", "--unified=0", "--no-color", base, "--", "docs"],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"git diff failed for base {base}")
    rules: set[str] = set()
    for line in proc.stdout.splitlines():
        if line.startswith(("+++", "---")):
            continue
        if not line.startswith(("+", "-")):
            continue
        rules.update(re.findall(r"CON-R-[A-Za-z0-9]+-\d{3}", line))
    return sorted(rules)


def render_text(result: dict) -> str:
    lines = [
        f"Scanned {result['scanned_files']} files for {len(result['rules'])} rule(s):"
    ]
    for rule in result["rules"]:
        info = result["summary"][rule]
        kinds = ", ".join(f"{k}={v}" for k, v in info["by_kind"].items()) or "none"
        lines.append(f"- {rule}: {info['total']} reference(s) ({kinds})")
        for path in info["paths"]:
            lines.append(f"  - {path}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    scan_parser = sub.add_parser("scan", help="scan docs references for rule ids")
    scan_parser.add_argument("--repo", default=".", help="repository root (default: .)")
    scan_parser.add_argument(
        "--rule", action="append", default=[], help="rule id (repeatable)"
    )
    scan_parser.add_argument("--rules-file", help="file with one rule id per line")
    scan_parser.add_argument(
        "--git-diff",
        nargs="?",
        const="main",
        default=None,
        metavar="BASE",
        help="从 git diff <BASE> -- docs 变更行自动提取 CON-R 规则（默认 BASE=main）",
    )
    scan_parser.add_argument(
        "--include",
        action="append",
        default=None,
        help="glob relative to repo (repeatable; default docs/**/*.{md,yaml,yml,json,jsonc,txt})",
    )
    scan_parser.add_argument("--json", action="store_true", help="emit JSON")
    impact_group = scan_parser.add_mutually_exclusive_group()
    impact_group.add_argument(
        "--write-impact",
        action="store_true",
        help="write docs/spec/影响清单-<rule>.md (existing files skipped unless --force)",
    )
    impact_group.add_argument(
        "--refresh-impact",
        action="store_true",
        help="刷新已有影响清单的引用行号，保留处理方式/责任人/状态（缺失文件新建）",
    )
    scan_parser.add_argument(
        "--impact-dir",
        default="docs/spec",
        help="impact list directory relative to repo (default: docs/spec)",
    )
    scan_parser.add_argument("--force", action="store_true", help="overwrite existing impact files")
    scan_parser.add_argument(
        "--team-config",
        default="docs/spec/团队配置.md",
        help="团队配置路径（自动读取角色映射填责任人；缺省时保持待指派）",
    )
    args = parser.parse_args(argv)

    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        print(
            json.dumps({"error": f"repo not found: {repo}"}, ensure_ascii=False),
            file=sys.stderr,
        )
        return 2
    try:
        rules = load_rules(args)
        if args.git_diff is not None:
            rules = sorted(set(rules) | set(discover_changed_rules(repo, args.git_diff)))
    except FileNotFoundError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    except RuntimeError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    if not rules:
        print(
            json.dumps(
                {"error": "at least one --rule, --rules-file, or changed rule from --git-diff is required"},
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 2

    includes = list(args.include) if args.include else list(DEFAULT_INCLUDES)
    result = scan(repo, rules, includes)
    if args.write_impact or args.refresh_impact:
        impact_dir = Path(args.impact_dir)
        if not impact_dir.is_absolute():
            impact_dir = repo / impact_dir
        roles = parse_team_roles(repo, args.team_config)
        written, skipped, refreshed = write_impacts(
            result,
            repo,
            impact_dir,
            args.force,
            refresh=args.refresh_impact,
            roles=roles,
        )
        result["impact_files"] = written
        result["impact_refreshed"] = refreshed
        result["existing_skipped"] = skipped
        if roles:
            result["team_roles"] = roles
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render_text(result))
        for path in result.get("impact_files", []):
            print(f"wrote: {path}")
        for path in result.get("impact_refreshed", []):
            print(f"refreshed: {path}")
        for path in result.get("existing_skipped", []):
            print(f"skip existing: {path} (use --force to overwrite)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
