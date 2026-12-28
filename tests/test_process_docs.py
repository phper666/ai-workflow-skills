#!/usr/bin/env python3
"""研发流程文档（原有 / AI 嵌入）与 SOP 文件存在性与关键内容测试。"""

from __future__ import annotations

import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


class ProcessDocsTests(unittest.TestCase):
    def read(self, rel: str) -> str:
        path = REPO_ROOT / rel
        self.assertTrue(path.is_file(), f"missing {rel}")
        return path.read_text(encoding="utf-8")

    def test_original_and_ai_embedded_flow_docs_exist(self) -> None:
        files = [
            "docs/process/README.md",
            "docs/process/original/需求开发流程.md",
            "docs/process/original/BUG修复流程.md",
            "docs/process/ai-embedded/需求开发流程.md",
            "docs/process/ai-embedded/BUG修复流程.md",
            "docs/process/ai-embedded/多项目文档仓目录建议.md",
        ]
        for rel in files:
            self.read(rel)
        for rel in files[1:5]:
            self.assertIn("```mermaid", self.read(rel), rel)
        self.assertIn("patch.x", self.read("docs/process/original/BUG修复流程.md"))
        embedded = self.read("docs/process/ai-embedded/需求开发流程.md")
        self.assertIn("Design-first", embedded)
        self.assertIn("Design Review 文档 frozen", embedded)
        self.assertIn("契约 frozen", embedded)
        for token in ("Phase 0.9", "ticket_ai.py", "workflow.config.json", "phper666-teamflow-bugfix", "Python 3.10+"):
            self.assertIn(token, embedded)
        html = self.read("docs/ai-team-workflow.html")
        for token in (
            "15 skills",
            "接入初始化",
            "Phase 0.9",
            "workflow.config.json",
            "ticket_ai.py",
            "phper666-teamflow-bugfix",
            "Design-first",
            "产物目录",
        ):
            self.assertIn(token, html)
        layout = self.read("docs/process/ai-embedded/多项目文档仓目录建议.md")
        self.assertIn("_shared", layout)
        self.assertIn("docs/spec/团队配置.md", layout)
        self.assertIn("不要分 `modules/` 目录", layout)
        self.assertIn("modules/<module>", layout)
        readme = self.read("README.md")
        self.assertIn("docs/process/README.md", readme)
        self.assertIn("Python 3", readme)
        self.assertIn("契约复核怎么用", readme)
        self.assertIn("以 FE 角色复核", readme)
        self.assertIn("以 QA 角色复核", readme)
        self.assertIn("ensure-python.sh", readme)

        mode_doc = self.read(
            "docs/process/ai-embedded/Design-first与Contract-first.md"
        )
        self.assertIn("```mermaid", mode_doc)
        self.assertIn("Contract-first", mode_doc)
        self.assertIn("新增接口 + 原有接口内改逻辑", mode_doc)
        audit = self.read(
            "docs/process/ai-embedded/命名与ID冲突审计.md"
        )
        self.assertIn("Q-001", audit)
        self.assertIn("T-001", audit)
        self.assertIn("CON-R-", audit)
        plan = self.read("docs/process/待实现计划.md")
        self.assertIn("产品 ticket + BE/FE/QA 子任务 AI 自动创建", plan)
        self.assertIn("推荐 A", plan)
        self.assertIn("Python 3.10+", plan)
        self.assertIn("多业务线 Jira 映射", plan)
        self.assertIn("后端/前端开发规范模板", plan)
        self.assertIn("不计划", plan)
        self.assertIn("ensure-python.sh", plan)

    def test_review_and_ticket_sops_exist(self) -> None:
        sop = self.read(
            "core/skills/phper666-teamflow-story-to-contract/references/contract-review-sop.md"
        )
        for token in (
            "BE 作者自检",
            "独立 BE / 架构师",
            "FE 复核 Prompt",
            "QA 复核 Prompt",
            "verdict",
            "两轮",
        ):
            self.assertIn(token, sop)
        ticket = self.read(
            "core/skills/phper666-teamflow-story-to-contract/references/ticket-ai-sop.md"
        )
        for token in (
            "产品需求 ticket",
            "BE/FE/QA 子任务",
            "createItem",
            "回读",
            "防重复",
            "当前实现状态",
            "ticket_automation",
            "close_ticket: never",
        ):
            self.assertIn(token, ticket)
        story = self.read(
            "core/skills/phper666-teamflow-story-to-contract/SKILL.md"
        )
        self.assertIn("contract-review-sop.md", story)
        self.assertIn("ticket-ai-sop.md", story)
        bugflow = self.read("docs/process/ai-embedded/BUG修复流程.md")
        self.assertIn("不是直接指派给 AI", bugflow)
        for token in ("phper666-teamflow-bugfix", "patch_version.py", "人工"):
            self.assertIn(token, bugflow)
        review = self.read(
            "core/skills/phper666-teamflow-story-to-contract/references/contract-review-sop.md"
        )
        self.assertIn("不需要手动复制 prompt", review)

    def test_workflow_setup_documents_local_file_carrier_and_sop_preserves_readiness(self) -> None:
        setup = self.read("core/skills/phper666-teamflow-workflow-setup/SKILL.md")
        self.assertIn("platform: local-file", setup)
        self.assertIn("idType: local-file", setup)
        self.assertNotIn("adapters/setup.md", setup)
        sop = self.read(
            "core/skills/phper666-teamflow-story-to-contract/references/delivery-verification-sop.md"
        )
        self.assertIn("不得用「已执行」替换掉定稿标记", sop)
        self.assertIn("不得覆盖或改写已有", sop)


if __name__ == "__main__":
    unittest.main()
