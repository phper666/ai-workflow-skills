#!/usr/bin/env python3
"""T1 安装与注入测试（隔离 HOME，legacy 无 agents-sync 路径）。"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
INSTALL = REPO_ROOT / "install.sh"

PLATFORM_PATHS = {
    "opencode": ("~/.config/opencode/skills", "~/.config/opencode/AGENTS.md"),
    "claude-code": ("~/.claude/skills", "~/.claude/CLAUDE.md"),
    "cursor": ("~/.cursor/skills", "~/.cursor/AGENTS.md"),
    "dsh-harness": ("~/.agents/skills", "~/.dsh/AGENTS.md"),
    "codex": ("~/.codex/skills", "~/.codex/AGENTS.md"),
    "pi": ("~/.agents/skills", "~/.pi/agent/AGENTS.md"),
    "cline": ("~/.agents/skills", "~/.agents/AGENTS.md"),
    "gemini-cli": ("~/.gemini/skills", "~/.gemini/GEMINI.md"),
    "kimi-code-cli": ("~/.agents/skills", "~/.agents/AGENTS.md"),
    "qwen-code": ("~/.agents/skills", "~/.qwen/QWEN.md"),
}


class InstallTests(unittest.TestCase):
    def setUp(self) -> None:
        self.home = Path(tempfile.mkdtemp(prefix="install-home-"))
        self.addCleanup(lambda: shutil.rmtree(self.home, ignore_errors=True))
        self.env = os.environ.copy()
        for key in (
            "SKILLS_DIR",
            "AGENTS_FILE",
            "AGENTS_SKILLS_DIR",
            "REPO_URL",
            "SKILLS_SRC_DIR",
        ):
            self.env.pop(key, None)
        self.env["HOME"] = str(self.home)
        self.env["AGENTS_SYNC_BIN"] = "none"

    def run_install(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["bash", str(INSTALL), *args],
            cwd=REPO_ROOT,
            env=self.env,
            capture_output=True,
            text=True,
        )

    def skill_names(self) -> list[str]:
        return sorted(
            p.parent.name
            for p in (REPO_ROOT / "core/skills").glob("phper666-*/SKILL.md")
        )

    def test_platform_install_idempotent_and_uninstall(self) -> None:
        for platform, (skills_rel, agents_rel) in PLATFORM_PATHS.items():
            with self.subTest(platform=platform):
                skills_dir = self.home / skills_rel.replace("~/", "")
                agents_file = self.home / agents_rel.replace("~/", "")
                agents_file.parent.mkdir(parents=True, exist_ok=True)
                agents_file.write_text("项目自定义行\n", encoding="utf-8")

                proc = self.run_install("--platform", platform)
                self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
                names = self.skill_names()
                self.assertEqual(len(names), 15)
                for name in names:
                    link = skills_dir / name
                    self.assertTrue(link.is_symlink(), f"missing symlink {link}")
                    self.assertEqual(
                        link.resolve(), (REPO_ROOT / "core/skills" / name).resolve()
                    )
                text = agents_file.read_text(encoding="utf-8")
                self.assertIn("项目自定义行", text)
                self.assertEqual(text.count("<!-- team-workflow:begin"), 1)
                self.assertIn("team-workflow:end", text)

                proc2 = self.run_install("--platform", platform)
                self.assertEqual(proc2.returncode, 0, proc2.stderr + proc2.stdout)
                text2 = agents_file.read_text(encoding="utf-8")
                self.assertEqual(text2, text, "重复安装应幂等")
                self.assertEqual(text2.count("<!-- team-workflow:begin"), 1)
                if platform == "pi":
                    append = agents_file.parent / "APPEND_SYSTEM.md"
                    self.assertEqual(
                        append.read_text(encoding="utf-8"),
                        (REPO_ROOT / "platforms/pi/APPEND_SYSTEM.md").read_text(
                            encoding="utf-8"
                        ),
                    )
                self.assertFalse(list(self.home.rglob("*-v2*")))

                proc3 = self.run_install("--platform", platform, "--uninstall")
                self.assertEqual(proc3.returncode, 0, proc3.stderr + proc3.stdout)
                for name in names:
                    self.assertFalse((skills_dir / name).exists())
                after = agents_file.read_text(encoding="utf-8")
                self.assertNotIn("team-workflow:begin", after)
                self.assertIn("项目自定义行", after)

    def test_opencode_installs_workflow_join_command_and_uninstalls(self) -> None:
        proc = self.run_install("--platform", "opencode")
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        link = self.home / ".config/opencode/commands/workflow-join.md"
        self.assertTrue(link.is_symlink(), f"missing command symlink {link}")
        self.assertEqual(
            link.resolve(),
            (REPO_ROOT / "adapters/commands/workflow-join.md").resolve(),
        )
        self.assertIn("已链接命令 /workflow-join", proc.stdout)
        # 已有同名实体文件不被覆盖
        link.unlink()
        link.write_text("---\ndescription: custom\n---\nmine\n", encoding="utf-8")
        proc2 = self.run_install("--platform", "opencode")
        self.assertEqual(proc2.returncode, 0, proc2.stderr + proc2.stdout)
        self.assertFalse(link.is_symlink())
        self.assertEqual(
            link.read_text(encoding="utf-8"), "---\ndescription: custom\n---\nmine\n"
        )
        proc3 = self.run_install("--platform", "opencode", "--uninstall")
        self.assertEqual(proc3.returncode, 0, proc3.stderr + proc3.stdout)
        self.assertTrue(
            link.exists(), "uninstall must not delete user-owned command file"
        )

    def test_opencode_command_uninstall_removes_repo_symlink(self) -> None:
        proc = self.run_install("--platform", "opencode")
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        link = self.home / ".config/opencode/commands/workflow-join.md"
        self.assertTrue(link.is_symlink())
        proc2 = self.run_install("--platform", "opencode", "--uninstall")
        self.assertEqual(proc2.returncode, 0, proc2.stderr + proc2.stdout)
        self.assertFalse(link.exists() or link.is_symlink())

    def test_command_sources_have_descriptions_and_docs_usage(self) -> None:
        sources = sorted((REPO_ROOT / "adapters" / "commands").glob("*.md"))
        self.assertGreaterEqual(len(sources), 7)
        docs = (REPO_ROOT / "docs" / "自定义命令.md").read_text(encoding="utf-8")
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        platform = (REPO_ROOT / "docs" / "platform-support.md").read_text(
            encoding="utf-8"
        )
        for src in sources:
            stem = src.stem
            text = src.read_text(encoding="utf-8")
            self.assertRegex(stem, r"^workflow-[a-z0-9-]+$")
            match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
            self.assertIsNotNone(match, src)
            front = match.group(1)
            desc_line = next(
                (l for l in front.splitlines() if l.startswith("description:")), ""
            )
            self.assertGreater(len(desc_line.split(":", 1)[-1].strip()), 5, src)
            self.assertIn(f"| `/{stem}` |", docs)
            self.assertIn(f"### `/{stem}`", docs)
            self.assertIn(f"/{stem}", readme)
            self.assertIn(f"/{stem}", platform)

    def test_ticket_create_commands_installed_on_all_formats(self) -> None:
        commands = (
            "workflow-create-ticket-story",
            "workflow-create-ticket-task",
            "workflow-create-ticket-bug",
            "workflow-create-qitem",
            "workflow-status",
            "workflow-resume",
        )
        for stem in commands:
            src = REPO_ROOT / "adapters" / "commands" / f"{stem}.md"
            self.assertTrue(src.is_file(), src)
            self.assertIn("description:", src.read_text(encoding="utf-8")[:300])
        proc = self.run_install("--platform", "opencode")
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        for stem in commands:
            link = self.home / ".config/opencode/commands" / f"{stem}.md"
            self.assertTrue(link.is_symlink(), link)
            self.assertIn(f"已链接命令 /{stem}", proc.stdout)
        proc2 = self.run_install("--platform", "opencode", "--uninstall")
        self.assertEqual(proc2.returncode, 0, proc2.stderr + proc2.stdout)
        for stem in commands:
            link = self.home / ".config/opencode/commands" / f"{stem}.md"
            self.assertFalse(link.exists() or link.is_symlink())
        # 纯 Markdown 平台标题必须按命令 description 渲染，不能硬编码 workflow-join 标题
        proc3 = self.run_install("--platform", "cursor")
        self.assertEqual(proc3.returncode, 0, proc3.stderr + proc3.stdout)
        bug = self.home / ".cursor/commands/workflow-create-ticket-bug.md"
        self.assertTrue(bug.is_file())
        text = bug.read_text(encoding="utf-8")
        self.assertIn("# /workflow-create-ticket-bug —", text)
        self.assertNotIn("加入团队研发流程", text)
        self.run_install("--platform", "cursor", "--uninstall")
        self.assertFalse(bug.exists())
        # Gemini TOML 格式
        proc4 = self.run_install("--platform", "gemini-cli")
        self.assertEqual(proc4.returncode, 0, proc4.stderr + proc4.stdout)
        toml_path = self.home / ".gemini/commands/workflow-create-ticket-task.toml"
        self.assertTrue(toml_path.is_file())
        self.assertIn("{{args}}", toml_path.read_text(encoding="utf-8"))
        self.run_install("--platform", "gemini-cli", "--uninstall")
        self.assertFalse(toml_path.exists())

    def test_all_command_platforms_install_and_uninstall(self) -> None:
        symlink_platforms = {
            "opencode": ".config/opencode/commands/workflow-join.md",
            "claude-code": ".claude/commands/workflow-join.md",
            "codebuddy": ".codebuddy/commands/workflow-join.md",
            "codex": ".codex/prompts/workflow-join.md",
            "qwen-code": ".qwen/commands/workflow-join.md",
            "pi": ".pi/agent/prompts/workflow-join.md",
            "droid": ".factory/commands/workflow-join.md",
            "roo-code": ".roo/commands/workflow-join.md",
            "crush": ".config/crush/commands/workflow-join.md",
            "amp": ".config/amp/commands/workflow-join.md",
        }
        plain_platforms = {
            "cursor": ".cursor/commands/workflow-join.md",
            "windsurf": ".codeium/windsurf/global_workflows/workflow-join.md",
            "cline": "Documents/Cline/Workflows/workflow-join.md",
        }
        canonical = (REPO_ROOT / "adapters/commands/workflow-join.md").resolve()
        for platform, rel in symlink_platforms.items():
            with self.subTest(platform=platform, mode="symlink"):
                proc = self.run_install("--platform", platform)
                self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
                link = self.home / rel
                self.assertTrue(link.is_symlink(), f"missing symlink {link}")
                self.assertEqual(link.resolve(), canonical)
                self.assertIn("已链接命令 /workflow-join", proc.stdout)
                proc = self.run_install("--platform", platform, "--uninstall")
                self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
                self.assertFalse(link.exists() or link.is_symlink())
        # WorkBuddy 桌面端：存在 ~/.workbuddy 时随安装自动写入 commands
        (self.home / ".workbuddy").mkdir()
        proc = self.run_install("--platform", "opencode")
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        wb_link = self.home / ".workbuddy/commands/workflow-join.md"
        self.assertTrue(wb_link.is_symlink(), f"missing symlink {wb_link}")
        self.assertEqual(wb_link.resolve(), canonical)
        proc = self.run_install("--platform", "opencode", "--uninstall")
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertFalse(wb_link.exists() or wb_link.is_symlink())
        shutil.rmtree(self.home / ".workbuddy")
        for platform, rel in plain_platforms.items():
            with self.subTest(platform=platform, mode="plain"):
                proc = self.run_install("--platform", platform)
                self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
                target = self.home / rel
                self.assertTrue(target.is_file() and not target.is_symlink())
                text = target.read_text(encoding="utf-8")
                self.assertIn("team-workflow:command:generated", text)
                self.assertFalse(text.startswith("---"))
                self.assertNotIn("$ARGUMENTS", text)
                self.assertIn("加入团队研发流程", text)
                proc = self.run_install("--platform", platform, "--uninstall")
                self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
                self.assertFalse(target.exists())
        # Continue：frontmatter invokable
        proc = self.run_install("--platform", "continue")
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        cont = self.home / ".continue/prompts/workflow-join.md"
        self.assertTrue(cont.is_file())
        text = cont.read_text(encoding="utf-8")
        self.assertIn("invokable: true", text)
        self.assertIn("name: workflow-join", text)
        self.run_install("--platform", "continue", "--uninstall")
        self.assertFalse(cont.exists())
        # Gemini CLI：TOML + {{args}}
        proc = self.run_install("--platform", "gemini-cli")
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        toml_path = self.home / ".gemini/commands/workflow-join.toml"
        self.assertTrue(toml_path.is_file())
        text = toml_path.read_text(encoding="utf-8")
        self.assertIn('description = "', text)
        self.assertIn("prompt = ", text)
        self.assertIn("{{args}}", text)
        self.assertNotIn("$ARGUMENTS", text)
        self.run_install("--platform", "gemini-cli", "--uninstall")
        self.assertFalse(toml_path.exists())
        # 无原生命令目录的平台（如 zed）安装成功且不创建命令文件
        proc = self.run_install("--platform", "zed")
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertFalse(list(self.home.rglob("*workflow-join*")))

    def test_conflict_detection_warns_but_installs(self) -> None:
        skills_dir = self.home / ".config/opencode/skills"
        fake = skills_dir / "commitizen-helper"
        fake.mkdir(parents=True)
        (fake / "SKILL.md").write_text(
            "---\nname: commitizen-helper\ndescription: commit message helper\n---\n",
            encoding="utf-8",
        )
        proc = self.run_install("--platform", "opencode")
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertIn("[git-conflict]", proc.stdout)

    def test_pi_preserves_existing_append_system(self) -> None:
        append = self.home / ".pi/agent/APPEND_SYSTEM.md"
        settings = self.home / ".pi/agent/settings.json"
        append.parent.mkdir(parents=True, exist_ok=True)
        append.write_text("用户自定义系统提示\n", encoding="utf-8")
        settings.write_text(
            json.dumps({"defaultThinkingLevel": "max", "keep": True}), encoding="utf-8"
        )
        proc = self.run_install("--platform", "pi")
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertEqual(append.read_text(encoding="utf-8"), "用户自定义系统提示\n")
        self.assertEqual(
            json.loads(settings.read_text(encoding="utf-8")),
            {"defaultThinkingLevel": "max", "keep": True},
        )
        self.assertIn("保留现有", proc.stdout + proc.stderr)

    def test_pi_settings_merges_missing_default_thinking_level(self) -> None:
        settings = self.home / ".pi/agent/settings.json"
        settings.parent.mkdir(parents=True, exist_ok=True)
        settings.write_text(json.dumps({"keep": True}), encoding="utf-8")
        proc = self.run_install("--platform", "pi")
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertEqual(
            json.loads(settings.read_text(encoding="utf-8")),
            {"keep": True, "defaultThinkingLevel": "high"},
        )

    def test_pi_install_with_agents_sync_uses_symlink(self) -> None:
        fake = self.home / "fake-agents-sync"
        fake.write_text(
            "#!/bin/sh\n"
            "set -e\n"
            'if [ -e "$HOME/.pi/agent/AGENTS.md" ] && [ ! -L "$HOME/.pi/agent/AGENTS.md" ]; then\n'
            '  echo "unexpected regular Pi AGENTS.md" >&2\n'
            "  exit 9\n"
            "fi\n"
            'mkdir -p "$HOME/.pi/agent"\n'
            'ln -sfn "$HOME/.agents/AGENTS.md" "$HOME/.pi/agent/AGENTS.md"\n',
            encoding="utf-8",
        )
        fake.chmod(0o755)
        self.env["AGENTS_SYNC_BIN"] = str(fake)
        proc = self.run_install("--platform", "pi")
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertNotIn("agents-sync --fix 失败", proc.stderr + proc.stdout)
        canonical = self.home / ".agents/AGENTS.md"
        pi_agents = self.home / ".pi/agent/AGENTS.md"
        append = self.home / ".pi/agent/APPEND_SYSTEM.md"
        self.assertTrue(canonical.is_file() and not canonical.is_symlink(), canonical)
        self.assertTrue(pi_agents.is_symlink(), pi_agents)
        self.assertEqual(pi_agents.resolve(), canonical.resolve())
        for path in (canonical, pi_agents):
            self.assertEqual(
                path.read_text(encoding="utf-8").count("<!-- team-workflow:begin"), 1
            )
        self.assertEqual(
            append.read_text(encoding="utf-8"),
            (REPO_ROOT / "platforms/pi/APPEND_SYSTEM.md").read_text(encoding="utf-8"),
        )
        proc2 = self.run_install("--platform", "pi", "--uninstall")
        self.assertEqual(proc2.returncode, 0, proc2.stderr + proc2.stdout)
        self.assertNotIn("team-workflow:begin", canonical.read_text(encoding="utf-8"))
        self.assertNotIn("team-workflow:begin", pi_agents.read_text(encoding="utf-8"))
        self.assertFalse(append.exists())

    def test_pi_install_prefers_bundled_agents_sync_and_links_cli(self) -> None:
        self.env.pop("AGENTS_SYNC_BIN", None)
        fake_bin = self.home / "fakebin"
        fake_bin.mkdir()
        fake = fake_bin / "agents-sync"
        fake.write_text("#!/bin/sh\nexit 9\n", encoding="utf-8")
        fake.chmod(0o755)
        self.env["PATH"] = f"{fake_bin}{os.pathsep}{os.environ.get('PATH', '')}"
        proc = self.run_install("--platform", "pi")
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertNotIn("agents-sync --fix 失败", proc.stdout + proc.stderr)
        canonical = self.home / ".agents/AGENTS.md"
        pi_agents = self.home / ".pi/agent/AGENTS.md"
        append = self.home / ".pi/agent/APPEND_SYSTEM.md"
        self.assertTrue(canonical.is_file() and not canonical.is_symlink())
        self.assertTrue(pi_agents.is_symlink(), pi_agents)
        self.assertEqual(pi_agents.resolve(), canonical.resolve())
        self.assertEqual(
            append.read_text(encoding="utf-8"),
            (REPO_ROOT / "platforms/pi/APPEND_SYSTEM.md").read_text(encoding="utf-8"),
        )
        cli = self.home / ".local/bin/agents-sync"
        self.assertTrue(cli.is_symlink(), cli)
        self.assertEqual(cli.resolve(), (REPO_ROOT / "scripts/agents-sync").resolve())

    def test_unknown_platform_fails(self) -> None:
        proc = self.run_install("--platform", "unknown-platform")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("不支持的平台", proc.stderr)

    def test_help_lists_version_pin_option(self) -> None:
        proc = self.run_install("--help")
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertIn("--ref", proc.stdout)
        self.assertIn("--platform", proc.stdout)

    def test_strict_idempotence_no_repeated_agents_backups(self) -> None:
        agents_file = self.home / ".config/opencode/AGENTS.md"
        agents_file.parent.mkdir(parents=True, exist_ok=True)
        agents_file.write_text("项目自定义行\n", encoding="utf-8")
        proc1 = self.run_install("--platform", "opencode")
        self.assertEqual(proc1.returncode, 0, proc1.stderr + proc1.stdout)
        first = agents_file.read_text(encoding="utf-8")
        proc2 = self.run_install("--platform", "opencode")
        self.assertEqual(proc2.returncode, 0, proc2.stderr + proc2.stdout)
        second = agents_file.read_text(encoding="utf-8")
        self.assertEqual(first, second, "二次安装 AGENTS 内容应完全一致")
        backups = list(agents_file.parent.glob("AGENTS.md.bak.*"))
        self.assertEqual(backups, [], f"内容未变不应新增备份: {backups}")
        self.assertIn("跳过写入", proc2.stdout)

    def test_ref_inside_repo_must_match_current_head(self) -> None:
        head = subprocess.check_output(
            ["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"], text=True
        ).strip()
        proc = self.run_install("--platform", "opencode", "--ref", head)
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertIn("HEAD 与 --ref", proc.stdout)
        bad = self.run_install("--platform", "opencode", "--ref", "no-such-ref")
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("无法解析 --ref", bad.stderr + bad.stdout)
        parent = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "rev-parse", "--verify", "HEAD~1"],
            capture_output=True,
            text=True,
        )
        if parent.returncode == 0:
            mismatch = self.run_install(
                "--platform", "opencode", "--ref", parent.stdout.strip()
            )
            self.assertNotEqual(mismatch.returncode, 0)
            self.assertIn("不等于 --ref", mismatch.stderr + mismatch.stdout)


if __name__ == "__main__":
    unittest.main()
