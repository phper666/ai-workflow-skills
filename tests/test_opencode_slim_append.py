#!/usr/bin/env python3
"""OpenCode + slim orchestrator_append auto-sync behavior tests."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
INSTALL = REPO_ROOT / "install.sh"
HELPER = REPO_ROOT / "adapters/platform/opencode/sync_orchestrator_append.py"
SOURCE = REPO_ROOT / "adapters/platform/opencode/orchestrator-append.md"
BEGIN = "<!-- team-workflow:orchestrator-append:begin v1 -->"
END = "<!-- team-workflow:orchestrator-append:end v1 -->"


class OpenCodeSlimAppendSyncTests(unittest.TestCase):
    def setUp(self) -> None:
        self.home = Path(tempfile.mkdtemp(prefix="slim-append-home-"))
        self.addCleanup(lambda: shutil.rmtree(self.home, ignore_errors=True))
        self.env = os.environ.copy()
        self.env["HOME"] = str(self.home)
        self.env["AGENTS_SYNC_BIN"] = "none"
        for key in ("XDG_CONFIG_HOME", "SKILLS_DIR", "AGENTS_FILE", "AGENTS_SKILLS_DIR"):
            self.env.pop(key, None)
        self.opencode_dir = self.home / ".config/opencode"
        self.slim_dir = self.opencode_dir / "oh-my-opencode-slim"
        self.target = self.slim_dir / "orchestrator_append.md"
        self.source_text = SOURCE.read_text(encoding="utf-8")

    def run_install(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["bash", str(INSTALL), "--platform", "opencode", *args],
            cwd=REPO_ROOT,
            env=self.env,
            capture_output=True,
            text=True,
        )

    def test_skips_when_slim_not_detected(self) -> None:
        proc = self.run_install()
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertFalse(self.target.exists())
        self.assertIn("未检测到 opencode+slim", proc.stdout)

    def test_installs_missing_append_and_is_idempotent(self) -> None:
        self.slim_dir.mkdir(parents=True)
        proc = self.run_install()
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertTrue(self.target.is_file())
        text = self.target.read_text(encoding="utf-8")
        self.assertEqual(text, self.source_text)
        self.assertEqual(text.count(BEGIN), 1)
        self.assertIn(END, text)

        proc2 = self.run_install()
        self.assertEqual(proc2.returncode, 0, proc2.stderr + proc2.stdout)
        self.assertEqual(self.target.read_text(encoding="utf-8"), text)
        self.assertEqual(text.count(BEGIN), 1)
        self.assertIn("已存在 orchestrator-append 模板内容", proc2.stdout)

    def test_appends_to_existing_file_without_template_and_backups(self) -> None:
        self.slim_dir.mkdir(parents=True)
        self.target.write_text("用户自定义 append 内容\n", encoding="utf-8")
        proc = self.run_install()
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        text = self.target.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("用户自定义 append 内容\n"))
        self.assertIn(BEGIN, text)
        self.assertIn(END, text)
        self.assertEqual(text.count(BEGIN), 1)
        self.assertEqual(text.count(END), 1)
        backups = list(self.slim_dir.glob("orchestrator_append.md.bak.*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(encoding="utf-8"), "用户自定义 append 内容\n")

        # Existing template content (even legacy unmarked) must be ignored.
        target_text = self.target.read_text(encoding="utf-8")
        self.slim_dir.joinpath("orchestrator_append.md").write_text(
            "## OpenCode + slim 调度增强（可选）\n已有模板内容\n", encoding="utf-8"
        )
        proc2 = self.run_install()
        self.assertEqual(proc2.returncode, 0, proc2.stderr + proc2.stdout)
        self.assertEqual(
            self.target.read_text(encoding="utf-8"),
            "## OpenCode + slim 调度增强（可选）\n已有模板内容\n",
        )
        self.assertIn("已存在 orchestrator-append 模板内容", proc2.stdout)

    def test_detects_slim_from_opencode_config_and_uninstall_removes_block(self) -> None:
        self.opencode_dir.mkdir(parents=True)
        (self.opencode_dir / "opencode.jsonc").write_text(
            '{"plugins":["oh-my-opencode-slim@3.0.9"]}\n', encoding="utf-8"
        )
        proc = self.run_install()
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertTrue(self.target.is_file())

        proc2 = self.run_install("--uninstall")
        self.assertEqual(proc2.returncode, 0, proc2.stderr + proc2.stdout)
        self.assertFalse(self.target.exists())


class OpenCodeSlimAppendHelperTests(unittest.TestCase):
    def test_helper_default_source_and_markers(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(HELPER)],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            env={**os.environ, "HOME": tempfile.mkdtemp(prefix="slim-helper-home-")},
        )
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertIn(BEGIN, SOURCE.read_text(encoding="utf-8"))
        self.assertIn(END, SOURCE.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
