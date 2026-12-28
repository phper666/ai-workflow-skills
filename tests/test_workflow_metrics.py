#!/usr/bin/env python3
"""workflow-metrics 轻量度量脚本测试。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "workflow-metrics.py"


class WorkflowMetricsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="workflow-metrics-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))

    def write(self, rel: str, content: str) -> Path:
        path = self.tmp / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def test_metrics_counts_artifacts_and_ratios(self) -> None:
        self.write(
            "docs/spec/共识-订单-m1.md",
            "# 共识\n| CON-R-m1-001 | a |\n| CON-R-m1-002 | b |\n",
        )
        self.write(
            "docs/spec/q-items/Q-001.md",
            "# Q-001\n- 状态：open\n",
        )
        self.write(
            "docs/spec/q-items/Q-002.md",
            "# Q-002\n- 状态：answered\n",
        )
        self.write(
            "docs/spec/q-items/Q-003.md",
            "# Q-003\n- 状态：closed\n",
        )
        self.write("docs/spec/影响清单-CON-R-m1-001.md", "# 影响清单\n")
        self.write("docs/api/jira-DH-1-m1-api-contract.md", "# 契约\n")
        self.write("docs/design/DH-1-order-m1-design.md", "# 设计\n")
        self.write("docs/records/DH-1-m1-record.md", "# 记录\n")
        self.write(
            "docs/qa/DH-1-test-cases.md",
            "| TC-m1-001 | a |\n| TC-m1-002 | b |\n| TC-m1-001 | dup |\n",
        )
        self.write("docs/lessons/2026-12-20-x-m1-lesson.md", "# lesson\n")
        self.write("src/a.js", "line1\nline2\nline3\nline4\n")
        self.write("tests/a.test.js", "t1\nt2\n")
        evidence = self.write(
            ".workflow/evidence/latest.json",
            json.dumps({"ok": True, "summary": {"total": 3, "passed": 3, "failed": 0}}),
        )
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--repo",
                str(self.tmp),
                "--check-evidence",
                ".workflow/evidence/latest.json",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertTrue(data["ok"])
        metrics = data["metrics"]
        self.assertEqual(metrics["rules"], 2)
        self.assertEqual(metrics["q_items"]["total"], 3)
        self.assertEqual(metrics["q_items"]["open"], 1)
        self.assertEqual(metrics["q_items"]["answered"], 1)
        self.assertEqual(metrics["q_items"]["closed"], 1)
        self.assertEqual(metrics["qa_cases"], 2)
        self.assertEqual(metrics["contracts"], 1)
        self.assertEqual(metrics["designs"], 1)
        self.assertEqual(metrics["records"], 1)
        self.assertEqual(metrics["impact_lists"], 1)
        self.assertEqual(metrics["lessons"], 1)
        self.assertEqual(metrics["code_lines"], 4)
        self.assertEqual(metrics["test_lines"], 2)
        self.assertIsNotNone(metrics["doc_to_code_ratio"])
        self.assertTrue(metrics["check_evidence"]["ok"])
        self.assertEqual(metrics["check_evidence"]["summary"]["passed"], 3)
        self.assertTrue(Path(evidence).is_file())


    def test_metrics_with_business_scope_and_hyphenated_ids(self) -> None:
        self.write(
            "multi/团队成员目录.json",
            json.dumps({"schema": 1, "members": [
                {"id": "zhangsan", "name": "张三", "team": "产品", "capabilities": ["pm"], "accounts": {}, "status": "active"},
                {"id": "lisi", "name": "李四", "team": "后端", "capabilities": ["be"], "accounts": {}, "status": "active"},
                {"id": "wangwu", "name": "王五", "team": "前端", "capabilities": ["fe"], "accounts": {}, "status": "active"},
                {"id": "zhaoliu", "name": "赵六", "team": "QA", "capabilities": ["qa"], "accounts": {}, "status": "active"},
            ]}, ensure_ascii=False),
        )
        team = (
            "# 团队配置\n- platform: local-file\n"
            "- ticket 载体: { idType: local-file, id: \"docs/spec/tickets\" }\n"
            "- q-item 载体: { idType: local-file, id: \"docs/spec/q-items\" }\n"
            "roles:\n  pm: [zhangsan]\n  be: [lisi]\n  fe: [wangwu]\n  qa: [zhaoliu]\n"
        )
        self.write(
            "multi/workflow.config.json",
            json.dumps(
                {
                    "businesses": {
                        "cxg": {"display_name": "CXG", "docs_root": "cxg", "aliases": ["CXG"]},
                        "saas-mall": {"display_name": "SaaS", "docs_root": "saas-mall"},
                    }
                },
                ensure_ascii=False,
            ),
        )
        self.write("multi/cxg/docs/spec/团队配置.md", team)
        self.write("multi/saas-mall/docs/spec/团队配置.md", team)
        self.write(
            "multi/cxg/docs/spec/共识-订单-coupon-m1.md",
            "# 共识\n| CON-R-coupon-m1-001 | a |\n| CON-R-coupon-m1-002 | b |\n",
        )
        self.write(
            "multi/cxg/docs/spec/q-items/Q-cxg-001.md",
            "# Q-cxg-001\n- 状态：closed\n",
        )
        self.write(
            "multi/cxg/docs/qa/T-001-coupon-m1-test-cases.md",
            "| TC-coupon-m1-001 | a |\n| TC-coupon-m1-002 | b |\n",
        )
        self.write(
            "multi/saas-mall/docs/spec/共识-支付-pay-m1.md",
            "# 共识\n| CON-R-pay-m1-001 | a |\n",
        )
        self.write(
            "multi/saas-mall/docs/spec/q-items/Q-saas-001.md",
            "# Q-saas-001\n- 状态：open\n",
        )
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--repo",
                str(self.tmp / "multi"),
                "--scope",
                "CXG",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["business"], "cxg")
        self.assertEqual(data["metrics"]["rules"], 2)
        self.assertEqual(data["metrics"]["consensus_docs"], 1)
        self.assertEqual(data["metrics"]["q_items"]["total"], 1)
        self.assertEqual(data["metrics"]["q_items"]["closed"], 1)
        self.assertEqual(data["metrics"]["qa_cases"], 2)

        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--repo", str(self.tmp / "multi"), "--scope", "nope"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(json.loads(proc.stdout)["error"], "UNKNOWN_BUSINESS")


if __name__ == "__main__":
    unittest.main()
