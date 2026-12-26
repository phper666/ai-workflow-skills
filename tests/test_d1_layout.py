#!/usr/bin/env python3
"""D1 平台分层不变量测试（core 布局 / 核心去平台化 / 适配器可达 / mock 平台接入）。"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CORE_SKILLS = REPO_ROOT / "core" / "skills"
PLATFORM_TOKEN_RE = re.compile(
    r"github|jira|tapd|feishu|lark|linear|openproject|atlassian|opencode|claude|"
    r"codex|cursor|gemini|dsh|slim|agents-sync|gh pr|mcp",
    re.I,
)
EXPECTED_CARRIER_FILES = {
    "README.md",
    "interface.md",
    "feishu-task.md",
    "github.md",
    "jira.md",
    "linear.md",
    "openproject.md",
    "tapd.md",
    "pr-tool.md",
    "setup.md",
}
EXPECTED_PLATFORM_DOCS = {
    "README.md",
    "opencode.md",
    "dsh-harness.md",
    "claude-code.md",
    "cursor.md",
    "codex.md",
    "pi.md",
    "cline.md",
    "gemini-cli.md",
    "kimi-code-cli.md",
    "qwen-code.md",
    "workbuddy.md",
}


def platform_neutral_lines(text: str) -> list[tuple[int, str]]:
    hits = []
    for i, line in enumerate(text.splitlines(), 1):
        if "metadata.source" in line:
            continue
        if (
            "github.com/phper666/ai-workflow-skills" in line
            or "github.com:phper666/ai-workflow-skills" in line
        ):
            continue
        if PLATFORM_TOKEN_RE.search(line):
            hits.append((i, line))
    return hits


class D1LayoutTests(unittest.TestCase):
    def test_core_layout_paths(self) -> None:
        skills = sorted(p.parent.name for p in CORE_SKILLS.glob("*/SKILL.md"))
        self.assertEqual(len(skills), 14)
        for skill in skills:
            self.assertTrue((CORE_SKILLS / skill / "SKILL.md").is_file())
            self.assertFalse(
                (REPO_ROOT / skill).exists(), f"legacy root path must be gone: {skill}"
            )

        self.assertTrue((REPO_ROOT / "core/templates/AGENTS.global.md").is_file())
        self.assertFalse((REPO_ROOT / "templates").exists())

        core_paths = [
            *[f"core/skills/{s}/SKILL.md" for s in skills],
            "core/templates/AGENTS.global.md",
            "core/skills/phper666-teamflow-story-to-contract/adapters/interface.md",
            "core/skills/phper666-teamflow-story-to-contract/adapters/jira.md",
            "core/skills/phper666-teamflow-story-to-contract/agents/openai.yaml",
        ]
        for rel in core_paths:
            self.assertTrue((REPO_ROOT / rel).exists(), f"core path missing: {rel}")
        self.assertFalse((REPO_ROOT / "core/templates/orchestrator-append.md").exists())
        orch_path = REPO_ROOT / "adapters/platform/opencode/orchestrator-append.md"
        self.assertTrue(orch_path.is_file())
        self.assertFalse(orch_path.is_symlink())
        orch = orch_path.read_text(encoding="utf-8")
        self.assertNotIn("/role", orch)
        self.assertNotIn("旧版 v1", orch)
        self.assertNotIn("task()", orch)
        self.assertIn("<!-- team-workflow:orchestrator-append:begin v1 -->", orch)
        self.assertIn("<!-- team-workflow:orchestrator-append:end v1 -->", orch)
        for token in ("subagent", "task_status", "task_cancel", "task_reply", "task_report"):
            self.assertIn(token, orch)

        carrier = REPO_ROOT / "adapters/carrier"
        self.assertEqual(
            {p.name for p in carrier.iterdir() if p.is_file()}, EXPECTED_CARRIER_FILES
        )
        platform_docs = {p.name for p in (REPO_ROOT / "adapters/platform").glob("*.md")}
        self.assertEqual(platform_docs, EXPECTED_PLATFORM_DOCS)
        manifests = sorted((REPO_ROOT / "platforms").glob("*/manifest.yml"))
        self.assertEqual(len(manifests), 28)

        for skill, expected_file in (
            ("phper666-git-pr", "pr-tool.md"),
            ("phper666-teamflow-workflow-setup", "setup.md"),
            ("phper666-teamflow-story-to-contract", "README.md"),
        ):
            adapter_link = CORE_SKILLS / skill / "adapters"
            self.assertTrue(adapter_link.is_symlink())
            self.assertEqual(adapter_link.resolve(), carrier.resolve())
            self.assertTrue((adapter_link / expected_file).is_file())

    def test_core_skills_and_templates_are_platform_neutral(self) -> None:
        for path in sorted(CORE_SKILLS.glob("*/SKILL.md")):
            hits = platform_neutral_lines(path.read_text(encoding="utf-8"))
            self.assertFalse(
                hits,
                f"{path.relative_to(REPO_ROOT)} still has platform/carrier tokens: {hits[:3]}",
            )
        for path in sorted((REPO_ROOT / "core/templates").iterdir()):
            if not path.is_file() or path.is_symlink():
                continue
            hits = platform_neutral_lines(path.read_text(encoding="utf-8"))
            self.assertFalse(
                hits,
                f"{path.relative_to(REPO_ROOT)} still has platform/carrier tokens: {hits[:3]}",
            )

    def test_platform_registry_tiers_and_fallbacks(self) -> None:
        manifests = sorted((REPO_ROOT / "platforms").glob("*/manifest.yml"))
        self.assertGreaterEqual(len(manifests), 20)
        verified = []
        for path in manifests:
            text = path.read_text(encoding="utf-8")
            fields = {}
            for line in text.splitlines():
                if line and not line.startswith((" ", "\t", "#", "-")) and ":" in line:
                    k, v = line.split(":", 1)
                    fields[k.strip()] = v.strip().strip('"').strip("'")
            pid = fields.get("platform")
            self.assertTrue(pid, path)
            self.assertIn(fields.get("support_tier"), {"tier1", "tier2", "tier3"}, path)
            self.assertEqual(
                fields.get("verified") == "true",
                fields.get("support_tier") in {"tier1", "tier2"},
                path,
            )
            if fields.get("verified") == "true":
                verified.append(pid)
            for key in (
                "no_mcp",
                "no_hooks",
                "no_subagent",
                "no_auto_trigger",
                "no_tools",
                "no_carrier",
            ):
                self.assertRegex(
                    text, rf"(?m)^  {key}:", f"{pid} missing fallback {key}"
                )
        self.assertEqual(
            sorted(verified),
            [
                "claude-code",
                "cline",
                "dsh-harness",
                "gemini-cli",
                "kimi-code-cli",
                "opencode",
                "pi",
                "qwen-code",
            ],
        )

    def test_installed_adapter_resolution_legacy_and_mirror(self) -> None:
        # legacy 模式：安装后的 skill 目录内 adapters symlink 可读
        for platform, skills_rel in (
            ("opencode", ".config/opencode/skills"),
            ("claude-code", ".claude/skills"),
            ("dsh-harness", ".agents/skills"),
        ):
            with self.subTest(mode="legacy", platform=platform):
                tmp = Path(tempfile.mkdtemp(prefix="d1-install-"))
                self.addCleanup(lambda: shutil.rmtree(tmp, ignore_errors=True))
                env = os.environ.copy()
                env["HOME"] = str(tmp)
                env["AGENTS_SYNC_BIN"] = "none"
                for key in (
                    "SKILLS_DIR",
                    "AGENTS_FILE",
                    "AGENTS_SKILLS_DIR",
                    "REPO_URL",
                    "SKILLS_SRC_DIR",
                ):
                    env.pop(key, None)
                proc = subprocess.run(
                    ["bash", str(REPO_ROOT / "install.sh"), "--platform", platform],
                    cwd=REPO_ROOT,
                    env=env,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
                installed = tmp / skills_rel
                self.assertTrue(
                    (installed / "phper666-git-pr/adapters/pr-tool.md").is_file()
                )
                self.assertTrue(
                    (
                        installed / "phper666-teamflow-workflow-setup/adapters/setup.md"
                    ).is_file()
                )
                self.assertTrue(
                    (
                        installed
                        / "phper666-teamflow-story-to-contract/adapters/README.md"
                    ).is_file()
                )

        # 模拟 agents-sync 模式：canonical skills + 平台目录 symlink 镜像
        tmp = Path(tempfile.mkdtemp(prefix="d1-mirror-"))
        self.addCleanup(lambda: shutil.rmtree(tmp, ignore_errors=True))
        fake_sync = tmp / "fake-agents-sync"
        fake_sync.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        fake_sync.chmod(0o755)
        env = os.environ.copy()
        env["HOME"] = str(tmp)
        env["AGENTS_SYNC_BIN"] = str(fake_sync)
        for key in (
            "SKILLS_DIR",
            "AGENTS_FILE",
            "AGENTS_SKILLS_DIR",
            "REPO_URL",
            "SKILLS_SRC_DIR",
        ):
            env.pop(key, None)
        proc = subprocess.run(
            ["bash", str(REPO_ROOT / "install.sh"), "--platform", "opencode"],
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        canonical = tmp / ".agents/skills"
        mirror_skills = tmp / ".config/opencode/skills"
        mirror_skills.mkdir(parents=True)
        (mirror_skills / "phper666-git-pr").symlink_to(canonical / "phper666-git-pr")
        self.assertTrue(
            (mirror_skills / "phper666-git-pr/adapters/pr-tool.md").is_file()
        )

    def test_mock_platform_manifest_only_onboarding(self) -> None:
        tmp = Path(tempfile.mkdtemp(prefix="d1-mock-platform-"))
        self.addCleanup(lambda: shutil.rmtree(tmp, ignore_errors=True))
        repo_copy = tmp / "repo"
        shutil.copytree(
            REPO_ROOT,
            repo_copy,
            symlinks=True,
            ignore=shutil.ignore_patterns(
                ".git", "__pycache__", "*.pyc", ".ruff_cache"
            ),
        )
        (repo_copy / "platforms" / "mock-agent").mkdir(parents=True)
        (repo_copy / "platforms" / "mock-agent" / "manifest.yml").write_text(
            "platform: mock-agent\n"
            "display_name: Mock Agent\n"
            "support_tier: tier3\n"
            "verified: false\n"
            'version_tested: ""\n'
            'instructions_file: "~/.mock-agent/AGENTS.md"\n'
            'skills_dir: "~/.mock-agent/skills"\n'
            'canonical_skills_dir: "~/.agents/skills"\n'
            'canonical_instructions: "~/.agents/AGENTS.md"\n'
            'install_mode: "manifest-only test"\n'
            "capabilities:\n"
            "  skill_discovery: unknown\n"
            "fallback:\n"
            '  no_mcp: "read-only"\n',
            encoding="utf-8",
        )
        home = tmp / "home"
        home.mkdir()
        env = os.environ.copy()
        env["HOME"] = str(home)
        env["AGENTS_SYNC_BIN"] = "none"
        for key in (
            "SKILLS_DIR",
            "AGENTS_FILE",
            "AGENTS_SKILLS_DIR",
            "REPO_URL",
            "SKILLS_SRC_DIR",
        ):
            env.pop(key, None)
        proc = subprocess.run(
            ["bash", str(repo_copy / "install.sh"), "--platform", "mock-agent"],
            cwd=repo_copy,
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        skills_dir = home / ".mock-agent/skills"
        self.assertEqual(len(list(skills_dir.iterdir())), 14)
        self.assertIn(
            "team-workflow:begin",
            (home / ".mock-agent/AGENTS.md").read_text(encoding="utf-8"),
        )
        self.assertTrue((skills_dir / "phper666-git-pr/adapters/pr-tool.md").is_file())


if __name__ == "__main__":
    unittest.main()
