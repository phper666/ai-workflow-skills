#!/usr/bin/env python3
"""workflow-check 一键校验脚本测试。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "workflow-check.py"


class WorkflowCheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="workflow-check-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self._write_valid_artifacts()

    def write(self, rel: str, content: str) -> Path:
        path = self.tmp / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def _write_valid_artifacts(self) -> None:
        consensus = [
            "# 共识-订单-m1",
            "> 版本：v1.0 · 更新：2026-12-20 · 维护者：PM · 状态：已发布",
        ]
        titles = [
            "文档元信息",
            "文档结构总览",
            "领域术语表",
            "模块概述",
            "业务流程与状态机",
            "角色与权限矩阵",
            "字段业务定义",
            "业务规则清单",
            "枚举值与常量",
            "第三方对接",
            "未决项登记",
            "页面交互规范",
            "后端任务规范",
            "端差异汇总",
            "附录与版本记录",
        ]
        for idx, title in enumerate(titles, 1):
            consensus.append(f"## {idx}. {title}")
            if idx == 8:
                consensus.extend(
                    [
                        "| 编号 | 规则描述 | 来源 | 当前结论 | 变更状态 |",
                        "|:--|:--|:--|:--|:--|",
                        "| CON-R-m1-001 | 规则 | PRD | 结论 | 稳定 |",
                        "",
                        "### 验收标准（AC）",
                        "| 编号 | 验收标准（可测试） | 关联规则 | 来源 |",
                        "|:--|:--|:--|:--|",
                        "| ACC-m1-01 | 验收通过 | CON-R-m1-001 | PRD |",
                    ]
                )
        self.write("docs/spec/共识-订单-m1.md", "\n".join(consensus) + "\n")
        self.write(
            "docs/spec/规则索引.md",
            "# 规则索引\n| 编号 | 规则摘要 | 所属模块 | 共识文档版本 | 状态 |\n"
            "|:--|:--|:--|:--|:--|\n"
            "| CON-R-m1-001 | 规则 | 订单 | v1.0 | 稳定 |\n",
        )

        sections = [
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
        contract = ["# 报价接口契约"]
        for sec in sections:
            contract.append(f"## {sec}")
            if sec == "契约信息":
                contract.extend(["- 契约状态：已冻结", "- 接口形态：library"])
            elif sec == "需求与共识追踪":
                contract.append("- 规则编号：CON-R-m1-001（docs/spec/共识-订单-m1.md）")
            elif sec == "接口清单":
                contract.extend(
                    [
                        "| # | 状态 | 接口标识 | 入口/导出 | 用途 | 权限 | 幂等 |",
                        "|:--|:--|:--|:--|:--|:--|:--|",
                        "| 1 | 已冻结 | quoteOrder | src/quote.js#quoteOrder | 报价 | 无 | 纯函数 |",
                    ]
                )
        self.write("docs/api/lib-T-001-m1-api-contract.md", "\n".join(contract) + "\n")
        self.write(
            "docs/design/T-001-order-m1-design.md",
            "# 技术方案\n状态：frozen\n"
            "## 1. 背景与范围\n- 参考 lessons: 无\n- 关联 docs/spec/共识-订单-m1.md；规则 CON-R-m1-001\n"
            "## 2. 架构决策（含备选）\n- A vs B\n"
            "## 3. 模块划分\n- order\n"
            "## 4. 关键机制实现形态\n- 幂等\n"
            "## 5. 工程基线\n- git/脚手架/测试框架\n"
            "## 6. 目录/工程结构\n- src\n"
            "## 7. 风险与对策\n- 风险\n"
            "评审机制：self-check\n",
        )
        self.write(
            "docs/records/T-001-m1-record.md",
            "# T-001 记录\n## 实现记录\n- 判级结论：常规\n- 测试：PASS\n"
            "- 工具检查状态：not_configured\n- 未验证风险：无本地 lint\n"
            "- lessons_checked: 0\n## 核验记录\n- 核验结果：PASS\n",
        )
        self.write(
            "docs/qa/T-001-test-cases.md",
            "# QA 验收用例\n- 共识文档 + 版本：docs/spec/共识-订单-m1.md @ v1.0\n"
            "- 规则编号：CON-R-m1-001\n| TC-m1-001 | 基础场景 |\n",
        )
        self.write(
            "docs/spec/变更摘要.md",
            "# 业务规范变更日志（索引）\n"
            "| 日期 | 模块 | 规则# | 一句话 | 详情 |\n"
            "|:--|:--|:--|:--|:--|\n"
            "| 2026-12-20 | 订单 | CON-R-m1-001 | 新增规则 | 变更摘要-订单.md |\n",
        )
        self.write(
            "docs/spec/变更摘要-订单.md",
            "# 业务规范变更日志（订单）\n## 2026-12-20 v1.0\n- 新增 CON-R-m1-001：规则。\n",
        )

    def run_check(self, *args: str) -> tuple[int, dict]:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--repo", str(self.tmp), *args],
            capture_output=True,
            text=True,
        )
        return proc.returncode, json.loads(proc.stdout)

    def test_positive_auto_discovery_library_contract_and_evidence(self) -> None:
        code, data = self.run_check(
            "--skip-git",
            "--test-cmd",
            "true",
            "--evidence",
            ".workflow/evidence/latest.json",
        )
        self.assertEqual(code, 0, json.dumps(data, ensure_ascii=False))
        self.assertTrue(data["ok"])
        summary = data["summary"]
        self.assertEqual(summary["failed"], 0)
        self.assertEqual(summary["total"], summary["passed"])
        names = {check["name"] for check in data["checks"]}
        self.assertIn("consensus:docs/spec/共识-订单-m1.md", names)
        self.assertIn("contract:docs/api/lib-T-001-m1-api-contract.md", names)
        self.assertIn("design:docs/design/T-001-order-m1-design.md", names)
        self.assertIn("record:docs/records/T-001-m1-record.md", names)
        self.assertIn("change:docs/spec/变更摘要.md", names)
        self.assertIn("change:docs/spec/变更摘要-订单.md", names)
        self.assertIn("project-tests", names)
        contract_check = next(
            c for c in data["checks"] if c["name"].startswith("contract:")
        )
        self.assertEqual(
            contract_check["command"][2:], ["docs/api/lib-T-001-m1-api-contract.md"]
        )
        evidence = self.tmp / ".workflow/evidence/latest.json"
        self.assertTrue(evidence.is_file())
        self.assertEqual(json.loads(evidence.read_text(encoding="utf-8")), data)

    def test_scope_resolves_business_docs_directory(self) -> None:
        repo = self.tmp / "docs-repo"
        shutil.copytree(self.tmp / "docs", repo / "cxg" / "docs")
        (repo / "团队成员目录.json").write_text(
            json.dumps({"schema": 1, "members": [
                {"id": "zhangsan", "name": "张三", "team": "产品", "capabilities": ["pm"], "accounts": {}, "status": "active"},
                {"id": "lisi", "name": "李四", "team": "后端", "capabilities": ["be"], "accounts": {}, "status": "active"},
                {"id": "wangwu", "name": "王五", "team": "前端", "capabilities": ["fe"], "accounts": {}, "status": "active"},
                {"id": "zhaoliu", "name": "赵六", "team": "QA", "capabilities": ["qa"], "accounts": {}, "status": "active"},
            ]}, ensure_ascii=False),
            encoding="utf-8",
        )
        (repo / "cxg" / "docs" / "spec" / "团队配置.md").write_text(
            "# 团队配置\n\n## 项目载体\n"
            "- platform: local-file\n"
            '- ticket 载体: { idType: local-file, id: "docs/spec/tickets" }\n'
            '- q-item 载体: { idType: local-file, id: "docs/spec/q-items" }\n'
            "roles:\n  pm: [zhangsan]\n  be: [lisi]\n  fe: [wangwu]\n  qa: [zhaoliu]\n",
            encoding="utf-8",
        )
        (repo / "workflow.config.json").write_text(
            json.dumps(
                {
                    "businesses": {
                        "cxg": {
                            "display_name": "CXG",
                            "docs_root": "cxg",
                            "aliases": ["CXG"],
                        }
                    }
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--repo",
                str(repo),
                "--scope",
                "cxg",
                "--skip-git",
                "--skip-tests",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        data = json.loads(proc.stdout)
        self.assertTrue(data["ok"])
        self.assertEqual(data["scope"], "cxg")
        self.assertEqual(Path(data["repo"]).resolve(), (repo / "cxg").resolve())
        self.assertIn(
            "consensus:docs/spec/共识-订单-m1.md", {c["name"] for c in data["checks"]}
        )

    def test_failure_reports_violations_and_empty_repo_fails(self) -> None:
        consensus = self.tmp / "docs/spec/共识-订单-m1.md"
        consensus.write_text("# bad consensus\n", encoding="utf-8")
        code, data = self.run_check("--skip-git", "--skip-tests")
        self.assertEqual(code, 1)
        self.assertFalse(data["ok"])
        self.assertGreaterEqual(data["summary"]["failed"], 1)
        failed = [c for c in data["checks"] if not c["ok"]]
        codes = {v["code"] for c in failed for v in c.get("violations", [])}
        self.assertIn("CONSENSUS_SECTIONS", codes)

        empty = Path(tempfile.mkdtemp(prefix="workflow-check-empty-"))
        self.addCleanup(lambda: shutil.rmtree(empty, ignore_errors=True))
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--repo",
                str(empty),
                "--skip-git",
                "--skip-tests",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 1)
        data = json.loads(proc.stdout)
        self.assertIn(
            "NO_WORKFLOW_ARTIFACTS",
            {v["code"] for c in data["checks"] for v in c.get("violations", [])},
        )


if __name__ == "__main__":
    unittest.main()
