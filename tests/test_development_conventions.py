#!/usr/bin/env python3
"""BE/FE 代码仓开发规范模板与引用约定测试。"""

from __future__ import annotations

import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND = REPO_ROOT / "core/templates/后端开发规范模板.md"
FRONTEND = REPO_ROOT / "core/templates/前端开发规范模板.md"


class DevelopmentConventionsTests(unittest.TestCase):
    def test_templates_exist_with_required_sections(self) -> None:
        backend = BACKEND.read_text(encoding="utf-8")
        frontend = FRONTEND.read_text(encoding="utf-8")
        for name, text in (("backend", backend), ("frontend", frontend)):
            with self.subTest(template=name):
                for heading in (
                    "技术栈",
                    "测试命令",
                    "目录结构与模块边界",
                    "安全",
                    "质量",
                    "Git",
                    "DoD",
                    "已知坑",
                ):
                    self.assertIn(heading, text)
                # 规范放各自代码仓，不复制到 docs 仓
                self.assertIn("不要复制到 docs 仓", text)
                self.assertIn("AGENTS.md", text)
                self.assertIn("docs/development/", text)
                self.assertIn("PR CI", text)
        self.assertIn("backend-development-conventions.md", backend)
        self.assertIn("frontend-development-conventions.md", frontend)
        self.assertIn("代码纪律", backend)
        self.assertIn("体量阈值", backend)
        self.assertIn("formatter + lint + tests", backend)
        self.assertIn("契约", backend)
        self.assertIn("UI 规范", frontend)
        for text in (backend, frontend):
            self.assertIn("X-Request-Id", text)
            self.assertIn("X-Client-Request-Id", text)
            self.assertIn("client_request_id", text)
            self.assertIn("request_id", text)
            self.assertIn("error_code", text)
            self.assertIn("error_type", text)
            self.assertIn("attempt", text)
            self.assertIn("日志中心", text)
            self.assertIn("staging", text)
            self.assertNotIn("从 staging tag 切 fix", text)
            self.assertIn("不记 token/cookie", text)
        self.assertIn("日志与链路排障基线", backend)
        self.assertIn("failed_count", backend)
        self.assertIn("统一响应结构", backend)
        self.assertIn("{code,message,data}", backend)
        self.assertIn("X-Request-Id", backend)
        for code in ("409", "422", "429"):
            self.assertIn(code, backend)
        self.assertIn('"code": "INSUFFICIENT_STOCK"', backend)
        self.assertIn("{code,message,data}", frontend)
        setup_text = (
            REPO_ROOT / "core/skills/phper666-teamflow-workflow-setup/SKILL.md"
        ).read_text(encoding="utf-8")
        for kw in (
            "代码质量基线 seed",
            "docs/quality/代码质量标准.md",
            "docs/quality/代码审查清单.md",
            "已存在不覆盖",
            "代码质量/审查清单",
        ):
            self.assertIn(kw, setup_text)
        impl = (
            REPO_ROOT / "core/skills/phper666-teamflow-implement-discipline/SKILL.md"
        ).read_text(encoding="utf-8")
        self.assertIn("代码仓 `docs/development/*-conventions.md` 的代码质量链接", impl)
        for kw in (
            "全文",
            ".workflow/local-docs.json",
            "`docs_root`",
            "禁止用 `head`/`grep`",
        ):
            self.assertIn(kw, impl)
        for kw in (
            "幂等键",
            "outbox",
            "expand/contract",
            "Argon2id",
            "CSRF",
            "死信",
            "readiness",
            "lockfile",
            "超时",
        ):
            self.assertIn(kw, backend)
        for kw in ("长事务", "并发下重复写", "缓存当作事实源", "出站调用无超时"):
            self.assertIn(kw, backend)
        quality = (REPO_ROOT / "core/templates/代码质量标准模板.md").read_text(
            encoding="utf-8"
        )
        bugfix = (
            REPO_ROOT / "core/skills/phper666-teamflow-bugfix/SKILL.md"
        ).read_text(encoding="utf-8")
        for kw in ("按预期原因失败", "既有断言", "最接近的可执行", "未红原因"):
            self.assertIn(kw, quality)
            self.assertIn(kw, bugfix)
        self.assertIn("按预期原因失败", impl)
        self.assertIn("既有断言", impl)
        for kw in ("先减后加", "先跑通再做好", "攻击前提", "根因修复"):
            self.assertIn(kw, impl)
        self.assertIn("同一前提连续两次修复", bugfix)
        for kw in (
            "PaymentFailed",
            "items is empty",
            "decreaseStockIfEnough",
            "user_id_hash",
        ):
            self.assertIn(kw, quality)
        for cid in tuple(f"CQ-S{i:03d}" for i in range(5, 13)):
            self.assertIn(cid, quality)
        self.assertIn("单一源", quality)
        for ref in (
            "CQ-S002",
            "CQ-S003",
            "CQ-S005",
            "CQ-S006",
            "CQ-S007",
            "CQ-S008",
            "CQ-S009",
            "CQ-S010",
            "CQ-S011",
            "CQ-S012",
        ):
            self.assertIn(ref, backend)
        for ref in ("CQ-S004", "CQ-S005", "CQ-S011", "CQ-S012"):
            self.assertIn(ref, frontend)
        for kw in (
            "Parse, don't validate",
            "fencing",
            "partial unique index",
            "payload_hash",
            "指标 label",
            "CQ-S008",
            "CQ-S011",
        ):
            self.assertIn(kw, quality)
        cr = (REPO_ROOT / "core/templates/代码审查清单模板.md").read_text(
            encoding="utf-8"
        )
        for kw in ("CQ-S005", "CQ-S008", "CQ-S010", "CQ-S011"):
            self.assertIn(kw, cr)
        self.assertIn("状态变化白名单", backend)
        self.assertIn("日志与错误上报基线", frontend)
        self.assertIn("首次必报", frontend)
        self.assertIn("source map", frontend)
        for kw in (
            "AbortController",
            "dangerouslySetInnerHTML",
            "postMessage",
            "HttpOnly",
            "Error Boundary",
            "竞态",
            "XSS",
            "CSRF",
            "包体积",
        ):
            self.assertIn(kw, frontend)
        for kw in (
            "TypeScript 类型边界",
            "unknown",
            "discriminated union",
            "branded type",
            "exhaustive",
            "satisfies",
            "as const",
            "schema",
        ):
            self.assertIn(kw, frontend)
        for kw in (
            "XSS 直插 HTML",
            "开放重定向/危险跳转",
            "竞态覆盖旧数据",
            "重复提交/自动重试写接口",
            "SSR 水合不一致",
            "前端环境变量泄密",
        ):
            self.assertIn(kw, frontend)

    def test_skills_reference_code_repo_conventions(self) -> None:
        setup = (
            REPO_ROOT / "core/skills/phper666-teamflow-workflow-setup/SKILL.md"
        ).read_text(encoding="utf-8")
        design = (
            REPO_ROOT
            / "core/skills/phper666-teamflow-tech-design/references/design-review-template.md"
        ).read_text(encoding="utf-8")
        tech = (
            REPO_ROOT / "core/skills/phper666-teamflow-tech-design/SKILL.md"
        ).read_text(encoding="utf-8")
        impl = (
            REPO_ROOT / "core/skills/phper666-teamflow-implement-discipline/SKILL.md"
        ).read_text(encoding="utf-8")
        for text in (setup, design, tech, impl):
            self.assertIn("后端开发规范模板.md", text)
            self.assertIn("前端开发规范模板.md", text)
        for kw in (
            "同仓",
            "分仓",
            "本地路径",
            "--confirm-clone",
            "同时链接",
            "N/A",
            "代码仓本地路径",
            "local_path",
            "AIWF_<BUSINESS>_<ROLE>_REPO",
            "local-repos.json",
            "layout_setup.py",
            "文档仓布局",
        ):
            self.assertIn(kw, setup)
        for text in (design, tech, impl):
            self.assertIn("backend-development-conventions.md", text)
            self.assertIn("frontend-development-conventions.md", text)
        self.assertIn("不放 docs 仓", tech)
        self.assertIn("规范不放 docs 仓", impl)
        self.assertIn("Phase 0.9", setup)
        self.assertIn("项目接入时一次", setup)
        self.assertIn("code_repos", setup)
        self.assertIn("Phase 0.9", tech)
        self.assertIn("Phase 0.9", impl)


if __name__ == "__main__":
    unittest.main()
