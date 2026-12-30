#!/usr/bin/env python3
"""需求输入接入（intake）校验器、索引、流程与文档测试。"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_SH = REPO_ROOT / "scripts/validate/validate-intake.sh"
INDEX_SCRIPT = REPO_ROOT / "scripts/intake-index.py"
WORKFLOW_CHECK = REPO_ROOT / "scripts/workflow-check.py"
SETUP_SCRIPT = (
    REPO_ROOT / "core/skills/phper666-teamflow-workflow-setup/scripts/setup.py"
)
NOW = "2026-12-25T12:00:00Z"


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dir_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    files = sorted(
        (p for p in path.rglob("*") if p.is_file()),
        key=lambda p: p.relative_to(path).as_posix(),
    )
    for item in files:
        digest.update(item.relative_to(path).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(item.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


class IntakeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="intake-test-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.root = self.tmp / "repo"
        self.root.mkdir()
        self.inputs = self.root / "docs/spec/inputs"
        self.inputs.mkdir(parents=True)
        self.input_file = self.inputs / "m1.json"
        (self.root / "团队成员目录.json").write_text(
            json.dumps(
                {
                    "schema": 1,
                    "members": [
                        {
                            "id": "zhangsan",
                            "name": "产品-张三",
                            "team": "产品",
                            "capabilities": ["pm"],
                            "accounts": {"jira": "zhangsan"},
                            "status": "active",
                        },
                        {
                            "id": "lisi",
                            "name": "后端-李四",
                            "team": "后端",
                            "capabilities": ["be"],
                            "accounts": {"jira": "lisi"},
                            "status": "active",
                        },
                        {
                            "id": "wangwu",
                            "name": "前端-王五",
                            "team": "前端",
                            "capabilities": ["fe"],
                            "accounts": {"jira": "wangwu"},
                            "status": "active",
                        },
                        {
                            "id": "zhaoliu",
                            "name": "测试-赵六",
                            "team": "QA",
                            "capabilities": ["qa"],
                            "accounts": {"jira": "zhaoliu"},
                            "status": "active",
                        },
                    ],
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    def write(self, rel: str, content: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def make_valid_input(self, *, ui: bool = True) -> dict:
        prd_rel = "docs/prd/2026-12-25-m1-prd.md"
        prd = self.write(prd_rel, "# 订单取消 PRD\n\n- 取消订单后库存回补\n")
        proto_rel = "docs/prototype/2026-12-25-m1-prototype"
        proto = self.root / proto_rel
        (proto / "screens").mkdir(parents=True, exist_ok=True)
        (proto / "README.md").write_text(
            f"# 原型基线\n\n- 关联输入元数据：docs/spec/inputs/m1.json\n",
            encoding="utf-8",
        )
        (proto / "screens/S-01-cancel.png").write_bytes(b"fake-png")
        data = {
            "schema": 2,
            "slug": "m1",
            "module": "order",
            "title": "订单取消",
            "source_mode": "external",
            "ui_impact": ui,
            "review": {
                "required": False,
                "status": "not_required",
                "record": None,
                "round": 0,
            },
            "owners": {
                "pm": "zhangsan",
                "be": "lisi",
                "fe": "wangwu",
                "qa": "zhaoliu",
            },
            "acceptance": {
                "accepted_by": "zhangsan",
                "confirmed_at": NOW,
                "confirmation_ref": "2026-12-25 需求接入对话",
            },
            "baseline": {
                "prd": {
                    "kind": "external",
                    "path": prd_rel,
                    "source_url": "https://example.test/prd/m1",
                    "source_tool": "feishu",
                    "source_version": "v1.0",
                    "fetched_at": NOW,
                    "sha256": file_sha256(prd),
                },
                "prototype": {
                    "status": "provided" if ui else "not_applicable",
                    "path": proto_rel if ui else None,
                    "tool": "figma" if ui else "none",
                    "source_url": "https://example.test/figma/m1" if ui else None,
                    "source_version": "v1.0" if ui else None,
                    "fetched_at": NOW if ui else None,
                    "sha256": dir_sha256(proto) if ui else None,
                    "screens": (
                        [
                            {
                                "id": "S-01",
                                "name": "订单取消弹窗",
                                "file": "screens/S-01-cancel.png",
                                "flows": ["取消订单"],
                                "acceptance": ["ACC-m1-01"],
                            }
                        ]
                        if ui
                        else []
                    ),
                },
            },
            "updated_at": NOW,
        }
        return data

    def write_input(self, data: dict) -> Path:
        self.input_file.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return self.input_file

    def run_validator(self, path: Path | None = None) -> tuple[int, dict]:
        target = path or self.input_file
        proc = subprocess.run(
            ["bash", str(VALIDATOR_SH), str(target), str(self.root)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        return proc.returncode, json.loads(proc.stdout)

    def assert_code(self, data: dict, code: str) -> None:
        codes = {v["code"] for v in data["violations"]}
        self.assertIn(code, codes, data["violations"])

    def write_index(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(INDEX_SCRIPT), "generate", "--repo", str(self.root)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_direct_external_input_passes(self) -> None:
        data = self.make_valid_input()
        self.write_input(data)
        rc, result = self.run_validator()
        self.assertEqual(rc, 0, result)
        self.assertTrue(result["ok"])
        self.assertEqual(result["validator"], "intake")

    def test_non_ui_not_applicable_prototype_passes(self) -> None:
        data = self.make_valid_input(ui=False)
        self.write_input(data)
        rc, result = self.run_validator()
        self.assertEqual(rc, 0, result)

    def test_ui_requires_prototype(self) -> None:
        data = self.make_valid_input()
        data["baseline"]["prototype"] = {
            "status": "not_applicable",
            "path": None,
            "tool": "none",
            "source_url": None,
            "source_version": None,
            "fetched_at": None,
            "sha256": None,
            "screens": [],
        }
        self.write_input(data)
        rc, result = self.run_validator()
        self.assertNotEqual(rc, 0)
        self.assert_code(result, "INTAKE_PROTOTYPE_REQUIRED")

    def test_review_pending_has_no_baseline_and_records_r(self) -> None:
        self.write(
            "docs/spec/inputs/m1-review.md",
            "# 审查\n\n| 编号 | 问题 | 处置 |\n|:--|:--|:--|\n| R-001 | 缺边界 | open |\n",
        )
        data = self.make_valid_input()
        data["review"] = {
            "required": True,
            "status": "pending_changes",
            "record": "docs/spec/inputs/m1-review.md",
            "round": 1,
        }
        data["acceptance"] = None
        data["baseline"] = None
        self.write_input(data)
        rc, result = self.run_validator()
        self.assertEqual(rc, 0, result)

        # 审查模式缺审查记录必须失败
        self.write_input(data)
        (self.root / "docs/spec/inputs/m1-review.md").unlink()
        rc, result = self.run_validator()
        self.assertNotEqual(rc, 0)
        self.assert_code(result, "INTAKE_REVIEW_RECORD")

    def test_review_accepted_requires_record_round_and_acceptance(self) -> None:
        self.write(
            "docs/spec/inputs/m1-review.md",
            "# 审查\n\nR-001 已解决；无阻断问题。\n",
        )
        data = self.make_valid_input()
        data["review"] = {
            "required": True,
            "status": "accepted",
            "record": "docs/spec/inputs/m1-review.md",
            "round": 1,
        }
        self.write_input(data)
        rc, result = self.run_validator()
        self.assertEqual(rc, 0, result)

        data["review"]["round"] = 0
        self.write_input(data)
        rc, result = self.run_validator()
        self.assertNotEqual(rc, 0)
        self.assert_code(result, "INTAKE_REVIEW_RECORD")

    def test_missing_acceptance_and_bad_hash_fail(self) -> None:
        data = self.make_valid_input()
        data["acceptance"] = None
        self.write_input(data)
        rc, result = self.run_validator()
        self.assertNotEqual(rc, 0)
        self.assert_code(result, "INTAKE_ACCEPTANCE")

        data = self.make_valid_input()
        data["baseline"]["prd"]["sha256"] = "0" * 64
        self.write_input(data)
        rc, result = self.run_validator()
        self.assertNotEqual(rc, 0)
        self.assert_code(result, "INTAKE_PRD_HASH")

    def test_path_traversal_and_duplicate_baseline_fail(self) -> None:
        data = self.make_valid_input()
        data["baseline"]["prd"]["path"] = "../outside.md"
        self.write_input(data)
        rc, result = self.run_validator()
        self.assertNotEqual(rc, 0)
        self.assert_code(result, "INTAKE_PRD_PATH")

        data = self.make_valid_input()
        (self.root / "docs/prd/2026-12-26-m1-prd.md").write_text(
            "# duplicate baseline\n", encoding="utf-8"
        )
        self.write_input(data)
        rc, result = self.run_validator()
        self.assertNotEqual(rc, 0)
        self.assert_code(result, "INTAKE_DUPLICATE_BASELINE")

    def test_snapshot_directory_rejected(self) -> None:
        data = self.make_valid_input()
        snap = self.root / "docs/prototype/2026-12-25-m1-prototype/snapshots"
        snap.mkdir()
        (snap / "S-01.png").write_bytes(b"old")
        data["baseline"]["prototype"]["sha256"] = dir_sha256(
            self.root / "docs/prototype/2026-12-25-m1-prototype"
        )
        self.write_input(data)
        rc, result = self.run_validator()
        self.assertNotEqual(rc, 0)
        self.assert_code(result, "INTAKE_SNAPSHOT_DIR")

    def test_invalid_json_fails(self) -> None:
        self.input_file.write_text("{bad json", encoding="utf-8")
        rc, result = self.run_validator()
        self.assertNotEqual(rc, 0)
        self.assert_code(result, "INTAKE_JSON")

    def test_optional_source_fingerprint_type_validated(self) -> None:
        data = self.make_valid_input()
        data["baseline"]["prd"]["source_fingerprint"] = "prd-fp-v1"
        data["baseline"]["prototype"]["source_fingerprint"] = "proto-fp-v1"
        self.write_input(data)
        rc, result = self.run_validator()
        self.assertEqual(rc, 0, result)

        data["baseline"]["prd"]["source_fingerprint"] = 123
        self.write_input(data)
        rc, result = self.run_validator()
        self.assertNotEqual(rc, 0)
        self.assert_code(result, "INTAKE_PRD")

        data = self.make_valid_input()
        data["baseline"]["prototype"]["source_fingerprint"] = 123
        self.write_input(data)
        rc, result = self.run_validator()
        self.assertNotEqual(rc, 0)
        self.assert_code(result, "INTAKE_PROTOTYPE")

    def test_index_generate_and_check_drift(self) -> None:
        data = self.make_valid_input()
        self.write_input(data)
        self.write_index()
        index = self.root / "docs/spec/输入索引.md"
        text = index.read_text(encoding="utf-8")
        self.assertIn("| m1 | order | external | not_required |", text)
        self.assertIn("docs/prd/2026-12-25-m1-prd.md", text)

        proc = subprocess.run(
            [sys.executable, str(INDEX_SCRIPT), "check", "--repo", str(self.root)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout)

        index.write_text(text + "\n手工修改\n", encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(INDEX_SCRIPT), "check", "--repo", str(self.root)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertNotEqual(proc.returncode, 0)
        payload = json.loads(proc.stdout)
        self.assertTrue(
            any(v["code"] == "INTAKE_INDEX_DRIFT" for v in payload["violations"])
        )

    def test_workflow_check_integrates_intake_and_index(self) -> None:
        self.write_input(self.make_valid_input())
        self.write_index()
        proc = subprocess.run(
            [
                sys.executable,
                str(WORKFLOW_CHECK),
                "--repo",
                str(self.root),
                "--skip-tests",
                "--skip-git",
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        payload = json.loads(proc.stdout)
        self.assertEqual(proc.returncode, 0, payload)
        names = {check["name"] for check in payload["checks"]}
        self.assertIn("intake:docs/spec/inputs/m1.json", names)
        self.assertIn("intake:index", names)

    def test_workflow_setup_creates_intake_dirs_idempotently(self) -> None:
        project = self.tmp / "project"
        project.mkdir()
        proc = subprocess.run(
            [sys.executable, str(SETUP_SCRIPT), "plan", "--repo", str(project)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        plan = json.loads(proc.stdout)["plan"]
        for rel in (
            "docs/spec/inputs",
            "docs/prd",
            "docs/prototype",
            "docs/ui",
        ):
            self.assertIn(rel, plan["actions"]["mkdir"])
        for args in (
            [
                sys.executable,
                str(SETUP_SCRIPT),
                "apply",
                "--repo",
                str(project),
                "--confirm",
            ],
            [
                sys.executable,
                str(SETUP_SCRIPT),
                "apply",
                "--repo",
                str(project),
                "--confirm",
            ],
        ):
            proc = subprocess.run(args, capture_output=True, text=True, timeout=60)
            self.assertEqual(proc.returncode, 0, proc.stdout)
        second = json.loads(proc.stdout)
        self.assertFalse(second["changed"])
        for rel in ("docs/spec/inputs", "docs/prd", "docs/prototype", "docs/ui"):
            self.assertTrue((project / rel).is_dir())

    def test_skill_docs_and_readme_encode_triggers_and_boundaries(self) -> None:
        skill = (
            REPO_ROOT / "core/skills/phper666-teamflow-consensus-doc/SKILL.md"
        ).read_text(encoding="utf-8")
        for phrase in (
            "接入需求",
            "先审查 PRD 和原型再建共识",
            "R-xxx",
            "U-xxx",
            "正式 Q-item",
            "docs/spec/input",
        ):
            if phrase == "docs/spec/input":
                self.assertIn("docs/spec/inputs", skill)
            else:
                self.assertIn(phrase, skill)
        lifecycle = (
            REPO_ROOT
            / "core/skills/phper666-teamflow-consensus-scan/references/qitem-lifecycle.md"
        ).read_text(encoding="utf-8")
        self.assertIn("阶段前提", lifecycle)
        self.assertIn("R-xxx", lifecycle)
        self.assertIn("U-xxx", lifecycle)
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("需求接入与开发主流程", readme)
        self.assertIn("accepted 当前基线", readme)
        self.assertIn("先审查再接入", readme)
        agents = (REPO_ROOT / "core/templates/AGENTS.global.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("team-workflow:begin v36", agents)
        self.assertIn("接入需求 / 外部 PRD+原型", agents)
        self.assertIn("docs/spec/inputs", agents)
        review_template = (
            REPO_ROOT
            / "core/skills/phper666-teamflow-consensus-doc/references/input-review-template.md"
        ).read_text(encoding="utf-8")
        self.assertIn("R-001", review_template)
        metadata_template = json.loads(
            (
                REPO_ROOT
                / "core/skills/phper666-teamflow-consensus-doc/references/input-metadata-template.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(metadata_template["schema"], 2)


if __name__ == "__main__":
    unittest.main()
