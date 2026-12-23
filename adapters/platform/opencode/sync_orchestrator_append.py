#!/usr/bin/env python3
"""Sync opencode + slim orchestrator append template (idempotent).

Rules:
- Skip when opencode + oh-my-opencode-slim is not detected.
- Missing target: install template copy.
- Existing target with managed marker or legacy template heading: ignore.
- Existing target without template content: backup then append marked template block.
- --uninstall: remove only the managed block (delete file if empty).
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
import time
from pathlib import Path

BEGIN_RE = re.compile(
    r"<!--\s*team-workflow:orchestrator-append:begin(?:\s+v\d+)?\s*-->"
)
END_RE = re.compile(
    r"<!--\s*team-workflow:orchestrator-append:end(?:\s+v\d+)?\s*-->"
)
BLOCK_RE = re.compile(
    r"\n?<!--\s*team-workflow:orchestrator-append:begin(?:\s+v\d+)?\s*-->"
    r"[\s\S]*?<!--\s*team-workflow:orchestrator-append:end(?:\s+v\d+)?\s*-->\n?",
    re.S,
)
TEMPLATE_SIGNATURE = "## OpenCode + slim 调度增强"


def default_source() -> Path:
    return Path(__file__).resolve().parent / "orchestrator-append.md"


def config_dir() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg).expanduser() if xdg else Path.home() / ".config"
    return base / "opencode"


def slim_installed(opencode_dir: Path) -> bool:
    if (opencode_dir / "oh-my-opencode-slim").is_dir():
        return True
    if (opencode_dir / "node_modules" / "oh-my-opencode-slim").exists():
        return True
    for name in ("opencode.json", "opencode.jsonc"):
        p = opencode_dir / name
        if p.is_file():
            try:
                if "oh-my-opencode-slim" in p.read_text(encoding="utf-8", errors="ignore"):
                    return True
            except OSError:
                pass
    return False


def backup(path: Path) -> Path:
    stamp = time.strftime("%Y%m%d-%H%M%S")
    candidate = path.with_name(f"{path.name}.bak.{stamp}")
    n = 1
    while candidate.exists():
        candidate = path.with_name(f"{path.name}.bak.{stamp}-{n}")
        n += 1
    shutil.copy2(path, candidate)
    return candidate


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=None, help="override orchestrator-append.md source")
    parser.add_argument("--uninstall", action="store_true")
    args = parser.parse_args()

    source = Path(args.source).expanduser() if args.source else default_source()
    if not source.is_file():
        print(f"缺少 opencode+slim append 模板：{source}", file=sys.stderr)
        return 2

    opencode_dir = config_dir()
    target = opencode_dir / "oh-my-opencode-slim" / "orchestrator_append.md"

    if args.uninstall:
        if not target.is_file():
            print("未安装 orchestrator_append.md，跳过卸载")
            return 0
        existing = target.read_text(encoding="utf-8")
        if not BEGIN_RE.search(existing):
            print(f"现有 orchestrator_append.md 无托管标记，保留：{target}")
            return 0
        bak = backup(target)
        cleaned = BLOCK_RE.sub("\n", existing)
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip("\n")
        if cleaned:
            target.write_text(cleaned + "\n", encoding="utf-8")
            print(f"已移除 orchestrator-append 托管块（保留自定义内容，备份：{bak}）：{target}")
        else:
            target.unlink()
            print(f"已移除空 orchestrator_append.md（备份：{bak}）：{target}")
        return 0

    if not slim_installed(opencode_dir):
        print("未检测到 opencode+slim（oh-my-opencode-slim），跳过 orchestrator_append 同步")
        return 0

    template = source.read_text(encoding="utf-8")
    if not BEGIN_RE.search(template) or not END_RE.search(template):
        print(f"模板缺少托管标记（team-workflow:orchestrator-append:begin/end）：{source}", file=sys.stderr)
        return 2
    template_out = template if template.endswith("\n") else template + "\n"

    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        target.write_text(template_out, encoding="utf-8")
        print(f"已安装 orchestrator_append.md：{target}")
        return 0

    existing = target.read_text(encoding="utf-8")
    if BEGIN_RE.search(existing) or TEMPLATE_SIGNATURE in existing:
        print(f"已存在 orchestrator-append 模板内容，跳过（保留现有）：{target}")
        return 0

    bak = backup(target)
    combined = existing
    if combined and not combined.endswith("\n"):
        combined += "\n"
    if combined and not combined.endswith("\n\n"):
        combined += "\n"
    combined += template_out.strip("\n") + "\n"
    target.write_text(combined, encoding="utf-8")
    print(f"已向现有 orchestrator_append.md 追加模板块（备份：{bak}）：{target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
