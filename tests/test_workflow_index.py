#!/usr/bin/env python3
"""workflow-index 生成与漂移校验测试。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "workflow-index.py"
TEAM_CONFIG = (
    "# 团队配置\n\n## 项目载体\n"
    "- platform: local-file\n"
    "- ticket 载体: { idType: local-file, id: \"docs/spec/tickets\" }\n"
    "- q-item 载体: { idType: local-file, id: \"docs/spec/q-items\" }\n"
    "roles:\n  pm: [zhangsan]\n  be: [lisi]\n  fe: [wangwu]\n  qa: [zhaoliu]\n"
)


class WorkflowIndexTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="workflow-index-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.write(
            "docs/spec/共识-coupon-m1.md",
            "# 共识-coupon-m1\n> 版本：v1.2 · 更新：2026-12-20 · 状态：已发布\n"
            "| CON-R-m1-001 | 规则 |\n",
        )
        self.write(
            "docs/api/t-001-m1-api-contract.md",
            "# 契约\n- 契约状态：已冻结\n引用 共识-coupon-m1.md\n",
        )
        self.write(
            "docs/design/T-001-coupon-m1-design.md",
            "# 设计\n- 文档状态：frozen\n引用 共识-coupon-m1.md\n",
        )
        self.write(
            "docs/qa/T-001-test-cases.md",
            "# QA\n引用 共识-coupon-m1.md\n| TC-m1-001 |\n",
        )
        self.write(
            "docs/records/T-001-m1-record.md",
            "# 记录\n引用 共识-coupon-m1.md\n## 实现记录\n## 核验记录\n",
        )

    def write(self, rel: str, content: str) -> Path:
        path = self.tmp / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def run_cmd(self, *args: str) -> tuple[int, dict]:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True,
            text=True,
        )
        return proc.returncode, json.loads(proc.stdout)

    def test_build_and_check_single_repo(self) -> None:
        code, data = self.run_cmd("build", "--repo", str(self.tmp))
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])
        self.assertEqual(data["requirements"], 1)
        index_text = (self.tmp / "_index/requirements.json").read_text(encoding="utf-8")
        self.assertNotIn(str(self.tmp), index_text)
        index = json.loads(index_text)
        biz = index["businesses"][0]
        self.assertEqual(biz["business_id"], "default")
        req = biz["requirements"][0]
        self.assertEqual((req["module"], req["slug"]), ("coupon", "m1"))
        self.assertEqual(req["consensus"]["version"], "1.2")
        self.assertEqual(req["consensus"]["status"], "已发布")
        self.assertEqual(req["contracts"][0]["status"], "已冻结")
        self.assertEqual(req["designs"][0]["status"], "frozen")
        self.assertEqual(len(req["qa"]), 1)
        self.assertEqual(len(req["records"]), 1)
        md = (self.tmp / "_index/README.md").read_text(encoding="utf-8")
        self.assertIn("业务：default", md)
        self.assertIn("| coupon | m1 | v1.2 | 已发布 |", md)

        code, check = self.run_cmd("check", "--repo", str(self.tmp))
        self.assertEqual(code, 0, check)

        # 文档集合变化 -> check 报告漂移
        self.write(
            "docs/qa/T-001-extra-test-cases.md",
            "# QA\n新增引用 共识-coupon-m1.md\n",
        )
        code, check = self.run_cmd("check", "--repo", str(self.tmp))
        self.assertEqual(code, 1)
        self.assertFalse(check["ok"])
        self.assertTrue(any("内容漂移" in e for e in check["errors"]))

        code, rebuilt = self.run_cmd("build", "--repo", str(self.tmp))
        self.assertEqual(code, 0)
        code, check2 = self.run_cmd("check", "--repo", str(self.tmp))
        self.assertEqual(code, 0)

    def test_build_multi_business_with_scope(self) -> None:
        root = self.tmp / "docs-repo"
        (root / "cxg/docs/spec").mkdir(parents=True)
        (root / "saas-mall/docs/spec").mkdir(parents=True)
        (root / "团队成员目录.json").write_text(
            json.dumps({"schema": 1, "members": [
                {"id": "zhangsan", "name": "张三", "team": "产品", "capabilities": ["pm"], "accounts": {}, "status": "active"},
                {"id": "lisi", "name": "李四", "team": "后端", "capabilities": ["be"], "accounts": {}, "status": "active"},
                {"id": "wangwu", "name": "王五", "team": "前端", "capabilities": ["fe"], "accounts": {}, "status": "active"},
                {"id": "zhaoliu", "name": "赵六", "team": "QA", "capabilities": ["qa"], "accounts": {}, "status": "active"},
            ]}, ensure_ascii=False),
            encoding="utf-8",
        )
        (root / "workflow.config.json").write_text(
            json.dumps(
                {
                    "businesses": {
                        "cxg": {"display_name": "CXG", "docs_root": "cxg", "aliases": ["CXG"]},
                        "saas-mall": {"display_name": "SaaS 商城", "docs_root": "saas-mall"},
                    }
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        for biz in ("cxg", "saas-mall"):
            (root / biz / "docs/qa").mkdir(parents=True, exist_ok=True)
            (root / biz / "docs/spec/团队配置.md").write_text(TEAM_CONFIG, encoding="utf-8")
            (root / biz / "docs/spec/共识-coupon-m1.md").write_text(
                "# 共识-coupon-m1\n> 版本：v1.0 · 更新：2026-12-21 · 状态：已发布\n",
                encoding="utf-8",
            )
            (root / biz / "docs/qa/T-001-test-cases.md").write_text(
                "# QA\n引用 共识-coupon-m1.md\n", encoding="utf-8"
            )
        code, data = self.run_cmd("build", "--repo", str(root))
        self.assertEqual(code, 0, data)
        self.assertEqual(data["businesses"], ["cxg", "saas-mall"])
        index = json.loads((root / "_index/requirements.json").read_text(encoding="utf-8"))
        self.assertEqual(
            [b["business_id"] for b in index["businesses"]], ["cxg", "saas-mall"]
        )
        self.assertEqual(
            index["businesses"][0]["requirements"][0]["qa"],
            ["cxg/docs/qa/T-001-test-cases.md"],
        )

        out = self.tmp / "scoped-index"
        code, data = self.run_cmd(
            "build", "--repo", str(root), "--scope", "CXG", "--out-dir", str(out)
        )
        self.assertEqual(code, 0, data)
        self.assertEqual(data["businesses"], ["cxg"])
        scoped = json.loads((out / "requirements.json").read_text(encoding="utf-8"))
        self.assertEqual(len(scoped["businesses"]), 1)
        self.assertEqual(scoped["businesses"][0]["business_id"], "cxg")


if __name__ == "__main__":
    unittest.main()
