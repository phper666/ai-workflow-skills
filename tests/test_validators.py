#!/usr/bin/env python3
"""D3 确定性校验器测试（正/负样例）。"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
VALIDATE_DIR = REPO_ROOT / "scripts" / "validate"


class ValidatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="validators-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))

    def write(self, name: str, content: str) -> Path:
        path = self.tmp / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def run_validator(self, script: str, *args: str) -> tuple[int, dict]:
        proc = subprocess.run(
            ["bash", str(VALIDATE_DIR / script), *args],
            capture_output=True,
            text=True,
        )
        return proc.returncode, json.loads(proc.stdout)

    def consensus_doc(self, duplicate_rule: bool = False) -> str:
        lines = [
            "# 共识-订单-m1",
            "> 版本：v1.0 · 更新：2026-12-18 · 维护者：PM · 状态：已发布",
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
            lines.append(f"## {idx}. {title}")
            if idx == 8:
                lines.extend(
                    [
                        "| 编号 | 规则描述 | 来源 | 当前结论 | 变更状态 |",
                        "|:--|:--|:--|:--|:--|",
                        "| CON-R-m1-001 | 库存不足返回 409 | PRD | 结论 | 稳定 |",
                    ]
                )
                if duplicate_rule:
                    lines.append("| CON-R-m1-001 | 重复规则 | PRD | 结论 | 稳定 |")
                lines.extend(
                    [
                        "",
                        "### 验收标准（AC）",
                        "| 编号 | 验收标准（可测试） | 关联规则 | 来源 |",
                        "|:--|:--|:--|:--|",
                        "| ACC-m1-01 | 库存不足返回 409 且不落库 | CON-R-m1-001 | PRD |",
                    ]
                )
        return "\n".join(lines) + "\n"

    def test_consensus_positive_and_negative(self) -> None:
        path = self.write("共识-订单-m1.md", self.consensus_doc())
        code, data = self.run_validator("validate-consensus.sh", str(path))
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])

        bad = self.write(
            "bad.md",
            self.consensus_doc(duplicate_rule=True).replace("## 15. ", "## 14. "),
        )
        code, data = self.run_validator("validate-consensus.sh", str(bad))
        self.assertNotEqual(code, 0)
        codes = {v["code"] for v in data["violations"]}
        self.assertIn("CONSENSUS_SECTIONS", codes)
        self.assertIn("CONSENSUS_RULE_DUPLICATE", codes)

        missing_ac = self.write(
            "missing-ac.md",
            self.consensus_doc().replace(
                "| ACC-m1-01 | 库存不足返回 409 且不落库 | CON-R-m1-001 | PRD |\n", ""
            ),
        )
        code, data = self.run_validator("validate-consensus.sh", str(missing_ac))
        self.assertNotEqual(code, 0)
        self.assertIn("CONSENSUS_ACCEPTANCE", {v["code"] for v in data["violations"]})

        bad_ac = self.write(
            "bad-ac.md",
            self.consensus_doc().replace("ACC-m1-01", "ACC--1"),
        )
        code, data = self.run_validator("validate-consensus.sh", str(bad_ac))
        self.assertNotEqual(code, 0)
        self.assertIn("CONSENSUS_AC_FORMAT", {v["code"] for v in data["violations"]})

    def contract_md(self) -> str:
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
        parts = ["# 订单接口契约"]
        for sec in sections:
            parts.append(f"## {sec}")
            if sec == "契约信息":
                parts.extend(["- 状态：已冻结", "- 需求标识：m1"])
            elif sec == "接口清单":
                parts.extend(
                    [
                        "| # | 状态 | 方法 | 路径 | 用途 | 权限 | 幂等 |",
                        "|:--|:--|:--|:--|:--|:--|:--|",
                        "| 1 | 已冻结 | POST | /api/v1/orders | 创建订单 | order:write | 见详情 |",
                    ]
                )
        return "\n".join(parts) + "\n"

    def test_contract_positive_and_negative(self) -> None:
        md = self.write("contract.md", self.contract_md())
        yaml = self.write(
            "openapi.yaml",
            "openapi: 3.0.3\ninfo: {title: Orders, version: '1.0'}\npaths:\n  /api/v1/orders:\n    post:\n      responses:\n        '201': {description: ok}\n",
        )
        code, data = self.run_validator("validate-contract.sh", str(md), str(yaml))
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])

        yaml_bad = self.write(
            "bad-openapi.yaml",
            "openapi: 3.0.3\ninfo: {title: Orders, version: '1.0'}\npaths:\n  /api/v1/other:\n    get:\n      responses:\n        '200': {description: ok}\n",
        )
        code, data = self.run_validator("validate-contract.sh", str(md), str(yaml_bad))
        self.assertNotEqual(code, 0)
        codes = {v["code"] for v in data["violations"]}
        self.assertIn("CONS_02_MD_ONLY", codes)
        self.assertIn("CONS_02_YAML_ONLY", codes)

        yaml_method_bad = self.write(
            "method-bad.yaml",
            "openapi: 3.0.3\ninfo: {title: Orders, version: '1.0'}\npaths:\n  /api/v1/orders:\n    get:\n      responses:\n        '200': {description: ok}\n",
        )
        code, data = self.run_validator(
            "validate-contract.sh", str(md), str(yaml_method_bad)
        )
        self.assertNotEqual(code, 0)
        self.assertIn(
            "CONS_02_METHOD_MISMATCH", {v["code"] for v in data["violations"]}
        )

        yaml_missing_info = self.write(
            "missing-info.yaml",
            "openapi: 3.0.3\npaths:\n  /api/v1/orders:\n    post:\n      responses:\n        '201': {description: ok}\n",
        )
        code, data = self.run_validator(
            "validate-contract.sh", str(md), str(yaml_missing_info)
        )
        self.assertNotEqual(code, 0)
        self.assertIn("OPENAPI_INFO", {v["code"] for v in data["violations"]})

        md_unfrozen = self.write(
            "unfrozen-row.md",
            self.contract_md().replace(
                "| 1 | 已冻结 | POST | /api/v1/orders |",
                "| 1 | 受阻(Q-001) | POST | /api/v1/orders |",
            ),
        )
        code, data = self.run_validator(
            "validate-contract.sh", str(md_unfrozen), str(yaml)
        )
        self.assertNotEqual(code, 0)
        self.assertIn("CONTRACT_FROZEN_ROW", {v["code"] for v in data["violations"]})

    def test_contract_library_positive_and_negative(self) -> None:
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
        parts = ["# 优惠券报价契约"]
        for sec in sections:
            parts.append(f"## {sec}")
            if sec == "契约信息":
                parts.extend(
                    ["- 契约状态：已冻结", "- 接口形态：library（本地 ESM 纯函数）"]
                )
            elif sec == "接口清单":
                parts.extend(
                    [
                        "| # | 状态 | 接口标识 | 入口/导出 | 用途 | 权限 | 幂等 |",
                        "|:--|:--|:--|:--|:--|:--|:--|",
                        "| 1 | 已冻结 | quoteOrder | src/coupon-engine.js#quoteOrder | 报价 | 无 | 纯函数 |",
                    ]
                )
        md = self.write("library-contract.md", "\n".join(parts) + "\n")
        code, data = self.run_validator("validate-contract.sh", str(md))
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])

        bad_row = self.write(
            "library-unfrozen.md",
            md.read_text(encoding="utf-8").replace(
                "| 1 | 已冻结 | quoteOrder |", "| 1 | 受阻(Q-001) | quoteOrder |"
            ),
        )
        code, data = self.run_validator("validate-contract.sh", str(bad_row))
        self.assertNotEqual(code, 0)
        self.assertIn("CONTRACT_FROZEN_ROW", {v["code"] for v in data["violations"]})

        bad_entry = self.write(
            "library-bad-entry.md",
            md.read_text(encoding="utf-8").replace(
                "| src/coupon-engine.js#quoteOrder |", "|  |"
            ),
        )
        code, data = self.run_validator("validate-contract.sh", str(bad_entry))
        self.assertNotEqual(code, 0)
        self.assertIn("CONTRACT_ENTRY", {v["code"] for v in data["violations"]})

        bad_kind = self.write(
            "library-bad-kind.md",
            md.read_text(encoding="utf-8").replace(
                "- 接口形态：library（本地 ESM 纯函数）", "- 接口形态：grpc"
            ),
        )
        code, data = self.run_validator("validate-contract.sh", str(bad_kind))
        self.assertNotEqual(code, 0)
        self.assertIn("CONTRACT_KIND", {v["code"] for v in data["violations"]})

    def design_doc(self) -> str:
        return (
            "# 订单技术方案\n"
            "状态：frozen\n"
            "## 1. 背景与范围\n- 参考 lessons: 无\n"
            "## 2. 架构决策（含备选）\n- 方案 A vs B\n"
            "## 3. 模块划分\n- order/payment\n"
            "## 4. 关键机制实现形态\n- 幂等\n"
            "## 5. 工程基线\n- git/脚手架/测试框架\n"
            "## 6. 目录/工程结构\n- src\n"
            "## 7. 风险与对策\n- 风险\n"
            "评审机制：self-check\n"
        )

    def test_design_positive_and_negative(self) -> None:
        path = self.write("DH-20-order-m1-design.md", self.design_doc())
        code, data = self.run_validator("validate-design.sh", str(path))
        self.assertEqual(code, 0, data)
        template_style = self.write(
            "DH-21-order-m1-design.md",
            self.design_doc().replace(
                "状态：frozen", "> 状态：frozen（评审通过·冻结，可进实现）"
            ),
        )
        code, data = self.run_validator("validate-design.sh", str(template_style))
        self.assertEqual(code, 0, data)
        bad = self.write(
            "bad-design.md",
            self.design_doc()
            .replace("## 3. 模块划分", "## 3. 模块")
            .replace("评审机制：self-check", ""),
        )
        code, data = self.run_validator("validate-design.sh", str(bad))
        self.assertNotEqual(code, 0)
        codes = {v["code"] for v in data["violations"]}
        self.assertIn("DESIGN_SECTION", codes)
        self.assertIn("DESIGN_REVIEW_RECORD", codes)

    def test_design_review_template_positive_and_negative(self) -> None:
        template_doc = (
            "# 优惠券报价 Design Review 文档\n\n"
            "## 0. 评审信息\n- 判级：复杂；触发原因：多分支资金计算\n"
            "- 文档状态：frozen\n- 评审方式：团队决定不开会\n- 评审结论：通过\n"
            "- 参考 lessons：lessons_checked: 0\n"
            "## 1. 背景与目标\n- 目标\n"
            "## 2. 现状与问题\n- 现状\n"
            "## 3. 方案设计\n### 3.1 总体方案与流程图\n- 方案 + Mermaid 图\n"
            "### 3.2 数据库表字段设计\n- 不适用（纯内存计算）\n"
            "### 3.3 API 接口与数据结构\n- library 接口 quoteOrder\n"
            "### 3.4 关键流程与边界\n- 状态/异常\n"
            "### 3.5 依赖服务与上下游\n- 不适用\n"
            "### 3.6 权限、安全、兼容性\n- 无鉴权\n"
            "### 3.7 回滚方案\n- 回退代码\n"
            "### 3.8 工程约束与基线\n- git/脚手架/测试框架\n"
            "## 4. 备选方案与取舍\n- A vs B\n"
            "## 5. 测试与验收重点\n- 单测\n"
            "## 6. 风险与未决问题\n- 风险\n"
            "## 7. 评审问题与行动项\n- 无\n"
            "## 8. Design Review 会议记录\n- 团队决定不开会\n"
            "## 9. 变更记录\n- 初稿\n"
        )
        path = self.write("T-001-coupon-m1-design.md", template_doc)
        code, data = self.run_validator("validate-design.sh", str(path))
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])

        bad = self.write(
            "T-002-coupon-m1-design.md",
            template_doc.replace("- 文档状态：frozen", "- 文档状态：draft").replace(
                "## 1. 背景与目标", "## 1. 说明"
            ),
        )
        code, data = self.run_validator("validate-design.sh", str(bad))
        self.assertNotEqual(code, 0)
        self.assertIn("DESIGN_SECTION", {v["code"] for v in data["violations"]})

        missing_db = self.write(
            "T-003-coupon-m1-design.md",
            template_doc.replace("### 3.2 数据库表字段设计", "### 3.2 表结构"),
        )
        code, data = self.run_validator("validate-design.sh", str(missing_db))
        self.assertNotEqual(code, 0)
        self.assertIn("DESIGN_SECTION", {v["code"] for v in data["violations"]})

    def test_consensus_accepts_hyphenated_slug_rule_ids(self) -> None:
        doc = self.consensus_doc().replace("CON-R-m1-001", "CON-R-coupon-m1-001")
        path = self.write("共识-订单-m1.md", doc)
        code, data = self.run_validator("validate-consensus.sh", str(path))
        self.assertEqual(code, 0, data)
        bad = self.write(
            "bad-rule.md",
            self.consensus_doc().replace("CON-R-m1-001", "CON-R--001"),
        )
        code, data = self.run_validator("validate-consensus.sh", str(bad))
        self.assertNotEqual(code, 0)
        self.assertIn("CONSENSUS_RULE_FORMAT", {v["code"] for v in data["violations"]})

    def test_record_positive_and_negative(self) -> None:
        good = self.write(
            "DH-1-record.md",
            "# DH-1 记录\n## 实现记录\n- 判级结论：常规\n- 测试：node --test PASS\n"
            "- 工具检查状态：not_configured / not_run\n- 未验证风险：安全未在本地验证\n"
            "- lessons_checked: 0\n## 核验记录\n- 核验结果：PASS\n",
        )
        code, data = self.run_validator("validate-record.sh", str(good))
        self.assertEqual(code, 0, data)
        bad = self.write("bad-record.md", "# bad\n## 实现记录\n- 判级结论：常规\n")
        code, data = self.run_validator("validate-record.sh", str(bad))
        self.assertNotEqual(code, 0)
        codes = {v["code"] for v in data["violations"]}
        self.assertIn("RECORD_VERIFY_SECTION", codes)
        self.assertIn("RECORD_TOOLS", codes)

    def test_change_positive_and_negative(self) -> None:
        l1 = self.write(
            "变更摘要.md",
            "# 业务规范变更日志（索引）\n| 日期 | 模块 | 规则# | 一句话 | 详情 |\n"
            "|:--|:--|:--|:--|:--|\n| 2026-12-18 | 订单 | CON-R-m1-001 | 新增规则 | 变更摘要-订单.md |\n",
        )
        code, data = self.run_validator("validate-change.sh", str(l1))
        self.assertEqual(code, 0, data)
        l2 = self.write(
            "变更摘要-订单.md",
            "# 业务规范变更日志（订单）\n## 2026-12-18 v1.1\n- 新增 CON-R-m1-001：规则\n",
        )
        code, data = self.run_validator("validate-change.sh", str(l2))
        self.assertEqual(code, 0, data)
        bad = self.write(
            "bad-change.md", "# 业务规范变更日志（订单）\n- 缺少版本和编号\n"
        )
        code, data = self.run_validator("validate-change.sh", str(bad))
        self.assertNotEqual(code, 0)
        codes = {v["code"] for v in data["violations"]}
        self.assertIn("CHANGE_VERSION", codes)
        self.assertIn("CHANGE_RULE_ID", codes)

    def test_scope_positive_and_negative(self) -> None:
        payload = {
            "event": "scope_shrink",
            "changes": ["去掉鉴权"],
            "affected": {
                "interfaces": ["POST /orders"],
                "schemas": ["Order"],
                "error_scenarios": ["401/403"],
                "tests": ["auth cases"],
            },
            "risks": ["未授权访问"],
            "reverse_evidence": ["owner_id migration"],
            "followup": "补齐 owner 校验后恢复鉴权",
            "sensitive": True,
            "confirmed": True,
        }
        good = self.write("scope-good.json", json.dumps(payload, ensure_ascii=False))
        code, data = self.run_validator("validate-scope.sh", str(good))
        self.assertEqual(code, 0, data)
        payload["confirmed"] = False
        bad = self.write("scope-bad.json", json.dumps(payload, ensure_ascii=False))
        code, data = self.run_validator("validate-scope.sh", str(bad))
        self.assertNotEqual(code, 0)
        self.assertIn("SCOPE_CONFIRM", {v["code"] for v in data["violations"]})


if __name__ == "__main__":
    unittest.main()
