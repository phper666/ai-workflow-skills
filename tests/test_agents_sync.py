#!/usr/bin/env python3
"""仓库内置 scripts/agents-sync 的隔离 HOME 冒烟测试。"""

from __future__ import annotations

import json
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
        (self.home / ".workbuddy").mkdir(parents=True)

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
            self.home / ".workbuddy/skills/demo",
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
        self.assertFalse(
            (self.home / ".workbuddy/AGENTS.md").exists(),
            "WorkBuddy 桌面端不读全局 AGENTS.md，不应创建该入口",
        )

    def test_bundled_agents_sync_respects_local_skip_config(self) -> None:
        names = {"local-skill-a", "local-skill-b"}
        opencode_skills = self.home / ".config/opencode/skills"
        for name in names:
            d = opencode_skills / name
            d.mkdir(parents=True)
            (d / "SKILL.md").write_text(f"---\nname: {name}\n---\n", encoding="utf-8")
        skip_config = self.home / ".agents/agents-sync-skip.json"
        skip_config.write_text(
            json.dumps({".config/opencode": ["local-skill-*"]}), encoding="utf-8"
        )
        fixed = self.run_sync("--fix")
        self.assertEqual(fixed.returncode, 0, fixed.stdout + fixed.stderr)
        report = self.run_sync()
        self.assertEqual(report.returncode, 0, report.stdout + report.stderr)
        for name in names:
            mirror = opencode_skills / name
            self.assertFalse(mirror.is_symlink(), mirror)
            self.assertTrue((mirror / "SKILL.md").is_file(), mirror)
            self.assertFalse((self.home / ".agents/skills" / name).exists(), name)
        self.assertIn("local_skip=1", fixed.stdout)

    def test_bundled_agents_sync_warns_on_invalid_local_skip_config(self) -> None:
        skip_config = self.home / ".agents/agents-sync-skip.json"
        skip_config.write_text("{broken", encoding="utf-8")
        proc = self.run_sync("--fix")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("warn: ignoring invalid local skip config", proc.stderr)

    def test_bundled_agents_sync_help(self) -> None:
        proc = self.run_sync("--help")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Usage:", proc.stdout)


if __name__ == "__main__":
    unittest.main()
