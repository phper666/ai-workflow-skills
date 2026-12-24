#!/usr/bin/env python3
"""workflow-setup scripts（setup.py / template_sync.py）测试。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = REPO_ROOT / "core/skills/phper666-teamflow-workflow-setup"
SETUP = SKILL_DIR / "scripts/setup.py"
SYNC = SKILL_DIR / "scripts/template_sync.py"
TEMPLATES = REPO_ROOT / "core/templates"


def run_json(script: Path, *args: str) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        text=True,
        timeout=60,
    )
    return proc.returncode, json.loads(proc.stdout)


class WorkflowSetupScriptsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="aiwf-setup-test-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.project = self.tmp / "project"
        self.project.mkdir()

    def test_plan_is_read_only_and_lists_actions(self) -> None:
        rc, data = run_json(SETUP, "plan", "--repo", str(self.project))
        self.assertEqual(rc, 0, data)
        self.assertFalse(data["applied"])
        plan = data["plan"]
        self.assertFalse(plan["onboarded"])
        self.assertIn("docs/quality", plan["actions"]["mkdir"])
        self.assertEqual(plan["actions"]["agents"], "create")
        seed_ops = {s["path"]: s["op"] for s in plan["actions"]["seeds"]}
        self.assertEqual(seed_ops["docs/quality/代码质量标准.md"], "create_template")
        self.assertEqual(seed_ops["docs/quality/代码审查清单.md"], "create_template")
        self.assertFalse((self.project / "docs").exists())
        self.assertFalse((self.project / "AGENTS.md").exists())

    def test_apply_requires_confirm_and_is_idempotent_preserving_custom(self) -> None:
        existing_quality = self.project / "docs/quality/代码质量标准.md"
        existing_quality.parent.mkdir(parents=True)
        existing_quality.write_text("# custom quality\n", encoding="utf-8")
        agents = self.project / "AGENTS.md"
        agents.write_text("# Demo\n\n保留内容\n", encoding="utf-8")

        rc, data = run_json(SETUP, "apply", "--repo", str(self.project))
        self.assertEqual(rc, 0, data)
        self.assertFalse(data["applied"])
        self.assertEqual(agents.read_text(encoding="utf-8"), "# Demo\n\n保留内容\n")

        rc, data = run_json(SETUP, "apply", "--repo", str(self.project), "--confirm")
        self.assertEqual(rc, 0, data)
        self.assertTrue(data["changed"])
        self.assertEqual(
            existing_quality.read_text(encoding="utf-8"), "# custom quality\n"
        )
        checklist = self.project / "docs/quality/代码审查清单.md"
        self.assertTrue(checklist.is_file())
        self.assertIn(
            "ai-workflow-template-provenance:", checklist.read_text(encoding="utf-8")
        )
        agents_text = agents.read_text(encoding="utf-8")
        self.assertIn("保留内容", agents_text)
        self.assertEqual(agents_text.count("<!-- team-workflow:begin"), 1)
        self.assertEqual(agents_text.count("<!-- team-workflow:end"), 1)
        for rel in ("docs/spec", "docs/api", "docs/qa"):
            self.assertTrue((self.project / rel).is_dir(), rel)

        rc, again = run_json(SETUP, "apply", "--repo", str(self.project), "--confirm")
        self.assertEqual(rc, 0, again)
        self.assertEqual(
            again["operations"], [{"op": "keep_agents", "path": "AGENTS.md"}]
        )
        self.assertFalse(again["changed"])
        self.assertEqual(
            existing_quality.read_text(encoding="utf-8"), "# custom quality\n"
        )

        rc, verify = run_json(SETUP, "verify", "--repo", str(self.project))
        self.assertEqual(rc, 0, verify)
        self.assertTrue(verify["ok"])
        self.assertEqual(verify["checks"]["agents"], "present")
        self.assertTrue(any("团队配置" in w for w in verify["warnings"]))

    def test_verify_fails_when_required_assets_missing(self) -> None:
        rc, data = run_json(SETUP, "verify", "--repo", str(self.project))
        self.assertEqual(rc, 1, data)
        self.assertFalse(data["ok"])
        self.assertTrue(data["errors"])

    def test_template_sync_detects_drift_and_preserves_customized_copy(self) -> None:
        templates = self.tmp / "templates"
        shutil.copytree(TEMPLATES, templates)
        rc, data = run_json(
            SYNC,
            "seed",
            "--template",
            "code-quality-standard",
            "--dest",
            str(self.project / "docs/quality/代码质量标准.md"),
            "--templates-dir",
            str(templates),
            "--confirm",
        )
        self.assertEqual(rc, 0, data)
        self.assertTrue(data["written"])
        rc, data = run_json(
            SYNC,
            "seed",
            "--template",
            "code-quality-checklist",
            "--dest",
            str(self.project / "docs/quality/代码审查清单.md"),
            "--templates-dir",
            str(templates),
            "--confirm",
        )
        self.assertEqual(rc, 0, data)
        rc, check = run_json(
            SYNC,
            "check",
            "--repo",
            str(self.project),
            "--templates-dir",
            str(templates),
        )
        self.assertEqual(rc, 0, check)
        self.assertEqual(check["summary"], {"up_to_date": 2})
        rc, check_strict = run_json(
            SYNC,
            "check",
            "--repo",
            str(self.project),
            "--templates-dir",
            str(templates),
            "--strict",
        )
        self.assertEqual(rc, 0, check_strict)

        custom = self.project / "docs/quality/代码质量标准.md"
        custom.write_text(
            custom.read_text(encoding="utf-8") + "\n本地定制\n", encoding="utf-8"
        )
        source = templates / "代码质量标准模板.md"
        source.write_text(
            source.read_text(encoding="utf-8") + "\n模板新规则\n", encoding="utf-8"
        )
        source_checklist = templates / "代码审查清单模板.md"
        source_checklist.write_text(
            source_checklist.read_text(encoding="utf-8") + "\n清单新规则\n",
            encoding="utf-8",
        )
        rc, check = run_json(
            SYNC,
            "check",
            "--repo",
            str(self.project),
            "--templates-dir",
            str(templates),
            "--strict",
        )
        self.assertEqual(rc, 1, check)
        statuses = {e["path"]: e["status"] for e in check["entries"]}
        self.assertEqual(
            statuses["docs/quality/代码质量标准.md"], "outdated_customized"
        )
        self.assertEqual(statuses["docs/quality/代码审查清单.md"], "outdated")

        rc, dry = run_json(
            SYNC,
            "update",
            "--repo",
            str(self.project),
            "--templates-dir",
            str(templates),
        )
        self.assertEqual(rc, 1, dry)
        self.assertFalse(dry["applied"])
        self.assertIn(
            "模板新规则",
            (templates / "代码质量标准模板.md").read_text(encoding="utf-8"),
        )
        self.assertNotIn(
            "清单新规则",
            (self.project / "docs/quality/代码审查清单.md").read_text(encoding="utf-8"),
        )

        rc, upd = run_json(
            SYNC,
            "update",
            "--repo",
            str(self.project),
            "--templates-dir",
            str(templates),
            "--confirm",
        )
        self.assertEqual(rc, 1, upd)
        self.assertTrue(upd["applied"])
        self.assertIn(
            "清单新规则",
            (self.project / "docs/quality/代码审查清单.md").read_text(encoding="utf-8"),
        )
        custom_text = custom.read_text(encoding="utf-8")
        self.assertIn("本地定制", custom_text)
        self.assertNotIn("模板新规则", custom_text)
        actions = {a["path"]: a["action"] for a in upd["actions"]}
        self.assertEqual(actions["docs/quality/代码质量标准.md"], "conflict_customized")
        self.assertEqual(actions["docs/quality/代码审查清单.md"], "updated")

    def test_adopt_migrates_legacy_unmanaged_copies(self) -> None:
        templates = self.tmp / "templates"
        shutil.copytree(TEMPLATES, templates)
        # 模拟旧版（无 provenance 且无新模板元数据行）的精确副本
        legacy_quality = self.project / "docs/quality/代码质量标准.md"
        legacy_quality.parent.mkdir(parents=True)
        source_quality = (templates / "代码质量标准模板.md").read_text(encoding="utf-8")
        legacy_body = "\n".join(
            line for line in source_quality.splitlines()
            if not line.startswith("<!-- ai-workflow-template:")
        ) + "\n"
        legacy_quality.write_text(legacy_body, encoding="utf-8")
        # 模拟已定制旧副本
        custom_checklist = self.project / "docs/quality/代码审查清单.md"
        custom_checklist.write_text("# 旧项目定制审查清单\n", encoding="utf-8")

        rc, check_before = run_json(
            SYNC, "check", "--repo", str(self.project), "--templates-dir", str(templates)
        )
        self.assertEqual(rc, 0, check_before)
        self.assertEqual(check_before["summary"].get("unmanaged"), 2)

        rc, dry = run_json(
            SYNC, "adopt", "--repo", str(self.project), "--templates-dir", str(templates)
        )
        self.assertEqual(rc, 0, dry)
        self.assertFalse(dry["applied"])
        self.assertEqual(dry["summary"].get("unmanaged"), 2)
        self.assertNotIn("provenance", legacy_quality.read_text(encoding="utf-8"))

        rc, adopted = run_json(
            SYNC, "adopt", "--repo", str(self.project),
            "--templates-dir", str(templates), "--confirm",
        )
        self.assertEqual(rc, 0, adopted)
        self.assertTrue(adopted["applied"])
        self.assertTrue(adopted["changed"])
        actions = {a["path"]: a["action"] for a in adopted["actions"]}
        self.assertEqual(actions["docs/quality/代码质量标准.md"], "adopt_as_current")
        self.assertEqual(actions["docs/quality/代码审查清单.md"], "adopt_as_customized")

        rc, check_after = run_json(
            SYNC, "check", "--repo", str(self.project), "--templates-dir", str(templates)
        )
        self.assertEqual(rc, 0, check_after)
        statuses = {e["path"]: e["status"] for e in check_after["entries"]}
        self.assertEqual(statuses["docs/quality/代码质量标准.md"], "up_to_date")
        self.assertEqual(statuses["docs/quality/代码审查清单.md"], "customized")
        self.assertIn("旧项目定制审查清单", custom_checklist.read_text(encoding="utf-8"))
        self.assertIn("ai-workflow-template-provenance:", custom_checklist.read_text(encoding="utf-8"))

        # 源模板更新后，已 adopt 的定制副本应变为 outdated_customized 且 update 不覆盖
        (templates / "代码审查清单模板.md").write_text(
            (templates / "代码审查清单模板.md").read_text(encoding="utf-8") + "\n新增规则\n",
            encoding="utf-8",
        )
        rc, check_drift = run_json(
            SYNC, "check", "--repo", str(self.project), "--templates-dir", str(templates)
        )
        self.assertEqual(rc, 0, check_drift)
        statuses = {e["path"]: e["status"] for e in check_drift["entries"]}
        self.assertEqual(statuses["docs/quality/代码审查清单.md"], "outdated_customized")
        rc, upd = run_json(
            SYNC, "update", "--repo", str(self.project),
            "--templates-dir", str(templates), "--confirm",
        )
        self.assertEqual(rc, 1, upd)
        self.assertIn("旧项目定制审查清单", custom_checklist.read_text(encoding="utf-8"))

    def test_unmanaged_and_existing_seed_are_not_overwritten(self) -> None:
        legacy = self.project / "docs/quality/代码质量标准.md"
        legacy.parent.mkdir(parents=True)
        legacy.write_text("# hand-written legacy\n", encoding="utf-8")
        rc, check = run_json(SYNC, "check", "--repo", str(self.project))
        self.assertEqual(rc, 0, check)
        self.assertEqual(check["entries"][0]["status"], "unmanaged")
        rc, upd = run_json(SYNC, "update", "--repo", str(self.project), "--confirm")
        self.assertEqual(rc, 0, upd)
        self.assertEqual(legacy.read_text(encoding="utf-8"), "# hand-written legacy\n")
        self.assertEqual(upd["actions"][0]["action"], "skip_unmanaged")

        rc, seed = run_json(
            SYNC,
            "seed",
            "--template",
            "code-quality-standard",
            "--dest",
            str(legacy),
            "--confirm",
        )
        self.assertEqual(rc, 0, seed)
        self.assertEqual(seed["action"], "exists")
        self.assertEqual(legacy.read_text(encoding="utf-8"), "# hand-written legacy\n")


if __name__ == "__main__":
    unittest.main()
