#!/usr/bin/env python3
"""安装 ticket 强关联 git hooks（commit-msg + pre-commit）。

用法：
  python3 scripts/install_ticket_hooks.py --repo <code-repo> [--docs-repo <docs-repo>] [--force] [--json]
"""

from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path

MARKER = "# team-workflow:ticket-hooks"
CHECKER = Path(__file__).resolve().parent / "commit_ticket_check.py"


def _hooks_dir(repo: Path) -> Path:
    proc = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--git-path", "hooks"],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise SystemExit(f"not a git repo or git failed: {proc.stderr.strip()}")
    path = Path(proc.stdout.strip())
    return path if path.is_absolute() else (repo / path).resolve()


def _hook_text(kind: str, repo: Path, docs_repo: str, python: str) -> str:
    base = f"{shlex.quote(python)} {shlex.quote(str(CHECKER))} --repo {shlex.quote(str(repo))}"
    if docs_repo:
        base += (
            f" --docs-repo {shlex.quote(str(Path(docs_repo).expanduser().resolve()))}"
        )
    if kind == "commit-msg":
        return f"""#!/bin/sh
{MARKER} generated; edit by reinstalling scripts/install_ticket_hooks.py
exec {base} --commit-msg-file "$1"
"""
    return f"""#!/bin/sh
{MARKER} generated; edit by reinstalling scripts/install_ticket_hooks.py
exec {base} --check-mapping
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".", help="代码仓目录")
    parser.add_argument(
        "--docs-repo",
        default="",
        help="文档仓根目录（可选；默认由 .workflow/local-docs.json/AIWF_DOCS_REPO）",
    )
    parser.add_argument(
        "--python", default=sys.executable, help="hook 调用的 Python（默认当前解释器）"
    )
    parser.add_argument(
        "--force", action="store_true", help="覆盖非本工具安装的同名 hook"
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    repo = Path(args.repo).expanduser().resolve()
    if not repo.is_dir():
        print(
            json.dumps(
                {"ok": False, "error": "REPO_NOT_FOUND", "message": str(repo)},
                ensure_ascii=False,
            )
        )
        return 2
    hooks_dir = _hooks_dir(repo)
    hooks_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    errors: list[str] = []
    for kind in ("commit-msg", "pre-commit"):
        target = hooks_dir / kind
        if target.exists() and not args.force:
            try:
                existing = target.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                existing = ""
            if MARKER not in existing:
                errors.append(f"{target} 已存在且非本工具生成；确认后加 --force 覆盖")
                continue
        target.write_text(
            _hook_text(kind, repo, args.docs_repo, args.python), encoding="utf-8"
        )
        target.chmod(0o755)
        written.append(str(target))
    payload = {"ok": not errors, "repo": str(repo), "hooks": written, "errors": errors}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for item in written:
            print(f"installed {item}")
        for item in errors:
            print(f"ERROR: {item}", file=sys.stderr)
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
