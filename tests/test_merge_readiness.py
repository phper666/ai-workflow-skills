#!/usr/bin/env python3
"""merge-readiness 交付就绪门禁测试（顺序 B：合并前核验、不执行 QA/不置 Done）。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "merge-readiness.py"


class MergeReadinessTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="merge-readiness-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "tester")
        self.write_base_docs()
        self.git("add", ".")
        self.git("commit", "-qm", "base")
        self.git("branch", "-M", "main")
        self.git("checkout", "-qb", "feature/m1")
        self.write_requirement_docs()

    def git(self, *args: str) -> None:
        subprocess.run(["git", "-C", str(self.tmp), *args], check=True)

    def write(self, rel: str, content: str) -> None:
        path = self.tmp / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def write_base_docs(self) -> None:
        self.write("README.md", "# demo\n")

    def write_requirement_docs(self) -> None:
        contract_sections = [
            "契约信息",
            "需求与共识追踪",
            "范围与非目标",
            "业务流程与状态",
            "接口清单",
            "Schema 与枚举",
            "接口详情",
            "联调与测试场景",
            "开放问题",
            "协调事项",
            "完成记录",
            "决策与踩坑",
            "变更记录",
            "自检记录",
        ]
        parts = ["# 订单接口契约"]
        for sec in contract_sections:
            parts.append(f"## {sec}")
            if sec == "契约信息":
                parts += ["- 状态：已冻结", "- 需求标识：m1"]
            elif sec == "需求与共识追踪":
                parts.append("- 规则编号：CON-R-m1-001")
            elif sec == "接口清单":
                parts += [
                    "| # | 状态 | 方法 | 路径 | 用途 | 权限 | 幂等 |",
                    "|:--|:--|:--|:--|:--|:--|:--|",
                    "| 1 | 已冻结 | POST | /api/v1/orders | 创建订单 | order:write | 见详情 |",
                ]
        self.write("docs/api/jira-DH-1-m1-api-contract.md", "\n".join(parts) + "\n")
        self.write(
            "docs/api/jira-DH-1-m1-openapi.yaml",
            "openapi: 3.0.3\ninfo: {title: Orders, version: '1.0'}\npaths:\n  /api/v1/orders:\n    post:\n      responses:\n        '201': {description: ok}\n",
        )
        self.write(
            "docs/design/DH-1-order-m1-design.md",
            "# 订单技术方案\n状态：frozen\n"
            "## 1. 背景与范围\n- CON-R-m1-001；参考 lessons: L-0001\n"
            "## 2. 架构决策（含备选）\n- A vs B\n"
            "## 3. 模块划分\n- order\n"
            "## 4. 关键机制实现形态\n- 幂等\n"
            "## 5. 工程基线\n- git/脚手架/测试框架\n"
            "## 6. 目录/工程结构\n- src\n"
            "## 7. 风险与对策\n- 风险\n"
            "评审机制：self-check\n",
        )
        self.write(
            "docs/qa/DH-1-m1-test-cases.md",
            "# QA 验收用例矩阵（DH-1 / m1）\n"
            "- 需求标识：m1\n- 契约冻结状态：已冻结\n\n"
            "| 用例 | 结果 |\n|:--|:--|\n| TC-m1-001 | 待执行 |\n\n"
            "## 覆盖矩阵\n- ACC-m1-01 → TC-m1-001\n",
        )
        self.write(
            "docs/records/DH-1-m1-record.md",
            "# DH-1 记录\n## 实现记录\n- 判级结论：复杂\n- 测试：node --test PASS\n"
            "- 工具检查状态：not_configured / not_run\n- 未验证风险：安全未在本地验证\n"
            "- lessons_checked: 1\n"
            "## 核验记录\n### 交付就绪核验（合并前）\n- 结论：通过\n- 偏差与残余风险：无\n",
        )

    def run_gate(self, *args: str) -> tuple[int, dict]:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--repo", str(self.tmp), *args],
            capture_output=True,
            text=True,
        )
        return proc.returncode, json.loads(proc.stdout)

    def test_feature_branch_ready_passes_before_qa_execution(self) -> None:
        code, data = self.run_gate("--branch", "feature/m1")
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])
        self.assertTrue(data["applicable"])
        self.assertEqual(data["slug"], "m1")
        self.assertEqual(data["checks"]["qa"]["path"], "docs/qa/DH-1-m1-test-cases.md")
        self.assertEqual(data["issues"], [])

    def test_missing_readiness_conclusion_fails(self) -> None:
        path = self.tmp / "docs/records/DH-1-m1-record.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace("- 结论：通过", "- 结论：待执行"),
            encoding="utf-8",
        )
        code, data = self.run_gate("--branch", "feature/m1")
        self.assertEqual(code, 1, data)
        self.assertFalse(data["ok"])
        self.assertFalse(data["checks"]["record"]["ok"])
        self.assertTrue(any("交付就绪核验" in issue for issue in data["issues"]))

    def test_draft_design_or_unfinalized_qa_fails(self) -> None:
        design = self.tmp / "docs/design/DH-1-order-m1-design.md"
        design.write_text(
            design.read_text(encoding="utf-8").replace("状态：frozen", "状态：draft"),
            encoding="utf-8",
        )
        qa = self.tmp / "docs/qa/DH-1-m1-test-cases.md"
        qa.write_text(
            qa.read_text(encoding="utf-8").replace(
                "契约冻结状态：已冻结", "契约冻结状态：待评审"
            ),
            encoding="utf-8",
        )
        code, data = self.run_gate("--branch", "feature/m1")
        self.assertEqual(code, 1, data)
        self.assertFalse(data["checks"]["design"]["ok"])
        self.assertFalse(data["checks"]["qa"]["ok"])
        self.assertTrue(any("frozen" in issue for issue in data["issues"]))

    def test_post_merge_qa_writeback_keeps_readiness_pass(self) -> None:
        """合并后 QA 回写（FAIL=0/BLOCKED=0 统计、状态改已执行）不得破坏就绪门禁复检。"""
        qa = self.tmp / "docs/qa/DH-1-m1-test-cases.md"
        qa.write_text(
            "> 状态：已执行（PR 合并后 test/staging 上线验收）\n"
            "> 依据：`docs/spec/共识-order-m1.md @ v1.1`；`docs/api/jira-DH-1-m1-api-contract.md`（frozen）\n\n"
            "| 用例 | 结果 |\n|:--|:--|\n| TC-m1-001 | PASS |\n\n"
            "## 覆盖矩阵\n- ACC-m1-01 → TC-m1-001\n\n"
            "## 统计\n- PASS：13 / FAIL：0 / BLOCKED：0\n",
            encoding="utf-8",
        )
        record = self.tmp / "docs/records/DH-1-m1-record.md"
        record.write_text(
            record.read_text(encoding="utf-8")
            + "\n### 上线验收（合并后）\n- 结论：通过\n- QA：PASS 13/13，FAIL=0，BLOCKED=0\n",
            encoding="utf-8",
        )
        code, data = self.run_gate("--branch", "feature/m1")
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])

    def test_readiness_verdict_fail_in_own_section_still_blocks(self) -> None:
        record = self.tmp / "docs/records/DH-1-m1-record.md"
        record.write_text(
            record.read_text(encoding="utf-8").replace("- 结论：通过", "- 结论：不通过（FAIL）"),
            encoding="utf-8",
        )
        code, data = self.run_gate("--branch", "feature/m1")
        self.assertEqual(code, 1, data)
        self.assertFalse(data["checks"]["record"]["ok"])

    def test_non_feature_branch_skips_gate(self) -> None:
        code, data = self.run_gate("--branch", "main")
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])
        self.assertFalse(data["applicable"])
        self.assertIn("非 feature", data["reason"])

    def test_explicit_slug_on_detached_head(self) -> None:
        code, data = self.run_gate("--branch", "HEAD", "--slug", "m1")
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])
        self.assertEqual(data["slug"], "m1")


if __name__ == "__main__":
    unittest.main()
