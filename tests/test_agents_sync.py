#!/usr/bin/env python3
"""仓库内置 scripts/agents-sync 的隔离 HOME 冒烟测试。"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
AGENTS_SYNC = REPO_ROOT / "scripts" / "agents-sync"


class BundledAgentsSyncTests(unittest.TestCase):
    def setUp(self) -> None:
        self.home = Path(tempfile.mkdtemp(prefix="agents-sync-home-"))
        self.addCleanup(lambda: shutil.rmtree(self.home, ignore_errors=True))
        self.env = os.environ.copy()
        self.env["HOME"] = str(self.home)
        self.env["SKILLS_SYNC_NO_BOOTSTRAP"] = "1"
        canonical_skill = self.home / ".agents/skills/demo"
        canonical_skill.mkdir(parents=True)
        (canonical_skill / "SKILL.md").write_text(
            "---\nname: demo\n---\n", encoding="utf-8"
        )
        (self.home / ".agents/AGENTS.md").write_text(
            "# global rules\n", encoding="utf-8"
        )
        (self.home / ".config/opencode").mkdir(parents=True)
        (self.home / ".pi/agent").mkdir(parents=True)
        (self.home / ".claude").mkdir(parents=True)
        (self.home / ".cursor").mkdir(parents=True)
        (self.home / ".qwen").mkdir(parents=True)

    def run_sync(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(AGENTS_SYNC), *args],
            cwd=REPO_ROOT,
            env=self.env,
            text=True,
            capture_output=True,
        )

    def test_bundled_agents_sync_fix_mirrors_and_links_pi(self) -> None:
        self.assertTrue(AGENTS_SYNC.is_file() and os.access(AGENTS_SYNC, os.X_OK))
        for _ in range(2):
            proc = self.run_sync("--fix")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        canonical_skill = self.home / ".agents/skills/demo"
        canonical_agents = self.home / ".agents/AGENTS.md"
        for target in (
            self.home / ".config/opencode/skills/demo",
            self.home / ".claude/skills/demo",
            self.home / ".cursor/skills/demo",
        ):
            self.assertTrue(target.is_symlink(), target)
            self.assertEqual(target.resolve(), canonical_skill.resolve())
        for target in (
            self.home / ".config/opencode/AGENTS.md",
            self.home / ".pi/agent/AGENTS.md",
            self.home / ".claude/CLAUDE.md",
            self.home / ".qwen/QWEN.md",
        ):
            self.assertTrue(target.is_symlink(), target)
            self.assertEqual(target.resolve(), canonical_agents.resolve())
        self.assertFalse(
            (self.home / ".pi/agent/skills").exists(),
            "Pi 使用 canonical，不建 skills mirror",
        )
        self.assertFalse(
            (self.home / ".gemini").exists(), "不存在的 agent 宿主目录不应被创建"
        )

    def test_bundled_agents_sync_help(self) -> None:
        proc = self.run_sync("--help")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Usage:", proc.stdout)


if __name__ == "__main__":
    unittest.main()
