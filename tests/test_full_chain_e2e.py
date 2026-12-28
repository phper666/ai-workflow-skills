#!/usr/bin/env python3
"""真实需求全流程回归测试（Markdown PRD + PDF PRD）。

补齐近期 v1.2.0~v1.6.2 的测试缺口：现有单测分别覆盖单个脚本，行为 eval 分别覆盖单个 skill，
本测试用真实 E2E 仓库产出的完整快照（evals/full-chain-e2e/fixtures/order-m1）把
intake → consensus/Q-item → design → contract/OpenAPI → QA → implement →
交付就绪核验 → merge-readiness → PR slug gate → consistency → lessons → 项目测试
串成一条可离线复跑的确定性门禁链，并验证关键门禁在缺失前置产物时确实阻断。
另外覆盖 PDF PRD → staging Markdown → accepted 输入基线的真实转换链。
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
FULL_CHAIN = REPO_ROOT / "evals" / "full-chain-e2e"
FIXTURE = FULL_CHAIN / "fixtures" / "order-m1"
PDF_SOURCE = (
    REPO_ROOT
    / "evals/workflow-behavior/fixtures/real-intake-suite/sources/coupon-redeem.pdf"
)
VALIDATE_DIR = REPO_ROOT / "scripts" / "validate"
CONSENSUS_SCAN_SCRIPTS = (
    REPO_ROOT / "core/skills/phper666-teamflow-consensus-scan/scripts"
)
LESSONS_SCRIPTS = REPO_ROOT / "core/skills/phper666-teamflow-lesson-deposit/scripts"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class FullChainE2ETests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="full-chain-e2e-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.root = self.tmp / "repo"
        shutil.copytree(FIXTURE, self.root)
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.root, check=True)
        subprocess.run(
            ["git", "config", "user.email", "e2e@example.local"], cwd=self.root, check=True
        )
        subprocess.run(
            ["git", "config", "user.name", "E2E Agent"], cwd=self.root, check=True
        )
        subprocess.run(["git", "add", "-A"], cwd=self.root, check=True)
        subprocess.run(
            ["git", "commit", "-q", "-m", "chore: full chain baseline"],
            cwd=self.root,
            check=True,
        )
        subprocess.run(
            ["git", "checkout", "-q", "-b", "feature/m1"], cwd=self.root, check=True
        )

    def run_cmd(self, *args: str, json_output: bool = False) -> tuple[int, dict | str]:
        proc = subprocess.run(
            args,
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=180,
        )
        if json_output:
            try:
                return proc.returncode, json.loads(proc.stdout)
            except ValueError as exc:
                self.fail(f"non-json output from {args}: {proc.stdout}\n{proc.stderr} ({exc})")
        return proc.returncode, (proc.stdout + proc.stderr)

    @staticmethod
    def _python_with_pdf_provider() -> str | None:
        """优选带 PDF 文本/渲染 provider 的 Python 解释器（CI 有，本机可能装在另一解释器）。"""
        candidates = [sys.executable, "/usr/local/bin/python3", "/usr/bin/python3"]
        for path in shutil.which("python3") or []:
            if path not in candidates:
                candidates.append(path)
        for candidate in candidates:
            if not Path(candidate).is_file():
                continue
            probe = subprocess.run(
                [
                    candidate,
                    "-c",
                    "import importlib.util; "
                    "print(int(bool(importlib.util.find_spec('pdfplumber') or "
                    "importlib.util.find_spec('pypdf') or "
                    "importlib.util.find_spec('markitdown'))))",
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if probe.returncode == 0 and probe.stdout.strip() == "1":
                return candidate
        return None

    def run_json_script(self, script: str, *args: str) -> tuple[int, dict]:
        return self.run_cmd(sys.executable, str(REPO_ROOT / script), *args, json_output=True)  # type: ignore[return-value]

    def run_shell_validator(self, name: str, *args: str) -> tuple[int, dict]:
        code, data = self.run_cmd(
            "bash", str(VALIDATE_DIR / name), *args, json_output=True
        )
        return code, data  # type: ignore[return-value]

    def test_full_chain_gates_pass_on_real_artifacts(self) -> None:
        """真实全流程产物在 feature/m1 上依次通过 13 道确定性门禁。"""
        code, data = self.run_shell_validator(
            "validate-intake.sh", "docs/spec/inputs/m1.json", "."
        )
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])

        code, data = self.run_json_script("scripts/intake-index.py", "check", "--repo", ".")
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])

        code, data = self.run_shell_validator(
            "validate-consensus.sh", "docs/spec/共识-order-m1.md"
        )
        self.assertEqual(code, 0, data)

        code, data = self.run_cmd(
            sys.executable,
            str(CONSENSUS_SCAN_SCRIPTS / "qitem_local.py"),
            "check",
            json_output=True,
        )
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])
        self.assertEqual(data["count"], 1)

        code, data = self.run_shell_validator(
            "validate-design.sh", "docs/design/M1-S1-order-m1-design.md"
        )
        self.assertEqual(code, 0, data)

        code, data = self.run_shell_validator(
            "validate-contract.sh",
            "docs/api/local-T-default-001-m1-api-contract.md",
            "docs/api/local-T-default-001-m1-openapi.yaml",
        )
        self.assertEqual(code, 0, data)

        code, data = self.run_shell_validator(
            "validate-record.sh", "docs/records/M1-S1-m1-record.md"
        )
        self.assertEqual(code, 0, data)

        for change in ("docs/spec/变更摘要.md", "docs/spec/变更摘要-order.md"):
            code, data = self.run_shell_validator("validate-change.sh", change)
            self.assertEqual(code, 0, data)

        code, data = self.run_json_script(
            "scripts/merge-readiness.py", "--repo", ".", "--slug", "m1"
        )
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])
        self.assertEqual(
            set(data["checks"]), {"design", "contract", "qa", "record"}
        )
        self.assertTrue(all(c["ok"] for c in data["checks"].values()))

        code, data = self.run_json_script(
            "scripts/pr-slug-gate.py", "--repo", ".", "--base", "main"
        )
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])

        code, data = self.run_json_script(
            "scripts/validate-workflow-consistency.py", "--repo", "."
        )
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])
        self.assertTrue(all(c["pass"] for c in data["checks"]))

        code, data = self.run_json_script("scripts/workflow-check.py", "--repo", ".")
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])

        code, out = self.run_cmd(
            sys.executable,
            str(LESSONS_SCRIPTS / "lessons_tool.py"),
            "lint",
            "--repo",
            ".",
        )
        self.assertEqual(code, 0, out)
        self.assertIn("LESSONS LINT OK", out)

        code, out = self.run_cmd(
            sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"
        )
        self.assertEqual(code, 0, out)
        self.assertIn("OK", out)

    def test_merge_readiness_blocks_without_frozen_design(self) -> None:
        """Design 未 frozen 时，交付就绪门禁必须阻断（防止未设计先开发/合并）。"""
        design = self.root / "docs/design/M1-S1-order-m1-design.md"
        text = design.read_text(encoding="utf-8")
        text, count = re.subn(
            r"(?m)^(\s*>?\s*[-*]?\s*(?:文档)?状态\s*[:：]\s*)frozen",
            r"\1draft",
            text,
            count=1,
        )
        self.assertEqual(count, 1)
        design.write_text(text, encoding="utf-8")
        code, data = self.run_json_script(
            "scripts/merge-readiness.py", "--repo", ".", "--slug", "m1"
        )
        self.assertEqual(code, 1, data)
        self.assertFalse(data["ok"])
        self.assertFalse(data["checks"]["design"]["ok"])

    def test_merge_readiness_blocks_without_delivery_verification(self) -> None:
        """实现记录缺「交付就绪核验（合并前）」通过结论时门禁必须阻断。"""
        record = self.root / "docs/records/M1-S1-m1-record.md"
        record.write_text(
            record.read_text(encoding="utf-8").replace(
                "### 交付就绪核验（合并前）", "### 待补核验"
            ),
            encoding="utf-8",
        )
        code, data = self.run_json_script(
            "scripts/merge-readiness.py", "--repo", ".", "--slug", "m1"
        )
        self.assertEqual(code, 1, data)
        self.assertFalse(data["checks"]["record"]["ok"])

    def test_intake_blocks_on_prd_hash_drift(self) -> None:
        """PRD 基线内容漂移时 intake 校验必须失败。"""
        prd = self.root / "docs/prd/2026-12-26-m1-prd.md"
        prd.write_text(prd.read_text(encoding="utf-8") + "\n额外一行\n", encoding="utf-8")
        code, data = self.run_shell_validator(
            "validate-intake.sh", "docs/spec/inputs/m1.json", "."
        )
        self.assertNotEqual(code, 0)
        self.assertIn("INTAKE_PRD_HASH", {v["code"] for v in data["violations"]})

    def test_consistency_blocks_on_rule_index_drift(self) -> None:
        """规则索引与共识不一致时跨产物一致性校验必须失败。"""
        index = self.root / "docs/spec/规则索引.md"
        index.write_text(
            index.read_text(encoding="utf-8").replace("| CON-R-m1-007 |", ""),
            encoding="utf-8",
        )
        code, data = self.run_json_script(
            "scripts/validate-workflow-consistency.py", "--repo", "."
        )
        self.assertNotEqual(code, 0)
        wf1 = next(c for c in data["checks"] if c["id"] == "WF-1")
        self.assertFalse(wf1["pass"])

    def test_pdf_prd_conversion_feeds_intake_baseline(self) -> None:
        """真实 PDF PRD 经内置转换 → accepted Markdown 基线 → validate-intake 通过。"""
        if not PDF_SOURCE.is_file():
            self.skipTest("missing PDF fixture")
        python = self._python_with_pdf_provider()
        if python is None:
            self.skipTest("PDF text/render provider unavailable")
        staging = self.tmp / "staging-p1"
        code, manifest = self.run_cmd(
            python,
            str(REPO_ROOT / "scripts/intake-convert.py"),
            "convert",
            "--input",
            str(PDF_SOURCE),
            "--kind",
            "prd",
            "--slug",
            "p1",
            "--out",
            str(staging),
            json_output=True,
        )
        self.assertEqual(code, 0, manifest)
        self.assertTrue(manifest["ok"])
        self.assertEqual(manifest["source_format"], "pdf")
        self.assertTrue(manifest["staging_only"])
        self.assertEqual(manifest["source_sha256"], sha256(PDF_SOURCE))
        staged_md = staging / "prd.md"
        staged_text = staged_md.read_text(encoding="utf-8")
        self.assertIn("优惠券核销", staged_text)
        self.assertIn("R1", staged_text)
        self.assertIn("ACC-1", staged_text)

        prd_rel = "docs/prd/2026-12-26-p1-prd.md"
        prd_dst = self.root / prd_rel
        shutil.copy2(staged_md, prd_dst)
        metadata = {
            "schema": 2,
            "slug": "p1",
            "module": "coupon",
            "title": "优惠券兑换（PDF PRD）",
            "source_mode": "external",
            "ui_impact": False,
            "review": {
                "required": False,
                "status": "not_required",
                "record": None,
                "round": 0,
            },
            "owners": {"pm": "zhangsan", "be": "lisi", "fe": "wangwu", "qa": "zhaoliu"},
            "acceptance": {
                "accepted_by": "zhangsan",
                "confirmed_at": "2026-12-26T00:00:00Z",
                "confirmation_ref": "pdf-conversion-e2e",
            },
            "baseline": {
                "prd": {
                    "kind": "external",
                    "path": prd_rel,
                    "source_url": str(PDF_SOURCE),
                    "source_tool": "file",
                    "source_version": "v1.0",
                    "source_fingerprint": manifest["source_sha256"],
                    "fetched_at": "2026-12-26T00:00:00Z",
                    "sha256": sha256(prd_dst),
                },
                "prototype": {
                    "status": "not_applicable",
                    "path": None,
                    "tool": "none",
                    "source_url": None,
                    "source_version": None,
                    "fetched_at": None,
                    "sha256": None,
                    "screens": [],
                },
            },
            "updated_at": "2026-12-26T00:00:00Z",
        }
        meta_path = self.root / "docs/spec/inputs/p1.json"
        meta_path.parent.mkdir(parents=True, exist_ok=True)
        meta_path.write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        code, data = self.run_shell_validator(
            "validate-intake.sh", "docs/spec/inputs/p1.json", "."
        )
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])


if __name__ == "__main__":
    unittest.main()
