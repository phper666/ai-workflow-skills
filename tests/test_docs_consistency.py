#!/usr/bin/env python3
"""T0 文档一致性校验器测试（含 V0-6 负向漂移测试）。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = REPO_ROOT / "scripts" / "validate-docs-consistency.py"


def copy_minimal_repo(dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for name in ("README.md", "install.sh", "CHANGELOG.md"):
        shutil.copy2(REPO_ROOT / name, dst / name)
    for skill in sorted(REPO_ROOT.glob("core/skills/phper666-*/SKILL.md")):
        target = dst / "core" / "skills" / skill.parent.name / "SKILL.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(skill, target)
    shutil.copytree(
        REPO_ROOT / "core/skills/phper666-teamflow-story-to-contract" / "adapters",
        dst / "core/skills/phper666-teamflow-story-to-contract" / "adapters",
    )
    template = (
        REPO_ROOT
        / "core/skills/phper666-teamflow-consensus-doc"
        / "references"
        / "模板-共识文档.md"
    )
    target_template = (
        dst
        / "core/skills/phper666-teamflow-consensus-doc"
        / "references"
        / "模板-共识文档.md"
    )
    target_template.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(template, target_template)
    (dst / "docs").mkdir(exist_ok=True)
    for doc in sorted((REPO_ROOT / "docs").glob("*.md")):
        shutil.copy2(doc, dst / "docs" / doc.name)
    for pattern in ("*.html", "*.svg", "*.png", "*.yml", "*.yaml"):
        for asset in sorted((REPO_ROOT / "docs").glob(pattern)):
            shutil.copy2(asset, dst / "docs" / asset.name)
    if (REPO_ROOT / "docs" / "process").is_dir():
        shutil.copytree(REPO_ROOT / "docs" / "process", dst / "docs" / "process")
    shutil.copytree(REPO_ROOT / "platforms", dst / "platforms")


class DocsConsistencyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="docs-consistency-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.root = self.tmp / "repo"
        copy_minimal_repo(self.root)

    def run_validator(self) -> tuple[int, dict]:
        proc = subprocess.run(
            [sys.executable, str(VALIDATOR), "--root", str(self.root)],
            capture_output=True,
            text=True,
        )
        data = json.loads(proc.stdout)
        return proc.returncode, data

    def test_positive_repo_passes(self) -> None:
        code, data = self.run_validator()
        self.assertEqual(code, 0, data.get("violations"))
        self.assertTrue(data["ok"])
        self.assertEqual(
            [c["id"] for c in data["checks"]],
            ["V0-1", "V0-2", "V0-3", "V0-4", "V0-5"],
        )

    def test_negative_skill_list_drift_fails(self) -> None:
        install = self.root / "install.sh"
        install.write_text(
            install.read_text(encoding="utf-8").replace(" phper666-git-pr", ""),
            encoding="utf-8",
        )
        code, data = self.run_validator()
        self.assertNotEqual(code, 0)
        self.assertTrue(any(v.startswith("V0-1:") for v in data["violations"]))

    def test_negative_adapter_drift_fails(self) -> None:
        readme = (
            self.root
            / "core/skills/phper666-teamflow-story-to-contract"
            / "adapters"
            / "README.md"
        )
        readme.write_text(
            readme.read_text(encoding="utf-8").replace(
                "| Jira | `jira.md` | `jira` |\n", ""
            ),
            encoding="utf-8",
        )
        code, data = self.run_validator()
        self.assertNotEqual(code, 0)
        self.assertTrue(any(v.startswith("V0-2:") for v in data["violations"]))

    def test_negative_consensus_section_drift_fails(self) -> None:
        template = (
            self.root
            / "core/skills/phper666-teamflow-consensus-doc"
            / "references"
            / "模板-共识文档.md"
        )
        template.write_text(
            template.read_text(encoding="utf-8").replace("## 15. ", "## 14. "),
            encoding="utf-8",
        )
        code, data = self.run_validator()
        self.assertNotEqual(code, 0)
        self.assertTrue(any(v.startswith("V0-3:") for v in data["violations"]))

    def test_negative_platform_manifest_drift_fails(self) -> None:
        (self.root / "platforms" / "cursor" / "manifest.yml").unlink()
        code, data = self.run_validator()
        self.assertNotEqual(code, 0)
        self.assertTrue(any(v.startswith("V0-4:") for v in data["violations"]))

    def test_negative_broken_link_fails(self) -> None:
        readme = self.root / "README.md"
        readme.write_text(
            readme.read_text(encoding="utf-8") + "\n[broken](docs/not-exist.md)\n",
            encoding="utf-8",
        )
        code, data = self.run_validator()
        self.assertNotEqual(code, 0)
        self.assertTrue(any(v.startswith("V0-5:") for v in data["violations"]))


if __name__ == "__main__":
    unittest.main()
