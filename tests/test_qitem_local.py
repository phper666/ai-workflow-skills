#!/usr/bin/env python3
"""local-file Q-item CLI 测试。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (
    REPO_ROOT / "core/skills/phper666-teamflow-consensus-scan/scripts/qitem_local.py"
)


class QItemLocalTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="qitem-local-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))

    def run_cli(self, *args: str) -> tuple[int, dict]:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--repo", str(self.tmp), *args],
            capture_output=True,
            text=True,
        )
        return proc.returncode, json.loads(proc.stdout)

    def create_one(self, qid: str | None = None) -> tuple[int, dict]:
        args = [
            "create",
            "--module",
            "coupon",
            "--req",
            "m1",
            "--view",
            "BE",
            "--answer-role",
            "PM",
            "--title",
            "门槛口径未定",
            "--question",
            "minSpend 按原价还是优惠后金额？",
            "--priority",
            "P0",
            "--consensus-version",
            "v1.0",
            "--section",
            "§8",
            "--rule",
            "CON-R-m1-004",
        ]
        if qid:
            args += ["--id", qid]
        return self.run_cli(*args)

    def test_create_auto_id_and_lifecycle_flow(self) -> None:
        code, created = self.create_one()
        self.assertEqual(code, 0, created)
        self.assertEqual(created["id"], "Q-001")
        path = Path(created["file"])
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        self.assertIn("# [Q-001][coupon][m1][BE] 门槛口径未定", text)
        self.assertIn("- 状态：open", text)
        self.assertIn("- 关联 Story：—", text)

        code, created2 = self.create_one()
        self.assertEqual(code, 0)
        self.assertEqual(created2["id"], "Q-002")

        code, answered = self.run_cli(
            "answer",
            "--id",
            "Q-001",
            "--conclusion",
            "按适用小计原价比较",
            "--scope",
            "coupon m1 门槛判定",
            "--effective",
            "共识 v1.1（2026-12-20）",
            "--by",
            "PM",
            "--date",
            "2026-12-20",
        )
        self.assertEqual(code, 0, answered)
        text = path.read_text(encoding="utf-8")
        self.assertIn("- 状态：answered", text)
        self.assertIn("结论：按适用小计原价比较", text)
        self.assertIn("【回答】 PM 2026-12-20", text)

        code, reviewed = self.run_cli(
            "review", "--id", "Q-001", "--by", "PM", "--date", "2026-12-20"
        )
        self.assertEqual(code, 0, reviewed)
        self.assertIn("- 状态：pending_review", path.read_text(encoding="utf-8"))
        self.assertIn("- 复核人：PM", path.read_text(encoding="utf-8"))

        code, closed = self.run_cli(
            "close",
            "--id",
            "Q-001",
            "--by",
            "PM",
            "--date",
            "2026-12-20",
            "--location",
            "docs/spec/共识-coupon-m1.md §8",
        )
        self.assertEqual(code, 0, closed)
        text = path.read_text(encoding="utf-8")
        self.assertIn("- 状态：closed", text)
        self.assertIn("【回写确认】 PM 2026-12-20", text)
        self.assertIn("docs/spec/共识-coupon-m1.md §8", text)

        code, checked = self.run_cli("check")
        self.assertEqual(code, 0, checked)
        self.assertTrue(checked["ok"])
        self.assertEqual(checked["count"], 2)

        code, listed = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertEqual(listed["count"], 2)
        statuses = {row["id"]: row["status"] for row in listed["items"]}
        self.assertEqual(statuses, {"Q-001": "closed", "Q-002": "open"})

    def test_project_prefix_ids_avoid_cross_project_collisions(self) -> None:
        code, first = self.run_cli(
            "create",
            "--id-prefix",
            "cxg",
            "--module",
            "coupon",
            "--req",
            "m1",
            "--view",
            "BE",
            "--answer-role",
            "PM",
            "--title",
            "CXG 问题",
            "--question",
            "问题描述",
            "--consensus-version",
            "v1.0",
        )
        self.assertEqual(code, 0, first)
        self.assertEqual(first["id"], "Q-cxg-001")
        code, second = self.run_cli(
            "create",
            "--id-prefix",
            "cxg",
            "--module",
            "coupon",
            "--req",
            "m1",
            "--view",
            "QA",
            "--answer-role",
            "PM",
            "--title",
            "CXG 问题 2",
            "--question",
            "问题描述 2",
            "--consensus-version",
            "v1.0",
        )
        self.assertEqual(code, 0, second)
        self.assertEqual(second["id"], "Q-cxg-002")
        # 另一个项目同短号不冲突
        code, other = self.run_cli(
            "create",
            "--id-prefix",
            "saas-mall",
            "--module",
            "coupon",
            "--req",
            "m1",
            "--view",
            "FE",
            "--answer-role",
            "PM",
            "--title",
            "SAAS 问题",
            "--question",
            "问题描述 SAAS",
            "--consensus-version",
            "v1.0",
        )
        self.assertEqual(code, 0, other)
        self.assertEqual(other["id"], "Q-saas-mall-001")
        code, legacy = self.run_cli(
            "create",
            "--module",
            "coupon",
            "--req",
            "m1",
            "--view",
            "BE",
            "--answer-role",
            "PM",
            "--title",
            "无前缀问题",
            "--question",
            "问题描述 legacy",
            "--consensus-version",
            "v1.0",
        )
        self.assertEqual(code, 0, legacy)
        self.assertEqual(legacy["id"], "Q-001")

        code, answered = self.run_cli(
            "answer",
            "--id",
            "Q-cxg-001",
            "--conclusion",
            "结论",
            "--scope",
            "CXG",
            "--effective",
            "v1.1",
        )
        self.assertEqual(code, 0, answered)
        code, reviewed = self.run_cli("review", "--id", "Q-cxg-001")
        self.assertEqual(code, 0, reviewed)
        code, closed = self.run_cli("close", "--id", "Q-cxg-001")
        self.assertEqual(code, 0, closed)
        code, checked = self.run_cli("check")
        self.assertEqual(code, 0, checked)
        self.assertEqual(checked["count"], 4)

    def test_state_machine_and_duplicate_guards(self) -> None:
        code, _ = self.create_one("Q-010")
        self.assertEqual(code, 0)
        code, data = self.create_one("Q-010")
        self.assertEqual(code, 1)
        self.assertIn("已存在", data["error"])

        code, data = self.run_cli("review", "--id", "Q-010", "--date", "2026-12-20")
        self.assertEqual(code, 1)
        self.assertIn("需先 answered", data["error"])
        code, data = self.run_cli("close", "--id", "Q-010", "--date", "2026-12-20")
        self.assertEqual(code, 1)
        self.assertIn("需先 pending_review", data["error"])

    def test_create_with_parent_story(self) -> None:
        code, with_story = self.run_cli(
            "create",
            "--module",
            "coupon",
            "--req",
            "m1",
            "--view",
            "BE",
            "--answer-role",
            "PM",
            "--title",
            "关联 Story 的 Q-item",
            "--question",
            "x",
            "--consensus-version",
            "v1.0",
            "--parent-story",
            "PROJ-12",
            "--id",
            "Q-099",
        )
        self.assertEqual(code, 0, with_story)
        self.assertEqual(with_story["parent_story"], "PROJ-12")
        self.assertIn(
            "- 关联 Story：PROJ-12",
            Path(with_story["file"]).read_text(encoding="utf-8"),
        )

    def test_batch_create_and_check_detects_missing_answer(self) -> None:
        batch = self.tmp / "items.json"
        batch.write_text(
            json.dumps(
                [
                    {
                        "id": "Q-020",
                        "module": "coupon",
                        "req": "m1",
                        "view": "QA",
                        "answer_role": "PM",
                        "title": "取整规则未定",
                        "question": "half-up 还是 floor？",
                        "priority": "P1",
                        "consensus_version": "v1.0",
                        "rule": "CON-R-m1-005",
                    },
                    {
                        "module": "coupon",
                        "req": "m1",
                        "view": "BE",
                        "answer_role": "PM",
                        "title": "输出排序未定",
                        "question": "rejectedCoupons 如何排序？",
                        "priority": "P1",
                        "consensus_version": "v1.0",
                        "rule": "CON-R-m1-008",
                    },
                ],
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        code, data = self.run_cli("create-batch", "--json", str(batch))
        self.assertEqual(code, 0, data)
        self.assertEqual(data["count"], 2)
        self.assertEqual([i["id"] for i in data["items"]], ["Q-020", "Q-021"])

        bad = self.tmp / "docs/spec/q-items/Q-030.md"
        bad.write_text(
            "# [Q-030][coupon][m1][BE] 状态不一致\n"
            "- 编号：Q-030\n- 问题：x\n- 优先级：P1\n- 待确认角色：PM\n"
            "- 共识版本：v1.0\n- 章节：§8\n- 规则编号：CON-R-m1-001\n"
            "- 状态：closed\n- 回答：\n- 回写位置：§8\n- 复核人：\n- 评论：\n",
            encoding="utf-8",
        )
        code, checked = self.run_cli("check")
        self.assertEqual(code, 1)
        codes = {v["code"] for v in checked["violations"]}
        self.assertIn("ANSWER_MISSING", codes)
        self.assertIn("REVIEW_MISSING", codes)
        self.assertIn("WRITEBACK_MISSING", codes)


if __name__ == "__main__":
    unittest.main()
