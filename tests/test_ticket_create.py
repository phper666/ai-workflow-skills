#!/usr/bin/env python3
"""local-file Task/Subtask/Bug ticket 确定性创建脚本测试。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "ticket_create.py"


class TicketCreateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="ticket-create-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.docs = self.tmp / "docs-repo"
        (self.docs / "docs/spec").mkdir(parents=True)
        (self.docs / "团队成员目录.json").write_text(
            json.dumps(
                {
                    "schema": 1,
                    "members": [
                        {
                            "id": "lisi",
                            "name": "李四",
                            "team": "后端",
                            "capabilities": ["be"],
                            "accounts": {"local-file": "lisi"},
                            "status": "active",
                        },
                        {
                            "id": "zhaoliu",
                            "name": "赵六",
                            "team": "QA",
                            "capabilities": ["qa"],
                            "accounts": {"local-file": "zhaoliu"},
                            "status": "active",
                        },
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        (self.docs / "docs/spec/团队配置.md").write_text(
            "# 团队配置\n\n## 项目载体\n"
            "- platform: local-file\n"
            '- ticket 载体: { idType: local-file, id: "docs/spec/tickets" }\n'
            '- q-item 载体: { idType: local-file, id: "docs/spec/q-items" }\n'
            "roles:\n  pm: [lisi]\n  be: [lisi]\n  fe: [lisi]\n  qa: [zhaoliu]\n",
            encoding="utf-8",
        )

    def run_create(self, *args: str) -> tuple[int, dict]:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "create", "--repo", str(self.docs), *args],
            capture_output=True,
            text=True,
        )
        try:
            data = json.loads(proc.stdout)
        except json.JSONDecodeError:
            data = {"raw": proc.stdout, "stderr": proc.stderr}
        return proc.returncode, data

    def test_task_preview_confirm_and_increment(self) -> None:
        code, data = self.run_create(
            "--type",
            "Task",
            "--module",
            "coupon",
            "--slug",
            "coupon-m1",
            "--title",
            "补接口日志",
            "--description",
            "记录请求 ID",
            "--acceptance",
            "日志含 traceId",
            "--assignee",
            "lisi",
        )
        self.assertEqual(code, 0, data)
        self.assertEqual(data["mode"], "preview")
        self.assertEqual(data["ticket"]["key"], "T-default-001")
        self.assertFalse((self.docs / "docs/spec/tickets").exists())

        code, data = self.run_create(
            "--type",
            "Task",
            "--module",
            "coupon",
            "--slug",
            "coupon-m1",
            "--title",
            "补接口日志",
            "--description",
            "记录请求 ID",
            "--acceptance",
            "日志含 traceId",
            "--assignee",
            "lisi",
            "--confirm",
        )
        self.assertEqual(code, 0, data)
        self.assertEqual(data["mode"], "created")
        path = self.docs / "docs/spec/tickets/T-default-001.md"
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        self.assertIn("[T-default-001][coupon][coupon-m1] 补接口日志", text)
        self.assertIn("- 类型：Task", text)
        self.assertIn("- 负责人：李四", text)
        self.assertEqual(data["readback"]["kind"], "Task")

        code, data = self.run_create(
            "--type",
            "Subtask",
            "--module",
            "coupon",
            "--slug",
            "coupon-m1",
            "--title",
            "补单测",
            "--parent",
            "T-default-001",
            "--confirm",
        )
        self.assertEqual(code, 0, data)
        self.assertEqual(data["ticket"]["key"], "T-default-002")
        self.assertIn(
            "- 父 ticket：T-default-001",
            (self.docs / "docs/spec/tickets/T-default-002.md").read_text(
                encoding="utf-8"
            ),
        )

    def test_bug_requires_fields_and_creates_bug_ticket(self) -> None:
        code, data = self.run_create(
            "--type", "Bug", "--module", "coupon", "--title", "金额计算错误"
        )
        self.assertEqual(code, 1)
        self.assertEqual(data["error"], "MISSING_BUG_FIELD")

        args = [
            "--type",
            "Bug",
            "--module",
            "coupon",
            "--title",
            "金额计算错误",
            "--environment",
            "staging",
            "--baseline",
            "0.0.83",
            "--repro",
            "叠加两张券下单",
            "--expected",
            "实付 10 元",
            "--actual",
            "实付 20 元",
            "--evidence",
            "logs/order-123.log",
            "--impact",
            "优惠券结算",
        ]
        code, data = self.run_create(*args)
        self.assertEqual(code, 0, data)
        self.assertEqual(data["mode"], "preview")
        self.assertFalse((self.docs / "docs/spec/tickets/T-default-001.md").exists())

        code, data = self.run_create(*args, "--confirm")
        self.assertEqual(code, 0, data)
        path = self.docs / "docs/spec/tickets/T-default-001.md"
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        for token in (
            "- 类型：Bug",
            "- 发现环境：staging",
            "- 发布基线：0.0.83",
            "- 复现步骤：叠加两张券下单",
            "- 期望结果：实付 10 元",
            "- 实际结果：实付 20 元",
            "- 证据：logs/order-123.log",
            "## 1. 背景与影响",
        ):
            self.assertIn(token, text)
        self.assertEqual(data["readback"]["kind"], "Bug")

    def test_unknown_assignee_rejected(self) -> None:
        code, data = self.run_create(
            "--type",
            "Task",
            "--module",
            "coupon",
            "--title",
            "x",
            "--assignee",
            "nobody",
        )
        self.assertEqual(code, 1)
        self.assertEqual(data["error"], "UNKNOWN_MEMBER")

    def test_parent_story_required_for_subtask_and_recorded(self) -> None:
        code, data = self.run_create(
            "--type",
            "Subtask",
            "--module",
            "coupon",
            "--title",
            "子任务缺父 Story",
        )
        self.assertEqual(code, 1)
        self.assertEqual(data["error"], "MISSING_PARENT_STORY")

        code, data = self.run_create(
            "--type",
            "Subtask",
            "--module",
            "coupon",
            "--title",
            "子任务挂父 Story",
            "--parent-story",
            "PROJ-12",
            "--confirm",
        )
        self.assertEqual(code, 0, data)
        self.assertEqual(data["ticket"]["parent_story"], "PROJ-12")
        text = (self.docs / "docs/spec/tickets/T-default-001.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("- 父 ticket：PROJ-12", text)

        code, data = self.run_create(
            "--type",
            "Bug",
            "--module",
            "coupon",
            "--title",
            "Bug 关联父 Story",
            "--environment",
            "staging",
            "--baseline",
            "0.0.83",
            "--repro",
            "复现",
            "--expected",
            "期望",
            "--actual",
            "实际",
            "--evidence",
            "logs/x.log",
            "--parent-story",
            "PROJ-12",
            "--confirm",
        )
        self.assertEqual(code, 0, data)
        self.assertEqual(data["ticket"]["parent_story"], "PROJ-12")
        self.assertIn(
            "- 父 ticket：PROJ-12",
            (self.docs / "docs/spec/tickets/T-default-002.md").read_text(
                encoding="utf-8"
            ),
        )


if __name__ == "__main__":
    unittest.main()
