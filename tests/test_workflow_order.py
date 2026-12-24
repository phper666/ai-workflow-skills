#!/usr/bin/env python3
"""Design-first 流程顺序与实现前置门禁文案一致性测试。"""

from __future__ import annotations

import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def read(rel: str) -> str:
    return (REPO_ROOT / rel).read_text(encoding="utf-8")


class WorkflowOrderTests(unittest.TestCase):
    def test_skills_encode_design_first_and_frozen_gate(self) -> None:
        tech = read("core/skills/phper666-teamflow-tech-design/SKILL.md")
        self.assertIn("Design-first（默认）", tech)
        self.assertIn("Contract-first（可选）", tech)
        self.assertIn("所有产品需求", tech)
        self.assertIn("开发前", tech)
        self.assertIn("已冻结", tech)
        self.assertNotIn("契约冻结后、实现前", tech)

        story = read("core/skills/phper666-teamflow-story-to-contract/SKILL.md")
        self.assertIn("Design-first", story)
        self.assertIn("Contract-first", story)
        self.assertIn("Design Review 文档与契约必须均为 frozen/已冻结", story)
        self.assertIn("不进入实现子任务创建", story)

        impl = read("core/skills/phper666-teamflow-implement-discipline/SKILL.md")
        self.assertIn("Design Review 文档已 frozen 且契约已冻结", impl)

        consensus = read("core/skills/phper666-teamflow-consensus-doc/SKILL.md")
        self.assertIn("Design-first", consensus)
        self.assertIn("开发前 Design 文档与契约均须 frozen", consensus)

        template = read(
            "core/skills/phper666-teamflow-tech-design/references/design-review-template.md"
        )
        self.assertIn("Design-first", template)
        self.assertIn("Contract-first", template)
        self.assertIn("进入开发前 Design Review 文档与契约均须 frozen", template)

    def test_global_template_and_docs_use_design_first_order(self) -> None:
        agents = read("core/templates/AGENTS.global.md")
        self.assertIn("team-workflow:begin v26", agents)
        self.assertIn("实现前置 Gate（Design Review + 契约冻结", agents)
        self.assertIn("开发前 Design Review 文档与契约文档必须均", agents)
        self.assertIn("Design-first", agents)

        role = read("docs/团队AI研发工作流-角色使用手册.md")
        self.assertIn("Design-first", role)
        self.assertIn("开发开始前 Design Review 文档与契约均须 frozen/已冻结", role)

        landing = read("docs/团队AI研发工作流-落地启动文档.md")
        self.assertIn("Design Review 技术方案", landing)
        self.assertIn("Design Review 文档 + 契约均 frozen", landing)

        spec = read("docs/团队AI研发工作流-Skill规格文档.md")
        self.assertIn("Design-first", spec)
        self.assertNotIn("契约冻结后、实现前", spec)

        setup = read("core/skills/phper666-teamflow-workflow-setup/SKILL.md")
        self.assertIn("Design-first", setup)
        self.assertIn("design-review-template.md", setup)
        self.assertIn("所有产品需求必产共识/契约/QA/Design Review 四件套", setup)

        html = read("docs/ai-team-workflow.html")
        self.assertIn("Design-first", html)
        self.assertIn("所有产品需求", html)

    def test_design_path_uses_prd_slug_everywhere(self) -> None:
        for rel in (
            "core/templates/AGENTS.global.md",
            "docs/快速上手.md",
            "core/skills/phper666-teamflow-tech-design/SKILL.md",
        ):
            text = read(rel)
            self.assertIn("docs/design/<id>-<module>-{prd_slug}-design.md", text, rel)
            self.assertNotIn("docs/design/<id>-<module>-design.md", text, rel)

    def test_order_b_readiness_before_merge_and_done_after_acceptance(self) -> None:
        git_pr = read("core/skills/phper666-git-pr/SKILL.md")
        self.assertIn("顺序 B", git_pr)
        self.assertIn("交付就绪核验", git_pr)
        self.assertIn("ticket 保持 Verify", git_pr)
        self.assertIn("merge-readiness.py", git_pr)
        self.assertNotIn("顺序 A", git_pr)

        sop = read(
            "core/skills/phper666-teamflow-story-to-contract/references/delivery-verification-sop.md"
        )
        self.assertIn("阶段一：交付就绪核验（合并前", sop)
        self.assertIn("阶段二：上线验收（合并后", sop)
        self.assertIn("不执行 QA 环境用例", sop)
        self.assertIn("Verify 移 Done", sop)
        self.assertNotIn("顺序 A", sop)

        flow = read("docs/process/ai-embedded/需求开发流程.md")
        self.assertIn("交付就绪核验（合并前", flow)
        self.assertIn("merge-readiness + slug gate", flow)
        self.assertIn("上线验收回写", flow)
        self.assertIn("Verify→Done", flow)

        ticket_sop = read(
            "core/skills/phper666-teamflow-story-to-contract/references/ticket-ai-sop.md"
        )
        self.assertIn("Done 仅允许从 Verify", ticket_sop)
        self.assertIn("上线验收通过", ticket_sop)

        policy = read(
            "core/skills/phper666-teamflow-consensus-doc/references/多版本策略.md"
        )
        self.assertIn("fix/<ticket-key>", policy)
        self.assertIn("hotfix/<ticket-key>", policy)
        self.assertNotIn("my-opencode-stack", policy)

    def test_active_docs_do_not_claim_old_three_layer_or_order_a_gate(self) -> None:
        paths = [
            "README.md",
            "docs/快速上手.md",
            "docs/团队AI研发工作流-Skill规格文档.md",
            "docs/团队AI研发工作流-平台一致性与验收标准.md",
            "docs/团队AI研发工作流-角色使用手册.md",
            "docs/团队AI研发工作流-落地启动文档.md",
            "docs/process/ai-embedded/需求开发流程.md",
            "core/templates/AGENTS.global.md",
            "core/skills/phper666-git-pr/SKILL.md",
            "core/skills/phper666-teamflow-story-to-contract/SKILL.md",
            "core/skills/phper666-git-worktree/SKILL.md",
        ]
        for rel in paths:
            text = read(rel)
            self.assertNotIn("三层核验", text, rel)
            self.assertNotIn("交付核验（设计/契约/PRD 三层）", text, rel)
            self.assertNotIn("交付核验(三层", text, rel)
            self.assertNotIn("顺序 A", text, rel)

    def test_no_legacy_order_phrase_in_active_docs_and_skills(self) -> None:
        paths = [
            "README.md",
            "core/templates/AGENTS.global.md",
            "core/skills/phper666-teamflow-tech-design/SKILL.md",
            "core/skills/phper666-teamflow-story-to-contract/SKILL.md",
            "core/skills/phper666-teamflow-consensus-doc/SKILL.md",
            "core/skills/phper666-teamflow-implement-discipline/SKILL.md",
            "docs/团队AI研发工作流-Skill规格文档.md",
            "docs/团队AI研发工作流-角色使用手册.md",
            "docs/团队AI研发工作流-落地启动文档.md",
            "docs/对外分享-团队AI研发工作流.md",
            "docs/ai-team-workflow.html",
        ]
        for rel in paths:
            text = read(rel)
            self.assertNotIn("契约冻结后、实现前", text, rel)
            self.assertNotIn("常规/简单 → 跳过", text, rel)
            self.assertNotIn("跳过方案；轻量实现纪律", text, rel)


if __name__ == "__main__":
    unittest.main()
