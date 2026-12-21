#!/usr/bin/env python3
"""工作流跨产物一致性校验（确定性，stdlib only）。

检查：
- WF-1 共识规则 → 规则索引覆盖 + 版本一致
- WF-2 共识版本 == 模块变更摘要最新版本
- WF-3 契约 / QA 中对共识文档的版本引用 == 当前共识版本
- WF-4 Q-item 状态与回答/复核/回写评论双证一致
- WF-5 影响清单无「待复核 / 待指派」残留

用法：python3 scripts/validate-workflow-consistency.py [--repo .]
退出码：0 通过；1 有 violations；JSON 输出到 stdout。
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from workflow_config import ConfigError, resolve_scope

RULE_ID_RE = re.compile(r"CON-R-[A-Za-z0-9][A-Za-z0-9_-]*-\d{3}")
VERSION_RE = re.compile(r"\bv?(\d+\.\d+)\b")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def parse_consensus(path: Path) -> dict:
    text = read_text(path)
    version_match = re.search(r"(?m)^>\s*版本：\s*v?(\d+\.\d+)", text)
    version = version_match.group(1) if version_match else ""
    sec8 = re.search(r"(?ms)^##\s+8\.\s*[^\n]*\n(.*?)(?=^##\s+\d+\.|\Z)", text)
    section_text = sec8.group(1) if sec8 else ""
    rules = re.findall(
        r"(?m)^\|\s*`?(CON-R-[A-Za-z0-9][A-Za-z0-9_-]*-\d{3})`?\s*\|",
        section_text,
    )
    name_match = re.match(r"^共识-([^-]+)-(.+)\.md$", path.name)
    module = name_match.group(1) if name_match else ""
    req = name_match.group(2) if name_match else ""
    return {
        "path": path,
        "module": module,
        "req": req,
        "version": version,
        "rules": sorted(set(rules)),
    }


def parse_rule_index(path: Path) -> dict[str, set[str]]:
    versions: dict[str, set[str]] = {}
    for line in read_text(path).splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4:
            continue
        rid = cells[0].strip("` ")
        if not RULE_ID_RE.fullmatch(rid):
            continue
        versions.setdefault(rid, set())
        for match in VERSION_RE.finditer(line):
            versions[rid].add(match.group(1))
    return versions


def latest_module_change_version(path: Path) -> str | None:
    if not path.is_file():
        return None
    match = re.search(r"(?m)^##\s+\d{4}-\d{2}-\d{2}\s+v(\d+\.\d+)\b", read_text(path))
    return match.group(1) if match else None


def field_value(lines: list[str], name: str) -> str:
    for index, line in enumerate(lines):
        if line.startswith(f"- {name}：") or line.startswith(f"- {name}:"):
            value = line.split("：", 1)[-1] if "：" in line else line.split(":", 1)[-1]
            parts = [value.strip()]
            cursor = index + 1
            while cursor < len(lines) and not lines[cursor].startswith("- "):
                if lines[cursor].strip():
                    parts.append(lines[cursor].strip())
                cursor += 1
            return "\n".join(p for p in parts if p)
    return ""


def run_checks(repo: Path) -> dict:
    def add(check_id: str, name: str, violations: list[str]) -> None:
        checks.append(
            {
                "id": check_id,
                "name": name,
                "pass": not violations,
                "violations": violations,
            }
        )

    checks: list[dict] = []
    consensus_dir = repo / "docs/spec"
    consensus_docs = [
        parse_consensus(p) for p in sorted(consensus_dir.glob("共识-*.md"))
    ]
    by_key = {(doc["module"], doc["req"]): doc for doc in consensus_docs}

    # WF-1 rule index
    wf1: list[str] = []
    index_path = repo / "docs/spec/规则索引.md"
    if consensus_docs and any(doc["rules"] for doc in consensus_docs):
        if not index_path.is_file():
            wf1.append("规则索引缺失: docs/spec/规则索引.md")
            rule_index: dict[str, set[str]] = {}
        else:
            rule_index = parse_rule_index(index_path)
        for doc in consensus_docs:
            for rid in doc["rules"]:
                if rid not in rule_index:
                    wf1.append(f"{doc['path'].name}: 规则 {rid} 未登记在规则索引")
                    continue
                versions = rule_index[rid]
                if doc["version"] and versions and doc["version"] not in versions:
                    wf1.append(
                        f"规则索引 {rid} 版本 {sorted(versions)} != 共识 {doc['path'].name} v{doc['version']}"
                    )
    add("WF-1", "共识规则 = 规则索引（覆盖 + 版本）", wf1)

    # WF-2 change summary latest version
    wf2: list[str] = []
    for doc in consensus_docs:
        if not doc["module"] or not doc["version"]:
            continue
        summary_path = repo / f"docs/spec/变更摘要-{doc['module']}.md"
        latest = latest_module_change_version(summary_path)
        if latest is not None and latest != doc["version"]:
            wf2.append(
                f"变更摘要-{doc['module']}.md 最新版本 v{latest} != 共识 {doc['path'].name} v{doc['version']}"
            )
    add("WF-2", "共识版本 = 模块变更摘要最新版本", wf2)

    # WF-3 contract / QA consensus version refs
    wf3: list[str] = []
    reference_files = sorted((repo / "docs/api").glob("*-api-contract.md")) + sorted(
        (repo / "docs/qa").glob("*-test-cases.md")
    )
    for doc in consensus_docs:
        if not doc["version"]:
            continue
        filename = f"共识-{doc['module']}-{doc['req']}.md"
        for ref in reference_files:
            lines = read_text(ref).splitlines()
            for lineno, line in enumerate(lines, 1):
                if filename not in line:
                    continue
                for match in VERSION_RE.finditer(line):
                    if match.group(1) != doc["version"]:
                        wf3.append(
                            f"{ref.relative_to(repo)}:{lineno} 引用 {filename} v{match.group(1)} != 当前 v{doc['version']}"
                        )
    add("WF-3", "契约 / QA 共识版本引用一致", wf3)

    # WF-4 Q-item dual evidence
    wf4: list[str] = []
    qdir = repo / "docs/spec/q-items"
    if qdir.is_dir():
        for path in sorted(qdir.glob("Q-*.md")):
            lines = read_text(path).splitlines()
            text = "\n".join(lines)
            status = field_value(lines, "状态").strip()
            qid = field_value(lines, "编号").strip() or path.stem
            if not status:
                wf4.append(f"{path.name}: 缺少状态字段")
                continue
            if status in {"answered", "pending_review", "closed"}:
                if not field_value(lines, "回答").strip() or "【回答】" not in text:
                    wf4.append(
                        f"{path.name}: {qid} 状态 {status} 需要回答字段与【回答】评论"
                    )
            if status in {"pending_review", "closed"} and "【复核】" not in text:
                wf4.append(f"{path.name}: {qid} 状态 {status} 需要【复核】评论")
            if status == "closed" and "【回写确认】" not in text:
                wf4.append(f"{path.name}: {qid} 状态 closed 需要【回写确认】评论")
    add("WF-4", "Q-item 状态 / 评论双证一致", wf4)

    # WF-5 impact lists no pending rows
    wf5: list[str] = []
    for path in sorted((repo / "docs/spec").glob("影响清单-*.md")):
        for lineno, line in enumerate(read_text(path).splitlines(), 1):
            if not line.strip().startswith("|"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 6 or not cells[0].startswith("`"):
                continue
            if "待复核" in cells[5] or "待指派" in cells[4]:
                wf5.append(
                    f"{path.relative_to(repo)}:{lineno} 影响清单仍有待复核/待指派: {cells[0]}"
                )
    add("WF-5", "影响清单已复核（无待复核/待指派）", wf5)

    # WF-6 requirement bundle completeness: every consensus requirement has contract/QA/design docs
    wf6: list[str] = []
    package_groups = [
        ("契约", sorted((repo / "docs/api").glob("*-api-contract.md"))),
        ("QA 验收", sorted((repo / "docs/qa").glob("*-test-cases.md"))),
        ("Design Review", sorted((repo / "docs/design").glob("*-design.md"))),
    ]
    for doc in consensus_docs:
        filename = f"共识-{doc['module']}-{doc['req']}.md"
        rule_prefix = f"CON-R-{doc['req']}-"
        for label, paths in package_groups:
            matched = False
            for path in paths:
                content = read_text(path)
                if filename in content or rule_prefix in content:
                    matched = True
                    break
            if not matched:
                wf6.append(
                    f"需求包 {doc['module']}/{doc['req']} 缺少{label}文档（未找到引用 {filename} 或 {rule_prefix} 的文档）"
                )
    add("WF-6", "需求包完整性（共识 + 契约 + QA 验收 + Design Review）", wf6)

    violations = [f"{c['id']}: {v}" for c in checks for v in c["violations"]]
    return {
        "ok": not violations,
        "repo": str(repo),
        "consensus_checked": len(consensus_docs),
        "checks": checks,
        "violations": violations,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--scope", help="方案 A 多业务文档仓的业务标识/别名")
    args = parser.parse_args(argv)
    base_repo = Path(args.repo).resolve()
    try:
        repo, business = resolve_scope(base_repo, args.scope)
    except ConfigError as exc:
        print(
            json.dumps(
                {"ok": False, "error": exc.code, "message": exc.message},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2
    result = run_checks(repo)
    result["base_repo"] = str(base_repo)
    result["scope"] = args.scope or business.get("business_id")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
