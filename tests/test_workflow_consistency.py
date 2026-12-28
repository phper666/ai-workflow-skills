#!/usr/bin/env python3
"""工作流跨产物一致性校验测试。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "validate-workflow-consistency.py"


class WorkflowConsistencyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="workflow-consistency-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.write(
            "docs/spec/共识-订单-m1.md",
            "# 共识-订单-m1\n"
            "> 版本：v1.2 · 更新：2026-12-20 · 维护者：PM · 状态：已发布\n"
            + "".join(f"## {i}. 章节{i}\n" for i in range(1, 16)).replace(
                "## 8. 章节8\n",
                "## 8. 业务规则清单\n"
                "| 编号 | 规则描述 | 来源 | 当前结论 | 变更状态 |\n"
                "|:--|:--|:--|:--|:--|\n"
                "| CON-R-m1-001 | 库存不足返回 409 | PRD | 结论 | 稳定 |\n",
            ),
        )
        self.write(
            "docs/spec/规则索引.md",
            "# 规则索引\n| 编号 | 规则摘要 | 所属模块 | 共识文档版本 | 状态 |\n"
            "|:--|:--|:--|:--|:--|\n"
            "| CON-R-m1-001 | 库存不足 | 订单 | v1.2 | 稳定 |\n",
        )
        self.write(
            "docs/spec/变更摘要-订单.md",
            "# 业务规范变更日志（订单）\n## 2026-12-20 v1.2\n\n- 修订 CON-R-m1-001：库存不足。\n",
        )
        self.write(
            "docs/api/jira-DH-1-m1-api-contract.md",
            "# 契约\n- 共识文档：[共识-订单-m1.md](../spec/共识-订单-m1.md) @ v1.2（已发布）\n",
        )
        self.write(
            "docs/qa/DH-1-test-cases.md",
            "# QA\n| 共识文档 + 版本 | `docs/spec/共识-订单-m1.md @ v1.2` |\n",
        )
        self.write(
            "docs/design/DH-1-order-m1-design.md",
            "# 订单 Design Review 文档\n"
            "- 关联：docs/spec/共识-订单-m1.md；规则 CON-R-m1-001\n"
            "- 文档状态：frozen\n- 评审方式：团队决定不开会\n"
            "- 参考 lessons：lessons_checked: 0\n",
        )
        self.write(
            "docs/spec/q-items/Q-001.md",
            "# [Q-001][订单][m1][BE] 问题\n\n"
            "- 编号：Q-001\n- 问题：? \n- 优先级：P0\n- 待确认角色：PM\n"
            "- 共识版本：v1.0\n- 章节：§8\n- 规则编号：CON-R-m1-001\n"
            "- 状态：closed\n- 回答：结论：x\n  适用范围：y\n  生效时间：z\n- 回写位置：docs/spec/共识-订单-m1.md §8\n"
            "- 复核人：PM\n- 评论：\n"
            "  - 【回答】 PM 2026-12-20\n    结论：x\n"
            "  - 【复核】 PM 2026-12-20\n    通过\n"
            "  - 【回写确认】 PM 2026-12-20\n    已回写\n",
        )
        self.write(
            "docs/spec/影响清单-CON-R-m1-001.md",
            "# 影响清单（CON-R-m1-001 变更）\n\n"
            "| 受影响产物 | 路径/行 | 类型 | 处理方式 | 责任人 | 状态 |\n"
            "|:--|:--|:--|:--|:--|:--|\n"
            "| `docs/api/jira-DH-1-m1-api-contract.md` | `docs/api/jira-DH-1-m1-api-contract.md:2` | api | 已同步 | local-user | 已复核 |\n",
        )

    def write(self, rel: str, content: str) -> Path:
        path = self.tmp / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def run_check(self) -> tuple[int, dict]:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--repo", str(self.tmp)],
            capture_output=True,
            text=True,
        )
        return proc.returncode, json.loads(proc.stdout)

    def test_positive(self) -> None:
        code, data = self.run_check()
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])
        self.assertEqual(data["consensus_checked"], 1)
        self.assertTrue(all(check["pass"] for check in data["checks"]))

    def test_missing_package_document_reported(self) -> None:
        (self.tmp / "docs/qa/DH-1-test-cases.md").unlink()
        code, data = self.run_check()
        self.assertEqual(code, 1)
        by_id = {c["id"]: c for c in data["checks"]}
        self.assertFalse(by_id["WF-6"]["pass"])
        self.assertTrue(
            any("缺少QA 验收文档" in v for v in by_id["WF-6"]["violations"])
        )

    def test_mismatches_are_reported(self) -> None:
        self.write(
            "docs/spec/规则索引.md",
            "# 规则索引\n| CON-R-m1-001 | 库存不足 | 订单 | v1.1 | 稳定 |\n",
        )
        self.write(
            "docs/spec/变更摘要-订单.md",
            "# 业务规范变更日志（订单）\n## 2026-12-20 v1.1\n- CON-R-m1-001。\n",
        )
        self.write(
            "docs/api/jira-DH-1-m1-api-contract.md",
            "# 契约\n- 共识文档：[共识-订单-m1.md](../spec/共识-订单-m1.md) @ v1.1\n",
        )
        self.write(
            "docs/spec/q-items/Q-002.md",
            "# [Q-002][订单][m1][QA] 缺证据\n- 编号：Q-002\n- 状态：closed\n"
            "- 回答：\n- 评论：\n",
        )
        self.write(
            "docs/spec/影响清单-CON-R-m1-001.md",
            "# 影响清单（CON-R-m1-001 变更）\n\n"
            "| 受影响产物 | 路径/行 | 类型 | 处理方式 | 责任人 | 状态 |\n"
            "|:--|:--|:--|:--|:--|:--|\n"
            "| `docs/api/jira-DH-1-m1-api-contract.md` | `docs/api/jira-DH-1-m1-api-contract.md:2` | api | 待评估 | 待指派 | 待复核 |\n",
        )
        code, data = self.run_check()
        self.assertEqual(code, 1)
        self.assertFalse(data["ok"])
        by_id = {c["id"]: c for c in data["checks"]}
        self.assertFalse(by_id["WF-1"]["pass"])
        self.assertFalse(by_id["WF-2"]["pass"])
        self.assertFalse(by_id["WF-3"]["pass"])
        self.assertFalse(by_id["WF-4"]["pass"])
        self.assertFalse(by_id["WF-5"]["pass"])


    def test_scope_resolves_business_docs_and_alias(self) -> None:
        multi = self.tmp / "multi"
        shutil.copytree(self.tmp / "docs", multi / "cxg/docs")
        (multi / "团队成员目录.json").write_text(
            json.dumps({"schema": 1, "members": [
                {"id": "zhangsan", "name": "张三", "team": "产品", "capabilities": ["pm"], "accounts": {}, "status": "active"},
                {"id": "lisi", "name": "李四", "team": "后端", "capabilities": ["be"], "accounts": {}, "status": "active"},
                {"id": "wangwu", "name": "王五", "team": "前端", "capabilities": ["fe"], "accounts": {}, "status": "active"},
                {"id": "zhaoliu", "name": "赵六", "team": "QA", "capabilities": ["qa"], "accounts": {}, "status": "active"},
            ]}, ensure_ascii=False),
            encoding="utf-8",
        )
        team = (
            "# 团队配置\n- platform: local-file\n"
            "- ticket 载体: { idType: local-file, id: \"docs/spec/tickets\" }\n"
            "- q-item 载体: { idType: local-file, id: \"docs/spec/q-items\" }\n"
            "roles:\n  pm: [zhangsan]\n  be: [lisi]\n  fe: [wangwu]\n  qa: [zhaoliu]\n"
        )
        (multi / "cxg/docs/spec/团队配置.md").write_text(team, encoding="utf-8")
        (multi / "saas-mall/docs/spec").mkdir(parents=True)
        (multi / "saas-mall/docs/spec/团队配置.md").write_text(team, encoding="utf-8")
        (multi / "workflow.config.json").write_text(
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
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--repo", str(multi), "--scope", "CXG"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        data = json.loads(proc.stdout)
        self.assertTrue(data["ok"])
        self.assertEqual(data["scope"], "CXG")
        self.assertEqual(data["consensus_checked"], 1)
        self.assertEqual(Path(data["repo"]).resolve(), (multi / "cxg").resolve())

        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--repo", str(multi)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(json.loads(proc.stdout)["error"], "BUSINESS_REQUIRED")


if __name__ == "__main__":
    unittest.main()
