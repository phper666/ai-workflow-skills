#!/usr/bin/env python3
"""BUG 修复独立 skill + patch.x 版本脚本测试。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL = REPO_ROOT / "core/skills/phper666-teamflow-bugfix/SKILL.md"
SCRIPT = REPO_ROOT / "core/skills/phper666-teamflow-bugfix/scripts/patch_version.py"


class BugfixPatchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="bugfix-patch-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))

    def run_cmd(self, *args: str, cwd: Path | None = None) -> tuple[int, dict]:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True,
            text=True,
            cwd=str(cwd or REPO_ROOT),
        )
        return proc.returncode, json.loads(proc.stdout)

    def init_git(self) -> None:
        subprocess.run(["git", "-C", str(self.tmp), "init", "-q"], check=True)
        subprocess.run(
            ["git", "-C", str(self.tmp), "config", "user.email", "t@example.com"],
            check=True,
        )
        subprocess.run(
            ["git", "-C", str(self.tmp), "config", "user.name", "tester"],
            check=True,
        )
        (self.tmp / "a.txt").write_text("x\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(self.tmp), "add", "."], check=True)
        subprocess.run(
            ["git", "-C", str(self.tmp), "commit", "-qm", "init"], check=True
        )

    def test_skill_documents_independent_bugfix_flow(self) -> None:
        text = SKILL.read_text(encoding="utf-8")
        for token in (
            "staging",
            "fix/<ticket-key>",
            "patch_version.py",
            "patch.x",
            "人工",
            "不自动关闭 ticket",
            "Q-item",
        ):
            self.assertIn(token, text)
        self.assertIn(
            "phper666-teamflow-bugfix", (REPO_ROOT / "install.sh").read_text()
        )
        self.assertIn("phper666-teamflow-bugfix", (REPO_ROOT / "README.md").read_text())

    def test_patch_version_calculation_and_plus_style(self) -> None:
        code, data = self.run_cmd(
            "next",
            "--base",
            "v1.2.3",
            "--existing-tag",
            "v1.2.3-patch.1",
            "--existing-tag",
            "v1.2.3-patch.2",
            "--existing-tag",
            "v1.2.3",
        )
        self.assertEqual(code, 0, data)
        self.assertEqual(data["previous_patch"], 2)
        self.assertEqual(data["next"], "v1.2.3-patch.3")
        code, data = self.run_cmd(
            "next",
            "--base",
            "1.2.3",
            "--style",
            "plus",
            "--existing-tag",
            "1.2.3+patch.2",
        )
        self.assertEqual(code, 0)
        self.assertEqual(data["next"], "1.2.3+patch.3")
        code, data = self.run_cmd("next", "--base", "1.2.3")
        self.assertEqual(code, 0)
        self.assertEqual(data["next"], "1.2.3-patch.1")

    def test_patch_version_scans_git_tags_and_creates_tag_with_confirm(self) -> None:
        self.init_git()
        subprocess.run(["git", "-C", str(self.tmp), "tag", "v1.2.3"], check=True)
        subprocess.run(
            ["git", "-C", str(self.tmp), "tag", "v1.2.3-patch.1"], check=True
        )
        code, data = self.run_cmd("next", "--base", "v1.2.3", "--repo", str(self.tmp))
        self.assertEqual(code, 0, data)
        self.assertEqual(data["next"], "v1.2.3-patch.2")

        code, blocked = self.run_cmd(
            "next", "--base", "v1.2.3", "--repo", str(self.tmp), "--create-tag"
        )
        self.assertEqual(code, 1)
        self.assertEqual(blocked["error"], "CONFIRM_REQUIRED")
        code, created = self.run_cmd(
            "next",
            "--base",
            "v1.2.3",
            "--repo",
            str(self.tmp),
            "--create-tag",
            "--confirm",
        )
        self.assertEqual(code, 0, created)
        self.assertTrue(created["tag_created"])
        self.assertEqual(created["next"], "v1.2.3-patch.2")
        self.assertFalse(created["pushed"])
        self.assertFalse(created["deployed"])
        tags = subprocess.check_output(
            ["git", "-C", str(self.tmp), "tag", "--list"], text=True
        ).splitlines()
        self.assertIn("v1.2.3-patch.2", tags)
        # 再次计算应得 patch.3
        code, data = self.run_cmd("next", "--base", "v1.2.3", "--repo", str(self.tmp))
        self.assertEqual(data["next"], "v1.2.3-patch.3")

    def test_hotfix_style_version_calculation(self) -> None:
        code, data = self.run_cmd(
            "next",
            "--base",
            "0.0.83",
            "--style",
            "hotfix",
            "--existing-tag",
            "0.0.83",
            "--existing-tag",
            "0.0.83-hotfix.1",
            "--existing-tag",
            "0.0.83-hotfix.2",
        )
        self.assertEqual(code, 0, data)
        self.assertEqual(data["next"], "0.0.83-hotfix.3")
        # 目标环境当前 tag 已经是 hotfix.N 时继续递增
        code, data = self.run_cmd(
            "next",
            "--base",
            "0.0.83-hotfix.1",
            "--style",
            "hotfix",
            "--existing-tag",
            "0.0.83-hotfix.1",
        )
        self.assertEqual(code, 0, data)
        self.assertEqual(data["next"], "0.0.83-hotfix.2")

    def test_skill_documents_team_hotfix_flow_reference(self) -> None:
        ref = (
            REPO_ROOT / "core/skills/phper666-teamflow-bugfix/references/hotfix-flow.md"
        )
        self.assertTrue(ref.is_file(), ref)
        text = SKILL.read_text(encoding="utf-8")
        self.assertIn("references/hotfix-flow.md", text)
        ref_text = ref.read_text(encoding="utf-8")
        for token in (
            "hotfix/<base_tag>-hotfix.<X>",
            "hotfix/",
            "<base_tag>-hotfix.<X>",
            "开发主干",
            "人工",
            "AI",
            "不自动",
            "flowchart",
        ):
            self.assertIn(token, ref_text)

    def test_signed_tag_command_builder(self) -> None:
        import importlib.util

        spec = importlib.util.spec_from_file_location("patch_version", SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        repo = Path("/tmp/repo")
        self.assertEqual(
            mod.tag_command(repo, "0.0.83-hotfix.1"),
            ["git", "-C", str(repo), "tag", "0.0.83-hotfix.1"],
        )
        self.assertEqual(
            mod.tag_command(
                repo, "0.0.83-hotfix.1", signed=True, message="release msg"
            ),
            [
                "git",
                "-C",
                str(repo),
                "tag",
                "-s",
                "0.0.83-hotfix.1",
                "-m",
                "release msg",
            ],
        )

    def test_invalid_base_version_rejected(self) -> None:
        code, data = self.run_cmd("next", "--base", "v1.2")
        self.assertEqual(code, 1)
        self.assertEqual(data["error"], "PATCH_VERSION_ERROR")


if __name__ == "__main__":
    unittest.main()
