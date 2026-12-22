#!/usr/bin/env python3
"""skill-context-audit 工具测试。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "skill-context-audit.py"

BASE_SKILL = """---
name: demo
description: demo description
---

# Demo

必须遵守 `docs/design/x.md`，禁止跳过。
读取 `references/tpl.md`。
"""


class SkillContextAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="skill-audit-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.skill = self.tmp / "core/skills/demo/SKILL.md"
        self.skill.parent.mkdir(parents=True)
        self.skill.write_text(BASE_SKILL, encoding="utf-8")
        (self.skill.parent / "references").mkdir()
        (self.skill.parent / "references/tpl.md").write_text(
            "# tpl\n", encoding="utf-8"
        )
        self.snapshot = self.tmp / "before.json"

    def run_audit(self, *args: str) -> tuple[int, dict]:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), *args, "--json"],
            capture_output=True,
            text=True,
        )
        return proc.returncode, json.loads(proc.stdout)

    def test_snapshot_and_check_passes_when_invariants_kept(self) -> None:
        code, snap = self.run_audit(
            "snapshot",
            "--repo",
            str(self.tmp),
            "--file",
            "core/skills/demo/SKILL.md",
            "--out",
            str(self.snapshot),
        )
        self.assertEqual(code, 0, snap)
        self.assertEqual(list(snap["files"]), ["core/skills/demo/SKILL.md"])
        code, data = self.run_audit(
            "check", "--repo", str(self.tmp), "--baseline", str(self.snapshot)
        )
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])
        result = data["results"][0]
        self.assertEqual(result["delta_chars"], 0)
        self.assertEqual(result["missing_tokens"], [])

    def test_check_fails_on_missing_modal_token(self) -> None:
        self.run_audit(
            "snapshot",
            "--repo",
            str(self.tmp),
            "--file",
            "core/skills/demo/SKILL.md",
            "--out",
            str(self.snapshot),
        )
        self.skill.write_text(
            BASE_SKILL.replace("`docs/design/x.md`", "设计文档"), encoding="utf-8"
        )
        code, data = self.run_audit(
            "check", "--repo", str(self.tmp), "--baseline", str(self.snapshot)
        )
        self.assertEqual(code, 1)
        self.assertIn("docs/design/x.md", data["results"][0]["missing_tokens"])

    def test_check_fails_on_description_change_or_missing_reference(self) -> None:
        self.run_audit(
            "snapshot",
            "--repo",
            str(self.tmp),
            "--file",
            "core/skills/demo/SKILL.md",
            "--out",
            str(self.snapshot),
        )
        self.skill.write_text(
            BASE_SKILL.replace("demo description", "changed"), encoding="utf-8"
        )
        code, data = self.run_audit(
            "check", "--repo", str(self.tmp), "--baseline", str(self.snapshot)
        )
        self.assertEqual(code, 1)
        self.assertTrue(data["results"][0]["description_changed"])

        self.skill.write_text(BASE_SKILL, encoding="utf-8")
        (self.skill.parent / "references/tpl.md").unlink()
        code, data = self.run_audit(
            "check", "--repo", str(self.tmp), "--baseline", str(self.snapshot)
        )
        self.assertEqual(code, 1)
        self.assertIn("references/tpl.md", data["results"][0]["missing_refs"])

    def test_check_fails_when_baseline_reference_link_removed(self) -> None:
        (self.skill.parent / "references/link.md").write_text("# link\n", encoding="utf-8")
        linked = BASE_SKILL + "\n链接：[模板](references/link.md)。\n"
        self.skill.write_text(linked, encoding="utf-8")
        self.run_audit(
            "snapshot", "--repo", str(self.tmp),
            "--file", "core/skills/demo/SKILL.md", "--out", str(self.snapshot),
        )
        self.skill.write_text(BASE_SKILL, encoding="utf-8")
        code, data = self.run_audit(
            "check", "--repo", str(self.tmp), "--baseline", str(self.snapshot)
        )
        self.assertEqual(code, 1)
        self.assertIn("references/link.md", data["results"][0]["missing_refs"])

    def test_report_metrics(self) -> None:
        code, data = self.run_audit(
            "report", "--repo", str(self.tmp), "--file", "core/skills/demo/SKILL.md"
        )
        self.assertEqual(code, 0, data)
        row = data["files"][0]
        self.assertEqual(row["path"], "core/skills/demo/SKILL.md")
        self.assertGreater(row["chars"], 0)
        self.assertEqual(row["modal_lines"], 1)


if __name__ == "__main__":
    unittest.main()
