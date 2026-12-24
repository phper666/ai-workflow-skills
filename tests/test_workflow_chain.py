#!/usr/bin/env python3
"""全流程产物链测试（S02/S05/S07/S08/S09/S10/S11/S12 的确定性骨架校验）。

不是 live agent 行为 eval，但把共识→契约(CONS-02)→设计→记录→变更传播→范围收缩→lessons
串成一条真实文件链，保证各阶段校验器可组合、跨产物引用存在、未来场景套件有可复用基线。
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
VALIDATE_DIR = REPO_ROOT / "scripts" / "validate"
LESSONS_TOOL = (
    REPO_ROOT
    / "core/skills/phper666-teamflow-lesson-deposit"
    / "scripts"
    / "lessons_tool.py"
)
LESSONS_FIXTURE = (
    REPO_ROOT / "evals/workflow-behavior/fixtures/lessons-retrieval/docs/lessons"
)


class WorkflowChainTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="workflow-chain-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self._write_artifacts()

    def write(self, rel: str, content: str) -> Path:
        path = self.tmp / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def _write_artifacts(self) -> None:
        self.write(
            "docs/spec/共识-订单-m1.md",
            "# 共识-订单-m1\n"
            "> 版本：v1.2 · 更新：2026-12-18 · 维护者：PM · 状态：已发布\n"
            + "".join(f"## {i}. 章节{i}\n" for i in range(1, 16)).replace(
                "## 8. 章节8\n",
                "## 8. 业务规则清单\n"
                "| 编号 | 规则描述 | 来源 | 当前结论 | 变更状态 |\n"
                "|:--|:--|:--|:--|:--|\n"
                "| CON-R-m1-001 | 库存不足返回 409 | PRD | 结论 | 稳定 |\n\n"
                "### 验收标准（AC）\n"
                "| 编号 | 验收标准（可测试） | 关联规则 | 来源 |\n"
                "|:--|:--|:--|:--|\n"
                "| ACC-m1-01 | 库存不足返回 409 且不落库 | CON-R-m1-001 | PRD |\n",
            ),
        )
        self.write(
            "docs/spec/规则索引.md",
            "# 规则索引\n| CON-R-m1-001 | 库存不足返回 409 | 订单 | v1.2 | active |\n",
        )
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
            "## 1. 背景与范围\n- CON-R-m1-001；契约 docs/api/jira-DH-1-m1-api-contract.md；参考 lessons: L-0001\n"
            "## 2. 架构决策（含备选）\n- A vs B\n"
            "## 3. 模块划分\n- order\n"
            "## 4. 关键机制实现形态\n- 幂等\n"
            "## 5. 工程基线\n- git/脚手架/测试框架\n"
            "## 6. 目录/工程结构\n- src\n"
            "## 7. 风险与对策\n- 风险\n"
            "评审机制：self-check\n",
        )
        self.write(
            "docs/records/DH-1-m1-record.md",
            "# DH-1 记录\n## 实现记录\n- 判级结论：复杂\n- 测试：node --test PASS\n"
            "- 工具检查状态：not_configured / not_run\n- 未验证风险：安全未在本地验证\n"
            "- lessons_checked: 1\n## 核验记录\n- 核验结果：PASS\n",
        )
        self.write(
            "docs/spec/变更摘要.md",
            "# 业务规范变更日志（索引）\n"
            "| 日期 | 模块 | 规则# | 一句话 | 详情 |\n"
            "|:--|:--|:--|:--|:--|\n"
            "| 2026-12-18 | 订单 | CON-R-m1-001 | 库存不足返回 409 | 变更摘要-订单.md |\n",
        )
        self.write(
            "docs/spec/变更摘要-订单.md",
            "# 业务规范变更日志（订单）\n## 2026-12-18 v1.2\n"
            "- 新增 CON-R-m1-001：库存不足返回 409。\n",
        )
        self.write(
            "scope-event.json",
            json.dumps(
                {
                    "event": "scope_shrink",
                    "changes": ["去掉鉴权"],
                    "affected": {
                        "interfaces": ["POST /api/v1/orders"],
                        "schemas": ["Order"],
                        "error_scenarios": ["401/403"],
                        "tests": ["权限用例"],
                    },
                    "risks": ["未授权访问"],
                    "reverse_evidence": ["owner_id migration"],
                    "followup": "恢复鉴权",
                    "sensitive": True,
                    "confirmed": True,
                },
                ensure_ascii=False,
            ),
        )
        shutil.copytree(LESSONS_FIXTURE, self.tmp / "docs/lessons")

    def run_validator(self, script: str, *args: str) -> tuple[int, dict]:
        proc = subprocess.run(
            ["bash", str(VALIDATE_DIR / script), *args],
            capture_output=True,
            text=True,
        )
        return proc.returncode, json.loads(proc.stdout)

    def test_full_chain_validators_pass(self) -> None:
        stages = [
            ("validate-consensus.sh", str(self.tmp / "docs/spec/共识-订单-m1.md")),
            (
                "validate-contract.sh",
                str(self.tmp / "docs/api/jira-DH-1-m1-api-contract.md"),
                str(self.tmp / "docs/api/jira-DH-1-m1-openapi.yaml"),
            ),
            (
                "validate-design.sh",
                str(self.tmp / "docs/design/DH-1-order-m1-design.md"),
            ),
            ("validate-record.sh", str(self.tmp / "docs/records/DH-1-m1-record.md")),
            ("validate-change.sh", str(self.tmp / "docs/spec/变更摘要.md")),
            ("validate-change.sh", str(self.tmp / "docs/spec/变更摘要-订单.md")),
            ("validate-scope.sh", str(self.tmp / "scope-event.json")),
        ]
        for script, *args in stages:
            code, data = self.run_validator(script, *args)
            self.assertEqual(code, 0, f"{script}: {data.get('violations')}")

        # lessons lint + index check（S12 骨架）
        proc = subprocess.run(
            ["python3", str(LESSONS_TOOL), "lint", "--repo", str(self.tmp)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        proc = subprocess.run(
            ["python3", str(LESSONS_TOOL), "index", "--repo", str(self.tmp), "--check"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

        # 跨产物引用存在
        consensus = (self.tmp / "docs/spec/共识-订单-m1.md").read_text(encoding="utf-8")
        design = (self.tmp / "docs/design/DH-1-order-m1-design.md").read_text(
            encoding="utf-8"
        )
        record = (self.tmp / "docs/records/DH-1-m1-record.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("CON-R-m1-001", consensus)
        self.assertIn("CON-R-m1-001", design)
        self.assertIn("jira-DH-1-m1-api-contract.md", design)
        self.assertIn("PASS", record)

    def test_chain_rejects_broken_contract_cons02(self) -> None:
        yaml_path = self.tmp / "docs/api/jira-DH-1-m1-openapi.yaml"
        yaml_path.write_text(
            "openapi: 3.0.3\ninfo: {title: Orders, version: '1.0'}\npaths:\n  /api/v1/other:\n    get:\n      responses:\n        '200': {description: ok}\n",
            encoding="utf-8",
        )
        code, data = self.run_validator(
            "validate-contract.sh",
            str(self.tmp / "docs/api/jira-DH-1-m1-api-contract.md"),
            str(yaml_path),
        )
        self.assertNotEqual(code, 0)
        codes = {v["code"] for v in data["violations"]}
        self.assertIn("CONS_02_MD_ONLY", codes)
        self.assertIn("CONS_02_YAML_ONLY", codes)


if __name__ == "__main__":
    unittest.main()
