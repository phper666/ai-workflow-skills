#!/usr/bin/env python3
"""模板内容一致性与引用正确性测试（共识/契约/AC/OpenAPI 规则）。"""

from __future__ import annotations

import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def read(rel: str) -> str:
    return (REPO_ROOT / rel).read_text(encoding="utf-8")


class TemplateConsistencyTests(unittest.TestCase):
    def test_consensus_template_has_ac_nfr_and_appendix(self) -> None:
        text = read(
            "core/skills/phper666-teamflow-consensus-doc/references/模板-共识文档.md"
        )
        self.assertIn("### 验收标准（AC）", text)
        self.assertIn("ACC-{需求标识}-01", text)
        self.assertIn("### 非功能与数据合规约束（按需）", text)
        self.assertIn("数据保留/删除/归档", text)
        self.assertIn("子需求清单", text)
        self.assertEqual(
            [int(n) for n in __import__("re").findall(r"(?m)^##\s+(\d+)\.", text)],
            list(range(1, 16)),
        )

    def test_contract_template_metadata_and_platform_neutral(self) -> None:
        text = read(
            "core/skills/phper666-teamflow-story-to-contract/references/api-contract-template.md"
        )
        self.assertIn("工作项（Story/Task）", text)
        self.assertIn("共识文档：", text)
        self.assertIn("PRD / 原型：", text)
        self.assertIn("兼容性/废弃策略：", text)
        self.assertNotIn("Jira Story", text)
        self.assertNotIn("过程叙述留 Jira", text)
        self.assertNotIn("CON-AC001", text)
        self.assertNotIn("ACC-001", text)
        self.assertIn("ACC-m1-01", text)
        self.assertIn("library/cli", text)
        self.assertIn("上线验收（合并后）填写", text)

    def test_qa_template_uses_slugged_ac_ids(self) -> None:
        text = read(
            "core/skills/phper666-teamflow-story-to-contract/references/qa-test-cases-template.md"
        )
        self.assertIn("ACC-m1-01", text)
        self.assertNotIn("ACC-001", text)

    def test_consensus_section_refs_use_section_15(self) -> None:
        for rel in (
            "core/skills/phper666-teamflow-consensus-doc/SKILL.md",
            "core/skills/phper666-teamflow-consensus-scan/references/qitem-lifecycle.md",
            "core/templates/AGENTS.global.md",
        ):
            text = read(rel)
            self.assertNotIn("§14", text, rel)
        self.assertIn(
            "§15", read("core/skills/phper666-teamflow-consensus-doc/SKILL.md")
        )

    def test_openapi_minimum_rules_present(self) -> None:
        text = read(
            "core/skills/phper666-teamflow-story-to-contract/references/generation-rules.md"
        )
        self.assertIn("## OpenAPI 最小结构（HTTP）", text)
        self.assertIn("openapi: 3.x", text)
        self.assertIn("components.schemas", text)
        self.assertIn("responses", text)


if __name__ == "__main__":
    unittest.main()
