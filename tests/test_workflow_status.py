#!/usr/bin/env python3
"""workflow-status 只读阶段汇总脚本测试。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "workflow_status.py"


class WorkflowStatusTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="workflow-status-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        docs = self.tmp / "docs-repo"
        (docs / "docs/spec/inputs").mkdir(parents=True)
        (docs / "docs/spec/q-items").mkdir(parents=True)
        (docs / "docs/spec/tickets").mkdir(parents=True)
        (docs / "docs/api").mkdir(parents=True)
        (docs / "docs/design").mkdir(parents=True)
        (docs / "docs/qa").mkdir(parents=True)
        (docs / "docs/records").mkdir(parents=True)
        (docs / "团队成员目录.json").write_text(
            json.dumps({"schema": 1, "members": []}), encoding="utf-8"
        )
        (docs / "docs/spec/团队配置.md").write_text(
            "# 团队配置\n\n## 项目载体\n"
            "- platform: local-file\n"
            '- ticket 载体: { idType: local-file, id: "docs/spec/tickets" }\n'
            '- q-item 载体: { idType: local-file, id: "docs/spec/q-items" }\n'
            "roles:\n  pm: [pm]\n  be: [be]\n  fe: [fe]\n  qa: [qa]\n",
            encoding="utf-8",
        )
        self.docs = docs
        (docs / "docs/spec/inputs/req-a.json").write_text(
            json.dumps(
                {
                    "schema": 2,
                    "slug": "req-a",
                    "module": "coupon",
                    "title": "需求A",
                    "acceptance": {"status": "accepted"},
                    "ticket": {"platform": "local-file", "short_id": "T-default-001"},
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        (docs / "docs/spec/共识-coupon-req-a.md").write_text(
            "# 共识-coupon-req-a\n\n> 版本：v1.0 · 状态：已发布\n",
            encoding="utf-8",
        )
        (docs / "docs/spec/tickets/T-default-001.md").write_text(
            "# [T-default-001][coupon][req-a] 需求A\n\n"
            "- 编号：T-default-001\n- 模块：coupon\n- 需求标识：req-a\n"
            "- 状态：Verify\n",
            encoding="utf-8",
        )
        (docs / "docs/api/coupon-req-a-api-contract.md").write_text(
            "- 契约状态：已冻结\n共识-coupon-req-a.md\n", encoding="utf-8"
        )
        (docs / "docs/design/T-default-001-coupon-req-a-design.md").write_text(
            "- 文档状态：frozen\n共识-coupon-req-a.md\n", encoding="utf-8"
        )
        (docs / "docs/qa/T-default-001-req-a-test-cases.md").write_text(
            "共识-coupon-req-a.md\n", encoding="utf-8"
        )
        (docs / "docs/records/T-default-001-record.md").write_text(
            "## 实现记录\n\n## 核验记录\n", encoding="utf-8"
        )

        (docs / "docs/spec/inputs/req-b.json").write_text(
            json.dumps(
                {"schema": 2, "slug": "req-b", "module": "coupon", "title": "需求B"},
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        (docs / "docs/spec/共识-coupon-req-b.md").write_text(
            "# 共识-coupon-req-b\n\n> 版本：v0.1 · 状态：草稿\n",
            encoding="utf-8",
        )
        (docs / "docs/spec/q-items/Q-001.md").write_text(
            "# [Q-001][coupon][req-b][BE] 规则待定\n\n"
            "- 编号：Q-001\n- 优先级：P0\n- 状态：open\n",
            encoding="utf-8",
        )
        (docs / "docs/spec/inputs/req-c.json").write_text(
            json.dumps(
                {"schema": 2, "slug": "req-c", "module": "coupon", "title": "需求C"},
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    def run_status(self, *args: str) -> tuple[int, dict]:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--repo", str(self.docs), *args],
            capture_output=True,
            text=True,
        )
        return proc.returncode, json.loads(proc.stdout)

    def test_lists_all_requirements_with_stage_and_blockers(self) -> None:
        code, data = self.run_status("--json")
        self.assertEqual(code, 0, data)
        reqs = {r["slug"]: r for b in data["businesses"] for r in b["requirements"]}
        self.assertEqual(set(reqs), {"req-a", "req-b", "req-c"})
        self.assertEqual(reqs["req-a"]["stage"], "交付就绪核验 / 上线验收（Verify）")
        self.assertEqual(reqs["req-a"]["ticket_status"], "Verify")
        self.assertEqual(reqs["req-b"]["stage"], "共识 / 扫描阶段")
        self.assertTrue(any("P0 Q-item open=1" in b for b in reqs["req-b"]["blockers"]))
        self.assertEqual(reqs["req-c"]["stage"], "需求输入 / 待建共识")
        self.assertEqual(data["local_bindings"], {})

    def test_filters_slug_and_reads_markdown_summary(self) -> None:
        code, data = self.run_status("--slug", "req-b", "--json")
        self.assertEqual(code, 0, data)
        reqs = [r for b in data["businesses"] for r in b["requirements"]]
        self.assertEqual([r["slug"] for r in reqs], ["req-b"])
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--repo", str(self.docs)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        for token in ("req-a", "req-b", "req-c", "交付就绪核验", "共识 / 扫描阶段", "| 业务 |"):
            self.assertIn(token, proc.stdout)
        self.assertIn("default / docs-repo", proc.stdout)


if __name__ == "__main__":
    unittest.main()
