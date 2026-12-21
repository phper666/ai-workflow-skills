#!/usr/bin/env python3
"""staging bugfix patch.x 版本计算/本地 tag 脚本（stdlib only）。

用法：
  python3 patch_version.py next --base v1.2.3 [--style dash|plus] [--repo .]
      [--existing-tag TAG ...] [--create-tag --confirm]
退出码：0 成功；1 冲突/校验失败；2 用法/环境错误。
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

BASE_RE = re.compile(r"^(v?)(\d+\.\d+\.\d+)(?:[\-+]patch\.\d+)?$")


def parse_base(raw: str) -> tuple[str, str]:
    match = BASE_RE.match(raw.strip())
    if not match:
        raise ValueError(f"base 版本格式不合法: {raw!r}（示例 v1.2.3 或 1.2.3）")
    return match.group(1), match.group(2)


def patch_pattern(core: str):
    return re.compile(rf"^v?{re.escape(core)}[\-+]patch\.(\d+)$")


def git_tags(repo: Path) -> list[str]:
    proc = subprocess.run(
        ["git", "-C", str(repo), "tag", "--list"],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return []
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def compute_next(
    base: str,
    *,
    style: str = "dash",
    existing_tags: list[str] | None = None,
    repo: Path | None = None,
) -> dict:
    prefix, core = parse_base(base)
    tags = list(existing_tags or [])
    if repo is not None:
        tags.extend(git_tags(repo))
    pattern = patch_pattern(core)
    nums = []
    for tag in tags:
        match = pattern.match(tag)
        if match:
            nums.append(int(match.group(1)))
    next_num = (max(nums) + 1) if nums else 1
    sep = "-" if style == "dash" else "+"
    next_tag = f"{prefix}{core}{sep}patch.{next_num}"
    return {
        "ok": True,
        "base": f"{prefix}{core}",
        "style": style,
        "previous_patch": max(nums) if nums else 0,
        "patch": next_num,
        "next": next_tag,
        "tags_scanned": len(tags),
    }


def create_tag(repo: Path, tag: str) -> dict:
    exists = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "-q", "--verify", f"refs/tags/{tag}"],
        capture_output=True,
        text=True,
    )
    if exists.returncode == 0:
        raise RuntimeError(f"tag 已存在，禁止覆盖: {tag}")
    proc = subprocess.run(
        ["git", "-C", str(repo), "tag", tag],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or "git tag 失败")
    check = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "-q", "--verify", f"refs/tags/{tag}"],
        capture_output=True,
        text=True,
    )
    return {"tag_created": check.returncode == 0, "tag": tag}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("next", help="计算下一个 version+patch.x（可选创建本地 tag）")
    p.add_argument("--base", required=True, help="staging 基线版本，如 v1.2.3")
    p.add_argument("--style", choices=("dash", "plus"), default="dash")
    p.add_argument("--repo", default=".", help="git 仓库（扫描已有 tag / 创建 tag）")
    p.add_argument("--existing-tag", action="append", default=[], help="额外已有 tag（可重复）")
    p.add_argument("--create-tag", action="store_true", help="在 repo 创建本地 git tag")
    p.add_argument("--confirm", action="store_true", help="确认创建 tag（必须）")
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    if args.create_tag and not args.confirm:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": "CONFIRM_REQUIRED",
                    "message": "创建 git tag 需要显式 --confirm；脚本不会 push/发版。",
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1
    try:
        result = compute_next(
            args.base,
            style=args.style,
            existing_tags=args.existing_tag,
            repo=repo if (repo / ".git").exists() else None,
        )
        if args.create_tag:
            if not (repo / ".git").exists():
                raise RuntimeError(f"不是 git 仓库，无法创建 tag: {repo}")
            # 重新校验 tag 不冲突（防止 race）
            tags = git_tags(repo)
            if result["next"] in tags:
                raise RuntimeError(f"tag 已存在，禁止覆盖: {result['next']}")
            result.update(create_tag(repo, result["next"]))
            result["pushed"] = False
            result["deployed"] = False
    except (ValueError, RuntimeError) as exc:
        print(
            json.dumps({"ok": False, "error": "PATCH_VERSION_ERROR", "message": str(exc)}, ensure_ascii=False, indent=2)
        )
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
