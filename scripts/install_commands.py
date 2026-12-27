#!/usr/bin/env python3
"""按平台 manifest 安装/卸载团队流程自定义命令（/team-flow-join）。

读取 `platforms/<platform>/manifest.yml` 的 `commands_dir`（缺省跳过）与
`commands_format`，把 `adapters/commands/*.md` 渲染成平台可用格式：

- markdown：软链源文件（带 YAML frontmatter description，支持 $ARGUMENTS）
- markdown-plain：去掉 frontmatter 的纯 Markdown（参数由用户消息附带）
- continue：Continue 可调用 prompt（frontmatter name/description/invokable）
- toml：Gemini CLI 自定义命令（description + prompt，参数 {{args}}）
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

MARKER_MD = "<!-- team-workflow:command:generated -->"
MARKER_TOML = "# team-workflow:command:generated"
SOURCE_REL = Path("adapters/commands")


def manifest_values(repo_root: Path, platform: str) -> dict[str, str]:
    path = repo_root / "platforms" / platform / "manifest.yml"
    if not path.is_file():
        return {}
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([a-z_]+):\s*(.*)$", line)
        if not m:
            continue
        values[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return values


def load_source(repo_root: Path) -> tuple[str, str, Path]:
    src = repo_root / SOURCE_REL / "team-flow-join.md"
    text = src.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        raise SystemExit(f"命令源文件缺 frontmatter：{src}")
    front, body = m.group(1), m.group(2)
    description = ""
    for line in front.splitlines():
        if line.startswith("description:"):
            description = line.split(":", 1)[1].strip().strip('"').strip("'")
            break
    return description, body.strip() + "\n", src


def render(format_name: str, description: str, body: str) -> tuple[str, str]:
    if format_name == "markdown-plain":
        plain = body.replace(
            "$ARGUMENTS", "（用户在本命令后附带的文本；若为空则逐项询问）"
        )
        return (
            "team-flow-join.md",
            f"{MARKER_MD}\n# /team-flow-join — 加入团队研发流程\n\n{plain}",
        )
    if format_name == "continue":
        return (
            "team-flow-join.md",
            "---\n"
            "name: team-flow-join\n"
            f"description: {description}\n"
            "invokable: true\n"
            "---\n"
            f"{MARKER_MD}\n{body}",
        )
    if format_name == "toml":
        escaped_desc = description.replace("\\", "\\\\").replace('"', '\\"')
        prompt = body.replace("$ARGUMENTS", "{{args}}")
        return (
            "team-flow-join.toml",
            f"{MARKER_TOML}\n"
            f'description = "{escaped_desc}"\n'
            "prompt = '''\n"
            f"{prompt}"
            "'''\n",
        )
    raise SystemExit(f"不支持的 commands_format：{format_name}")


def target_path(commands_dir: Path, format_name: str) -> Path:
    name = "team-flow-join.toml" if format_name == "toml" else "team-flow-join.md"
    return commands_dir / name


def is_repo_owned_symlink(path: Path, repo_root: Path) -> bool:
    if not path.is_symlink():
        return False
    try:
        resolved = path.resolve()
        resolved.relative_to(repo_root.resolve())
        return True
    except (OSError, ValueError):
        return False


def install(repo_root: Path, platform: str) -> int:
    values = manifest_values(repo_root, platform)
    commands_dir_raw = values.get("commands_dir", "")
    if not commands_dir_raw:
        return 0
    format_name = values.get("commands_format", "markdown") or "markdown"
    commands_dir = Path(commands_dir_raw).expanduser()
    description, body, src = load_source(repo_root)
    commands_dir.mkdir(parents=True, exist_ok=True)

    if format_name == "markdown":
        target = target_path(commands_dir, format_name)
        if target.exists() and not target.is_symlink():
            print(f"   ⚠️ 已有同名命令文件（未覆盖）：{target}", file=sys.stderr)
            return 0
        if target.is_symlink():
            if not is_repo_owned_symlink(target, repo_root):
                print(f"   ⚠️ 已有同名命令链接指向别处（未覆盖）：{target}", file=sys.stderr)
                return 0
        target.unlink(missing_ok=True)
        target.symlink_to(src)
        print(f"   已链接命令 /team-flow-join -> {target}")
        return 0

    name, content = render(format_name, description, body)
    target = commands_dir / name
    marker = MARKER_TOML if format_name == "toml" else MARKER_MD
    if target.is_symlink():
        if not is_repo_owned_symlink(target, repo_root):
            print(f"   ⚠️ 已有同名命令链接指向别处（未覆盖）：{target}", file=sys.stderr)
            return 0
        target.unlink()
    elif target.exists():
        existing = target.read_text(encoding="utf-8", errors="ignore")
        if marker not in existing:
            print(f"   ⚠️ 已有同名命令文件（未覆盖）：{target}", file=sys.stderr)
            return 0
    target.write_text(content, encoding="utf-8")
    print(f"   已写入命令 /team-flow-join -> {target}")
    return 0


def uninstall(repo_root: Path, platform: str) -> int:
    values = manifest_values(repo_root, platform)
    commands_dir_raw = values.get("commands_dir", "")
    if not commands_dir_raw:
        return 0
    format_name = values.get("commands_format", "markdown") or "markdown"
    commands_dir = Path(commands_dir_raw).expanduser()
    if not commands_dir.is_dir():
        return 0
    target = target_path(commands_dir, format_name)
    if target.is_symlink():
        if is_repo_owned_symlink(target, repo_root):
            target.unlink(missing_ok=True)
        return 0
    if target.is_file():
        marker = MARKER_TOML if format_name == "toml" else MARKER_MD
        try:
            text = target.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return 0
        if marker in text:
            target.unlink(missing_ok=True)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", required=True)
    parser.add_argument("--platform", required=True)
    parser.add_argument("--uninstall", action="store_true")
    args = parser.parse_args(argv)
    repo_root = Path(args.repo_root).resolve()
    if args.uninstall:
        return uninstall(repo_root, args.platform)
    return install(repo_root, args.platform)


if __name__ == "__main__":
    raise SystemExit(main())
