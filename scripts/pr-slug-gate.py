#!/usr/bin/env python3
"""PR 合并 gate：检测新需求 slug 是否与 base 已有共识冲突。

从 base 的 `docs/` 树提取已有共识需求 slug；从 `base...head` 新增/重命名文档提取
需求 slug；若新增共识文档使用了 base 已有 slug（不同共识文件名）→ 冲突，建议
`<slug>b`（需在合并前同步改引用）。

用法：python3 scripts/pr-slug-gate.py [--repo .] [--base main] [--head HEAD]
退出码：0 无冲突；1 有冲突；2 用法/git 错误。
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

from workflow_config import ConfigError, resolve_scope

SLUG_PATTERNS = [
    re.compile(r"^共识-([^-]+)-(.+)\.md$"),
    re.compile(r"^(.+)-([^-]+)-api-contract\.md$"),
    re.compile(r"^(.+)-([^-]+)-design\.md$"),
    re.compile(r"^(.+)-([^-]+)-record\.md$"),
    re.compile(r"^.+?-([^-]+)-lesson\.md$"),
]


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-c", "core.quotepath=false", "-C", str(repo), *args],
        capture_output=True,
        text=True,
    )


def extract_slug(path: str) -> str | None:
    name = Path(path).name
    for pattern in SLUG_PATTERNS:
        match = pattern.match(name)
        if match:
            return match.group(2) if pattern.groups >= 2 else match.group(1)
    return None


def is_consensus(path: str) -> bool:
    return Path(path).name.startswith("共识-")


def run_gate(repo: Path, base: str, head: str, docs_prefix: str = "docs") -> dict:
    base_tree = git(repo, "ls-tree", "-r", "--name-only", base, "--", docs_prefix)
    if base_tree.returncode != 0:
        raise RuntimeError(base_tree.stderr.strip() or f"invalid base ref: {base}")
    base_docs = [line for line in base_tree.stdout.splitlines() if line.strip()]

    base_slugs: dict[str, list[str]] = {}
    for path in base_docs:
        if not is_consensus(path):
            continue
        slug = extract_slug(path)
        if slug:
            base_slugs.setdefault(slug, []).append(path)

    diff = git(
        repo,
        "diff",
        "--name-only",
        "--diff-filter=AR",
        f"{base}...{head}",
        "--",
        docs_prefix,
    )
    if diff.returncode != 0:
        raise RuntimeError(diff.stderr.strip() or f"invalid head ref: {head}")
    changed_docs = [line for line in diff.stdout.splitlines() if line.strip()]

    conflicts: list[dict] = []
    checked: dict[str, str] = {}
    for path in sorted(changed_docs):
        slug = extract_slug(path)
        if not slug:
            continue
        checked[path] = slug
        if not is_consensus(path):
            continue
        existing = base_slugs.get(slug, [])
        if existing and path not in existing:
            conflicts.append(
                {
                    "path": path,
                    "slug": slug,
                    "existing": existing,
                    "reason": f"需求标识 {slug!r} 已被 base 共识占用",
                    "suggestion": f"{slug}b",
                }
            )
    return {
        "ok": not conflicts,
        "repo": str(repo),
        "base": base,
        "head": head,
        "checked_slugs": checked,
        "base_slugs": base_slugs,
        "conflicts": conflicts,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--scope", help="方案 A 多业务文档仓的业务标识/别名")
    parser.add_argument("--base", default="main")
    parser.add_argument("--head", default="HEAD")
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        print(
            json.dumps(
                {"ok": False, "error": f"repo not found: {repo}"},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2
    try:
        if args.scope or (repo / "workflow.config.json").is_file():
            docs_root, _ = resolve_scope(repo, args.scope)
            rel = docs_root.relative_to(repo).as_posix()
            docs_prefix = "docs" if rel == "." else f"{rel}/docs"
        else:
            docs_prefix = "docs"
        result = run_gate(repo, args.base, args.head, docs_prefix)
        result["docs_prefix"] = docs_prefix
    except ConfigError as exc:
        print(
            json.dumps(
                {"ok": False, "error": exc.code, "message": exc.message},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2
    except RuntimeError as exc:
        print(
            json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2)
        )
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
