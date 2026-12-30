#!/usr/bin/env python3
"""布局模式 A/B/C + 远程 clone + Phase 0.9 真实流程测试。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (
    REPO_ROOT / "core/skills/phper666-teamflow-workflow-setup/scripts/layout_setup.py"
)


class LayoutSetupTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="layout-setup-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))

    def git(self, cwd: Path, *args: str) -> None:
        subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True)

    def make_repo(self, name: str, root: str = "workspace") -> Path:
        repo = self.tmp / root / name
        repo.mkdir(parents=True)
        self.git(repo, "init", "-q")
        self.git(repo, "config", "user.email", "tester@example.com")
        self.git(repo, "config", "user.name", "tester")
        (repo / "README.md").write_text(f"# {name}\n", encoding="utf-8")
        self.git(repo, "add", ".")
        self.git(repo, "commit", "-qm", "init")
        return repo

    def run_layout(self, *args: str) -> tuple[int, dict]:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True,
            text=True,
        )
        try:
            data = json.loads(proc.stdout)
        except json.JSONDecodeError:
            self.fail(
                f"non-json output: rc={proc.returncode} {proc.stdout} {proc.stderr}"
            )
        return proc.returncode, data

    def test_mode_a_remote_clone_confirm_and_idempotent(self) -> None:
        docs = self.make_repo("docs-repo")
        be_src = self.make_repo("be-repo", root="remotes")
        fe_src = self.make_repo("fe-repo", root="remotes")
        base = [
            "apply",
            "--mode",
            "A",
            "--repo",
            str(docs),
            "--be-remote",
            str(be_src),
            "--fe-remote",
            str(fe_src),
        ]
        code, data = self.run_layout("plan", *base[1:])
        self.assertEqual(code, 0, data)
        self.assertEqual(len(data["plan"]["pending_clones"]), 2)
        # 未确认 clone 时拒绝写入
        code, blocked = self.run_layout(*base, "--confirm")
        self.assertEqual(code, 2, blocked)
        self.assertEqual(blocked["error"], "CLONE_CONFIRMATION_REQUIRED")
        self.assertFalse((docs / "docs/spec/团队配置.md").exists())
        # 确认 clone 后执行成功
        code, applied = self.run_layout(*base, "--confirm", "--confirm-clone")
        self.assertEqual(code, 0, applied)
        self.assertTrue(applied["ok"])
        be_clone = self.tmp / "workspace" / "be-repo"
        fe_clone = self.tmp / "workspace" / "fe-repo"
        self.assertTrue(
            (be_clone / "docs/development/backend-development-conventions.md").is_file()
        )
        self.assertTrue(
            (
                fe_clone / "docs/development/frontend-development-conventions.md"
            ).is_file()
        )
        self.assertIn(
            "team-workflow-docs-pointer:begin",
            (be_clone / "AGENTS.md").read_text(encoding="utf-8"),
        )
        self.assertIn(
            "team-workflow-docs-pointer:begin",
            (fe_clone / "AGENTS.md").read_text(encoding="utf-8"),
        )
        team = (docs / "docs/spec/团队配置.md").read_text(encoding="utf-8")
        self.assertIn("- mode: A", team)
        self.assertIn("- be: { remote:", team)
        self.assertIn("- fe: { remote:", team)
        self.assertNotIn("local_path:", team)
        self.assertNotIn(str(be_clone), team)
        store = json.loads(
            (docs / ".workflow/local-repos.json").read_text(encoding="utf-8")
        )
        self.assertEqual(store["businesses"]["default"]["be"], str(be_clone.resolve()))
        self.assertEqual(store["businesses"]["default"]["fe"], str(fe_clone.resolve()))
        self.assertIn(".workflow/", (docs / ".gitignore").read_text(encoding="utf-8"))
        local_docs = json.loads(
            (be_clone / ".workflow/local-docs.json").read_text(encoding="utf-8")
        )
        self.assertEqual(local_docs["docs_repo"], str(docs.resolve()))
        self.assertIn(
            "team-workflow:begin", (docs / "AGENTS.md").read_text(encoding="utf-8")
        )
        code, verified = self.run_layout("verify", "--mode", "A", "--repo", str(docs))
        self.assertEqual(code, 0, verified)
        # 二次执行幂等
        code, again = self.run_layout(*base, "--confirm")
        self.assertEqual(code, 0, again)
        self.assertFalse(again["changed"], again)
        self.assertEqual(again["operations"], [])

    def test_mode_a_local_without_remote_warns_and_never_writes_empty_remote(
        self,
    ) -> None:
        docs = self.make_repo("docs-local-only")
        be = self.make_repo("be-local-only")
        code, plan = self.run_layout(
            "plan", "--mode", "A", "--repo", str(docs), "--be-local", str(be)
        )
        self.assertEqual(code, 0, plan)
        self.assertEqual(plan["plan"]["missing_remotes"], ["be"])
        self.assertTrue(
            any("REMOTE_URL_MISSING" in w for w in plan["plan"]["warnings"]), plan
        )
        code, applied = self.run_layout(
            "apply",
            "--mode",
            "A",
            "--repo",
            str(docs),
            "--be-local",
            str(be),
            "--confirm",
        )
        self.assertEqual(code, 0, applied)
        team = (docs / "docs/spec/团队配置.md").read_text(encoding="utf-8")
        self.assertNotIn('remote: ""', team)
        self.assertIn("N/A（未提供 git 地址", team)
        self.assertTrue(
            any("未提供 git 地址" in w for w in applied["warnings"]), applied
        )
        # 文档仓本身无 origin 且未传 --docs-remote：plan 警告，不写空 docs_repo_remote
        self.assertEqual(plan["plan"]["docs_remote_source"], "missing")
        self.assertTrue(
            any("DOCS_REMOTE_MISSING" in w for w in plan["plan"]["warnings"]), plan
        )
        self.assertNotIn("docs_repo_remote:", team)
        code, verified = self.run_layout(
            "verify", "--mode", "A", "--repo", str(docs), "--be-local", str(be)
        )
        self.assertEqual(code, 0, verified)
        self.assertTrue(
            any("未登记 git 地址" in w for w in verified["warnings"]), verified
        )

    def test_join_warns_missing_remote_and_backfills_from_given_remote(self) -> None:
        docs = self.make_repo("docs-join-no-remote")
        be = self.make_repo("be-join-no-origin")
        code, applied = self.run_layout(
            "apply",
            "--mode",
            "A",
            "--repo",
            str(docs),
            "--be-local",
            str(be),
            "--confirm",
        )
        self.assertEqual(code, 0, applied)
        (docs / "docs/spec/团队配置.md").write_text(
            (docs / "docs/spec/团队配置.md").read_text(encoding="utf-8")
            + "\n## 项目载体\n"
            + "- platform: local-file\n"
            + '- ticket 载体: { idType: local-file, id: "docs/spec/tickets" }\n'
            + '- q-item 载体: { idType: local-file, id: "docs/spec/qitems" }\n'
            + "\nroles:\n  pm: [zhangsan]\n  be: [lisi]\n  fe: [wangwu]\n  qa: [zhaoliu]\n",
            encoding="utf-8",
        )
        (docs / "团队成员目录.json").write_text(
            json.dumps(
                {
                    "schema": 1,
                    "members": [
                        {
                            "id": "zhangsan",
                            "name": "张三",
                            "team": "产品",
                            "capabilities": ["pm"],
                            "accounts": {},
                            "status": "active",
                        },
                        {
                            "id": "lisi",
                            "name": "李四",
                            "team": "后端",
                            "capabilities": ["be"],
                            "accounts": {},
                            "status": "active",
                        },
                        {
                            "id": "wangwu",
                            "name": "王五",
                            "team": "前端",
                            "capabilities": ["fe"],
                            "accounts": {},
                            "status": "active",
                        },
                        {
                            "id": "zhaoliu",
                            "name": "赵六",
                            "team": "QA",
                            "capabilities": ["qa"],
                            "accounts": {},
                            "status": "active",
                        },
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        code, joined = self.run_layout(
            "join", "--repo", str(docs), "--role", "be", "--local", str(be)
        )
        self.assertEqual(code, 0, joined)
        self.assertTrue(joined["remote_missing"])
        self.assertTrue(
            any("REMOTE_URL_MISSING" in w for w in joined["warnings"]), joined
        )
        # 共享配置仍为 N/A，且 workflow_config 校验给出 MISSING_REPO_REMOTE 警告
        team_text = (docs / "docs/spec/团队配置.md").read_text(encoding="utf-8")
        self.assertIn("N/A（未提供 git 地址", team_text)
        proc = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "scripts/workflow_config.py"),
                "validate",
                "--repo",
                str(docs),
            ],
            capture_output=True,
            text=True,
        )
        payload = json.loads(proc.stdout)
        self.assertIn("MISSING_REPO_REMOTE", {w["code"] for w in payload["warnings"]})

        # 带 --remote 重跑 join：只补共享 remote，不 clone/不写本机路径
        remote = "https://github.com/example/be-join.git"
        code, fixed = self.run_layout(
            "join",
            "--repo",
            str(docs),
            "--role",
            "be",
            "--local",
            str(be),
            "--remote",
            remote,
        )
        self.assertEqual(code, 0, fixed)
        self.assertFalse(fixed["remote_missing"])
        team_after = (docs / "docs/spec/团队配置.md").read_text(encoding="utf-8")
        self.assertIn(f'- be: {{ remote: "{remote}" }}', team_after)
        self.assertNotIn(str(be), team_after)
        self.assertTrue(fixed.get("shared_config_updated"))
        # 已登记 remote 后校验不再有 MISSING_REPO_REMOTE
        proc = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "scripts/workflow_config.py"),
                "validate",
                "--repo",
                str(docs),
            ],
            capture_output=True,
            text=True,
        )
        payload = json.loads(proc.stdout)
        self.assertFalse(
            any("be 未登记" in w["message"] for w in payload["warnings"]), payload
        )

    def test_mode_a_multi_project_docs_root(self) -> None:
        docs = self.make_repo("docs-multi")
        be = self.make_repo("be-multi")
        code, data = self.run_layout(
            "apply",
            "--mode",
            "A",
            "--repo",
            str(docs),
            "--project",
            "cxg",
            "--docs-root",
            "cxg",
            "--be-local",
            str(be),
            "--confirm",
        )
        self.assertEqual(code, 0, data)
        self.assertTrue((docs / "cxg/docs/spec/团队配置.md").is_file())
        self.assertTrue(
            (be / "docs/development/backend-development-conventions.md").is_file()
        )
        cfg = json.loads((docs / "workflow.config.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["businesses"]["cxg"]["docs_root"], "cxg")
        self.assertNotIn("be", cfg["businesses"]["cxg"].get("code_repos", {}))
        team_text = (docs / "cxg/docs/spec/团队配置.md").read_text(encoding="utf-8")
        self.assertNotIn(str(be), team_text)
        self.assertNotIn("local_path:", team_text)
        code, where_data = self.run_layout(
            "where",
            "--repo",
            str(docs),
            "--business",
            "cxg",
            "--role",
            "be",
        )
        self.assertEqual(code, 0, where_data)
        self.assertEqual(where_data["path"], str(be.resolve()))
        self.assertEqual(where_data["source"], ".workflow/local-repos.json")
        code, verified = self.run_layout(
            "verify",
            "--mode",
            "A",
            "--repo",
            str(docs),
            "--project",
            "cxg",
            "--docs-root",
            "cxg",
            "--be-local",
            str(be),
        )
        self.assertEqual(code, 0, verified)
        # 补全团队配置载体后，workflow_config 能解析该多项目布局
        team_path = docs / "cxg/docs/spec/团队配置.md"
        team_path.write_text(
            team_path.read_text(encoding="utf-8")
            + "\n## 项目载体\n"
            + "- platform: local-file\n"
            + '- ticket 载体: { idType: local-file, id: "docs/spec/tickets" }\n'
            + '- q-item 载体: { idType: local-file, id: "docs/spec/q-items" }\n'
            + "\nroles:\n  pm: [zhangsan]\n  be: [lisi]\n  fe: [wangwu]\n  qa: [zhaoliu]\n",
            encoding="utf-8",
        )
        (docs / "团队成员目录.json").write_text(
            json.dumps(
                {
                    "schema": 1,
                    "members": [
                        {
                            "id": "zhangsan",
                            "name": "张三",
                            "team": "产品",
                            "capabilities": ["pm"],
                            "accounts": {},
                            "status": "active",
                        },
                        {
                            "id": "lisi",
                            "name": "李四",
                            "team": "后端",
                            "capabilities": ["be"],
                            "accounts": {},
                            "status": "active",
                        },
                        {
                            "id": "wangwu",
                            "name": "王五",
                            "team": "前端",
                            "capabilities": ["fe"],
                            "accounts": {},
                            "status": "active",
                        },
                        {
                            "id": "zhaoliu",
                            "name": "赵六",
                            "team": "QA",
                            "capabilities": ["qa"],
                            "accounts": {},
                            "status": "active",
                        },
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        proc = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "scripts/workflow_config.py"),
                "validate",
                "--repo",
                str(docs),
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue(json.loads(proc.stdout)["ok"])

    def test_mode_b_docs_in_be_repo_with_fe_pointer(self) -> None:
        be = self.make_repo("be-main")
        fe_src = self.make_repo("fe-main", root="remotes")
        code, data = self.run_layout(
            "apply",
            "--mode",
            "B",
            "--repo",
            str(be),
            "--fe-remote",
            str(fe_src),
            "--confirm",
            "--confirm-clone",
        )
        self.assertEqual(code, 0, data)
        self.assertTrue((be / "docs/spec/团队配置.md").is_file())
        self.assertTrue(
            (be / "docs/development/backend-development-conventions.md").is_file()
        )
        fe = self.tmp / "workspace" / "fe-main"
        self.assertTrue(
            (fe / "docs/development/frontend-development-conventions.md").is_file()
        )
        pointer = (fe / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("team-workflow-docs-pointer:begin", pointer)
        self.assertIn("仓库布局模式：B", pointer)
        code, verified = self.run_layout("verify", "--mode", "B", "--repo", str(be))
        self.assertEqual(code, 0, verified)

    def test_mode_c_single_repo(self) -> None:
        repo = self.make_repo("project-repo")
        code, data = self.run_layout(
            "apply", "--mode", "C", "--repo", str(repo), "--confirm"
        )
        self.assertEqual(code, 0, data)
        self.assertTrue((repo / "docs/quality/代码质量标准.md").is_file())
        self.assertTrue((repo / "docs/spec/flows/bugfix.md").is_file())
        self.assertTrue(
            (repo / "docs/development/backend-development-conventions.md").is_file()
        )
        self.assertNotIn(
            "team-workflow-docs-pointer",
            (repo / "AGENTS.md").read_text(encoding="utf-8"),
        )
        code, verified = self.run_layout("verify", "--mode", "C", "--repo", str(repo))
        self.assertEqual(code, 0, verified)

    def test_remote_skip_clone_records_remote_metadata(self) -> None:
        docs = self.make_repo("docs-skip")
        be_src = self.make_repo("be-skip", root="remotes")
        code, data = self.run_layout(
            "apply",
            "--mode",
            "A",
            "--repo",
            str(docs),
            "--be-remote",
            str(be_src),
            "--confirm",
            "--skip-clone",
        )
        self.assertEqual(code, 0, data)
        self.assertTrue(data["warnings"])
        team = (docs / "docs/spec/团队配置.md").read_text(encoding="utf-8")
        self.assertIn("remote:", team)
        self.assertNotIn("local_path:", team.split("- be:")[1].splitlines()[0])

    def test_two_machines_same_shared_files_and_where_env_override(self) -> None:
        remote = "https://github.com/example/demo-app.git"
        docs_a = self.make_repo("docs-a")
        docs_b = self.make_repo("docs-b")
        be_a = self.make_repo("be-a", root="machine-a")
        be_b = self.make_repo("be-b", root="machine-b")
        base = [
            "apply",
            "--mode",
            "A",
            "--project",
            "demo",
            "--docs-root",
            "demo",
            "--be-remote",
            remote,
            "--confirm",
        ]
        code, data = self.run_layout(
            *base, "--repo", str(docs_a), "--be-local", str(be_a)
        )
        self.assertEqual(code, 0, data)
        code, data = self.run_layout(
            *base, "--repo", str(docs_b), "--be-local", str(be_b)
        )
        self.assertEqual(code, 0, data)
        team_a = (docs_a / "demo/docs/spec/团队配置.md").read_text(encoding="utf-8")
        team_b = (docs_b / "demo/docs/spec/团队配置.md").read_text(encoding="utf-8")
        self.assertEqual(team_a, team_b)
        self.assertNotIn(str(be_a), team_a)
        self.assertNotIn(str(be_b), team_b)
        cfg_a = json.loads(
            (docs_a / "workflow.config.json").read_text(encoding="utf-8")
        )
        cfg_b = json.loads(
            (docs_b / "workflow.config.json").read_text(encoding="utf-8")
        )
        self.assertEqual(cfg_a, cfg_b)
        self.assertEqual(cfg_a["businesses"]["demo"]["code_repos"]["be"], remote)
        # 各自本机 where 解析到各自路径
        code, where_a = self.run_layout("where", "--repo", str(docs_a), "--role", "be")
        self.assertEqual(code, 0, where_a)
        self.assertEqual(where_a["path"], str(be_a.resolve()))
        self.assertEqual(where_a["business"], "demo")
        # 环境变量覆盖统一模板 AIWF_<BUSINESS>_<ROLE>_REPO
        env = dict(**__import__("os").environ)
        env["AIWF_DEMO_BE_REPO"] = str(be_b)
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "where",
                "--repo",
                str(docs_a),
                "--role",
                "be",
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        override = json.loads(proc.stdout)
        self.assertEqual(override["path"], str(be_b.resolve()))
        self.assertEqual(override["source"], "env:AIWF_DEMO_BE_REPO")

    def test_auto_detect_sibling_repo_by_git_remote(self) -> None:
        be_src = self.make_repo("be-src", root="remotes")
        docs = self.make_repo("docs-auto", root="machine-new")
        clone = self.tmp / "machine-new" / "my-be-checkout"
        subprocess.run(
            ["git", "clone", "-q", str(be_src), str(clone)],
            check=True,
            capture_output=True,
        )
        code, data = self.run_layout(
            "apply",
            "--mode",
            "A",
            "--repo",
            str(docs),
            "--be-remote",
            str(be_src),
            "--confirm",
        )
        self.assertEqual(code, 0, data)
        self.assertEqual(data["pending_clones"], [])
        self.assertTrue(
            (clone / "docs/development/backend-development-conventions.md").is_file()
        )
        code, where = self.run_layout("where", "--repo", str(docs), "--role", "be")
        self.assertEqual(code, 0, where)
        self.assertEqual(where["path"], str(clone.resolve()))

    def test_where_legacy_local_path_not_resolved_and_docs_role(self) -> None:
        docs = self.make_repo("docs-legacy")
        be = self.make_repo("legacy-be")
        team = docs / "docs/spec/团队配置.md"
        team.parent.mkdir(parents=True)
        team.write_text(
            '# 团队配置\n\n## 代码仓本地路径\n- be: { local_path: "'
            + str(be)
            + '" }\n',
            encoding="utf-8",
        )
        code, data = self.run_layout("where", "--repo", str(docs), "--role", "be")
        self.assertEqual(code, 1, data)
        self.assertEqual(data["error"], "LOCAL_REPO_NOT_FOUND")
        code, data = self.run_layout("where", "--repo", str(docs), "--role", "docs")
        self.assertEqual(code, 0, data)
        self.assertEqual(data["path"], str(docs.resolve()))
        code, missing = self.run_layout("where", "--repo", str(docs), "--role", "fe")
        self.assertEqual(code, 1)
        self.assertEqual(missing["error"], "LOCAL_REPO_NOT_FOUND")

    def test_gitignore_managed_block_docs_and_code_repos(self) -> None:
        docs = self.make_repo("docs-gi")
        be = self.make_repo("be-gi", root="repos")
        fe = self.make_repo("fe-gi", root="repos")
        (docs / ".gitignore").write_text("node_modules/\n", encoding="utf-8")
        (be / ".gitignore").write_text("dist/\n", encoding="utf-8")
        code, data = self.run_layout(
            "apply",
            "--mode",
            "A",
            "--repo",
            str(docs),
            "--be-local",
            str(be),
            "--be-remote",
            "https://github.com/example/be.git",
            "--fe-local",
            str(fe),
            "--fe-remote",
            "https://github.com/example/fe.git",
            "--confirm",
        )
        self.assertEqual(code, 0, data)
        for repo in (docs, be, fe):
            gi = (repo / ".gitignore").read_text(encoding="utf-8")
            self.assertIn("# team-workflow:gitignore:begin v6", gi)
            self.assertIn("# team-workflow:gitignore:end v6", gi)
            self.assertIn(".workflow/", gi)
            self.assertIn(".workbuddy/", gi)
            self.assertIn(".opencode/", gi)
            self.assertIn(".idea/", gi)
            self.assertIn(".vscode/", gi)
            self.assertIn(".claude/", gi)
            self.assertIn(".cursor/", gi)
            self.assertIn(".aider*", gi)
            self.assertIn(".windsurf/", gi)
            self.assertIn(".factory/", gi)
            self.assertIn(".droid/", gi)
            self.assertIn(".kimi/", gi)
            self.assertIn(".clinerules/", gi)
            self.assertIn(".openclaw/", gi)
            self.assertIn(".DS_Store", gi)
        self.assertIn(
            "node_modules/", (docs / ".gitignore").read_text(encoding="utf-8")
        )
        self.assertIn("dist/", (be / ".gitignore").read_text(encoding="utf-8"))
        # 幂等：重复 apply 不重复写受管段
        code, data = self.run_layout(
            "apply",
            "--mode",
            "A",
            "--repo",
            str(docs),
            "--be-local",
            str(be),
            "--fe-local",
            str(fe),
            "--confirm",
        )
        self.assertEqual(code, 0, data)
        for repo in (docs, be, fe):
            gi = (repo / ".gitignore").read_text(encoding="utf-8")
            self.assertEqual(gi.count("# team-workflow:gitignore:begin v6"), 1)
        # 已有 .workflow/ 规则（无受管段）不重复追加
        legacy = self.make_repo("legacy-gi")
        (legacy / ".gitignore").write_text(".workflow/\n", encoding="utf-8")
        code, data = self.run_layout(
            "apply", "--mode", "C", "--repo", str(legacy), "--confirm"
        )
        self.assertEqual(code, 0, data)
        gi = (legacy / ".gitignore").read_text(encoding="utf-8")
        self.assertEqual(gi.count(".workflow/"), 1)
        # 旧受管段（v1）升级到 v6，不重复追加
        old = self.make_repo("upgrade-gi")
        (old / ".gitignore").write_text(
            "dist/\n\n# team-workflow:gitignore:begin v1\n.workflow/\n# team-workflow:gitignore:end v1\n",
            encoding="utf-8",
        )
        code, data = self.run_layout(
            "apply", "--mode", "C", "--repo", str(old), "--confirm"
        )
        self.assertEqual(code, 0, data)
        gi = (old / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("dist/", gi)
        self.assertEqual(gi.count(".workflow/"), 1)
        self.assertIn("# team-workflow:gitignore:begin v6", gi)
        self.assertIn(".workbuddy/", gi)
        self.assertIn(".idea/", gi)
        self.assertIn(".opencode/", gi)
        self.assertIn(".vscode/", gi)

    def test_validate_warns_local_paths_in_shared_config(self) -> None:

        docs = self.make_repo("docs-warn")
        (docs / "biz/docs/spec").mkdir(parents=True)
        (docs / "workflow.config.json").write_text(
            json.dumps(
                {
                    "businesses": {
                        "biz": {
                            "docs_root": "biz",
                            "code_repos": {"be": "../../be-repo"},
                        }
                    }
                }
            ),
            encoding="utf-8",
        )
        (docs / "biz/docs/spec/团队配置.md").write_text(
            "# 团队配置\n\n"
            "## 项目载体\n"
            "- platform: local-file\n"
            '- ticket 载体: { idType: local-file, id: "docs/spec/tickets" }\n'
            '- q-item 载体: { idType: local-file, id: "docs/spec/q-items" }\n\n'
            "roles:\n  pm: [zhangsan]\n  be: [lisi]\n  fe: [wangwu]\n  qa: [zhaoliu]\n\n"
            "## 代码仓本地路径\n"
            '- be: { local_path: "../be" }\n',
            encoding="utf-8",
        )
        (docs / "团队成员目录.json").write_text(
            json.dumps(
                {
                    "schema": 1,
                    "members": [
                        {
                            "id": "zhangsan",
                            "name": "张三",
                            "team": "产品",
                            "capabilities": ["pm"],
                            "accounts": {},
                            "status": "active",
                        },
                        {
                            "id": "lisi",
                            "name": "李四",
                            "team": "后端",
                            "capabilities": ["be"],
                            "accounts": {},
                            "status": "active",
                        },
                        {
                            "id": "wangwu",
                            "name": "王五",
                            "team": "前端",
                            "capabilities": ["fe"],
                            "accounts": {},
                            "status": "active",
                        },
                        {
                            "id": "zhaoliu",
                            "name": "赵六",
                            "team": "QA",
                            "capabilities": ["qa"],
                            "accounts": {},
                            "status": "active",
                        },
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        proc = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "scripts/workflow_config.py"),
                "validate",
                "--repo",
                str(docs),
            ],
            capture_output=True,
            text=True,
        )
        data = json.loads(proc.stdout)
        self.assertTrue(data["ok"], data)
        codes = {w["code"] for w in data["warnings"]}
        self.assertIn("LOCAL_PATH_IN_CODE_REPOS", codes)
        self.assertIn("LOCAL_PATH_IN_TEAM_CONFIG", codes)

    def _onboarded_docs(self, docs: Path, remote: str, be_local: Path) -> None:
        code, data = self.run_layout(
            "apply",
            "--mode",
            "A",
            "--repo",
            str(docs),
            "--be-local",
            str(be_local),
            "--be-remote",
            remote,
            "--confirm",
        )
        self.assertEqual(code, 0, data)

    def test_apply_install_ticket_hooks_opt_in(self) -> None:
        docs = self.make_repo("docs-hooks")
        be = self.make_repo("be-hooks")
        code, data = self.run_layout(
            "apply",
            "--mode",
            "A",
            "--repo",
            str(docs),
            "--be-local",
            str(be),
            "--be-remote",
            "https://example.test/be.git",
            "--confirm",
            "--install-ticket-hooks",
        )
        self.assertEqual(code, 0, data)
        self.assertEqual(len(data["ticket_hooks"]), 2, data["ticket_hooks"])
        self.assertTrue(
            all(h["ok"] for h in data["ticket_hooks"]), data["ticket_hooks"]
        )
        for root in (docs, be):
            for hook in ("commit-msg", "pre-commit"):
                path = root / ".git/hooks" / hook
                self.assertTrue(path.is_file(), path)
                self.assertTrue(path.stat().st_mode & 0o111, path)
                self.assertIn(
                    "team-workflow:ticket-hooks", path.read_text(encoding="utf-8")
                )

        docs2 = self.make_repo("docs-no-hooks")
        be2 = self.make_repo("be-no-hooks")
        code, default = self.run_layout(
            "apply",
            "--mode",
            "A",
            "--repo",
            str(docs2),
            "--be-local",
            str(be2),
            "--confirm",
        )
        self.assertEqual(code, 0, default)
        self.assertEqual(default.get("ticket_hooks"), [])
        for root in (docs2, be2):
            self.assertFalse((root / ".git/hooks/commit-msg").exists())
            self.assertFalse((root / ".git/hooks/pre-commit").exists())

    def test_apply_install_ticket_hooks_preserves_third_party_hook(self) -> None:
        docs = self.make_repo("docs-hooks-existing")
        be = self.make_repo("be-hooks-existing")
        existing = docs / ".git/hooks/pre-commit"
        existing.parent.mkdir(parents=True, exist_ok=True)
        existing.write_text("#!/bin/sh\necho custom\n", encoding="utf-8")
        existing.chmod(0o755)
        code, data = self.run_layout(
            "apply",
            "--mode",
            "A",
            "--repo",
            str(docs),
            "--be-local",
            str(be),
            "--confirm",
            "--install-ticket-hooks",
        )
        self.assertEqual(code, 0, data)
        by_repo = {h["repo"]: h for h in data["ticket_hooks"]}
        self.assertFalse(by_repo[str(docs.resolve())]["ok"])
        self.assertTrue(by_repo[str(be.resolve())]["ok"])
        self.assertEqual(
            existing.read_text(encoding="utf-8"), "#!/bin/sh\necho custom\n"
        )
        self.assertTrue(
            any("TICKET_HOOKS_INSTALL_FAILED" in w for w in data["warnings"])
        )

    def test_join_install_ticket_hooks_opt_in(self) -> None:
        remote = "https://example.test/join-hooks.git"
        docs = self.make_repo("docs-join-hooks")
        be_a = self.make_repo("be-join-hooks-a")
        self._onboarded_docs(docs, remote, be_a)
        be_b = self.make_repo("be-join-hooks-b", root="machine-hooks")
        self.git(be_b, "remote", "add", "origin", remote)
        code, data = self.run_layout(
            "join",
            "--repo",
            str(docs),
            "--role",
            "be",
            "--local",
            str(be_b),
            "--install-ticket-hooks",
        )
        self.assertEqual(code, 0, data)
        self.assertEqual(len(data["ticket_hooks"]), 2, data["ticket_hooks"])
        self.assertTrue(
            all(h["ok"] for h in data["ticket_hooks"]), data["ticket_hooks"]
        )
        for root in (docs, be_b):
            for hook in ("commit-msg", "pre-commit"):
                path = root / ".git/hooks" / hook
                self.assertTrue(path.is_file(), path)
                self.assertTrue(path.stat().st_mode & 0o111, path)

    def test_join_new_machine_writes_local_pointer_and_where_resolves(self) -> None:
        remote = "https://github.com/example/app.git"
        docs = self.make_repo("docs-join")
        be_a = self.make_repo("be-join-a")
        self._onboarded_docs(docs, remote, be_a)
        shared_before = (docs / "docs/spec/团队配置.md").read_text(encoding="utf-8")

        be_b = self.make_repo("be-join-b", root="machine-b")
        self.git(be_b, "remote", "add", "origin", remote)
        code, data = self.run_layout(
            "join", "--repo", str(docs), "--role", "be", "--local", str(be_b)
        )
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])
        self.assertEqual(data["business"], "default")
        self.assertEqual(data["role"], "be")
        self.assertEqual(data["local"], str(be_b.resolve()))
        self.assertEqual(data["remote"], remote)
        self.assertEqual(data["warnings"], [])
        # 共享文件不动，只写本机指针
        self.assertEqual(
            shared_before, (docs / "docs/spec/团队配置.md").read_text(encoding="utf-8")
        )
        store = json.loads(
            (docs / ".workflow/local-repos.json").read_text(encoding="utf-8")
        )
        self.assertEqual(store["businesses"]["default"]["be"], str(be_b.resolve()))
        pointer = json.loads(
            (be_b / ".workflow/local-docs.json").read_text(encoding="utf-8")
        )
        self.assertEqual(pointer["docs_repo"], str(docs.resolve()))
        self.assertIn(
            ".workflow/local-docs.json",
            (be_b / ".git/info/exclude").read_text(encoding="utf-8"),
        )
        code_repo_gitignore = (be_b / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("# team-workflow:gitignore:begin v6", code_repo_gitignore)
        self.assertIn(".workflow/", code_repo_gitignore)
        self.assertTrue(
            (be_b / "docs/development/backend-development-conventions.md").is_file()
        )
        self.assertIn(
            "team-workflow-docs-pointer",
            (be_b / "AGENTS.md").read_text(encoding="utf-8"),
        )
        code, where = self.run_layout("where", "--repo", str(docs), "--role", "be")
        self.assertEqual(code, 0, where)
        self.assertEqual(where["path"], str(be_b.resolve()))
        # 幂等：再跑一次无变更
        code, again = self.run_layout(
            "join", "--repo", str(docs), "--role", "be", "--local", str(be_b)
        )
        self.assertEqual(code, 0, again)
        self.assertEqual(again["changed"], [])

    def test_join_seeds_conventions_and_backfills_missing_remote(self) -> None:
        remote = "https://github.com/example/demo-be.git"
        docs = self.make_repo("docs-join-na")
        be_a = self.make_repo("be-join-na-a")
        code, data = self.run_layout(
            "apply",
            "--mode",
            "A",
            "--project",
            "demo",
            "--docs-root",
            "demo",
            "--repo",
            str(docs),
            "--be-local",
            str(be_a),
            "--be-remote",
            remote,
            "--confirm",
        )
        self.assertEqual(code, 0, data)
        # 模拟此前代码仓未接入时 AI 写入的 N/A 占位
        team_path = docs / "demo/docs/spec/团队配置.md"
        t = team_path.read_text(encoding="utf-8")
        t = t.replace(
            f'- be: {{ remote: "{remote}" }}',
            "- be: N/A（本机未找到代码仓；后续通过命令接入）",
        )
        team_path.write_text(t, encoding="utf-8")
        cfg_path = docs / "workflow.config.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["businesses"]["demo"]["code_repos"] = {}
        cfg_path.write_text(
            json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

        be_b = self.make_repo("be-join-na-b", root="machine-b")
        self.git(be_b, "remote", "add", "origin", remote)
        code, data = self.run_layout(
            "join",
            "--repo",
            str(docs),
            "--business",
            "demo",
            "--role",
            "be",
            "--local",
            str(be_b),
        )
        self.assertEqual(code, 0, data)
        self.assertTrue(
            (be_b / "docs/development/backend-development-conventions.md").is_file()
        )
        self.assertIn(
            "team-workflow-docs-pointer",
            (be_b / "AGENTS.md").read_text(encoding="utf-8"),
        )
        self.assertIn(
            "demo/docs/spec/团队配置.md",
            (be_b / "AGENTS.md").read_text(encoding="utf-8"),
        )
        team_after = team_path.read_text(encoding="utf-8")
        self.assertIn(f'- be: {{ remote: "{remote}" }}', team_after)
        self.assertNotIn("- be: N/A", team_after)
        cfg_after = json.loads(cfg_path.read_text(encoding="utf-8"))
        self.assertEqual(cfg_after["businesses"]["demo"]["code_repos"]["be"], remote)
        self.assertTrue(data["shared_config_updated"])
        self.assertTrue(any("未自动 commit/push" in w for w in data["warnings"]))

        # 幂等：再跑一次无变更
        code, again = self.run_layout(
            "join",
            "--repo",
            str(docs),
            "--business",
            "demo",
            "--role",
            "be",
            "--local",
            str(be_b),
        )
        self.assertEqual(code, 0, again)
        self.assertEqual(again["changed"], [])
        self.assertEqual(again["shared_config_updated"], [])
        self.assertEqual(again["warnings"], [])

    def test_join_remote_mismatch_needs_force(self) -> None:
        remote = "https://github.com/example/app.git"
        docs = self.make_repo("docs-join-mismatch")
        be_a = self.make_repo("be-join-m1")
        self._onboarded_docs(docs, remote, be_a)
        wrong = self.make_repo("be-join-m2", root="machine-b")
        self.git(wrong, "remote", "add", "origin", "https://github.com/other/wrong.git")
        code, data = self.run_layout(
            "join", "--repo", str(docs), "--role", "be", "--local", str(wrong)
        )
        self.assertEqual(code, 1, data)
        self.assertEqual(data["error"], "REMOTE_MISMATCH")
        self.assertEqual(data["local_remote"], "https://github.com/other/wrong.git")
        self.assertEqual(data["expected_remote"], remote)
        store = json.loads(
            (docs / ".workflow/local-repos.json").read_text(encoding="utf-8")
        )
        self.assertEqual(store["businesses"]["default"]["be"], str(be_a.resolve()))
        code, forced = self.run_layout(
            "join",
            "--repo",
            str(docs),
            "--role",
            "be",
            "--local",
            str(wrong),
            "--force",
        )
        self.assertEqual(code, 0, forced)
        self.assertIn("REMOTE_MISMATCH_FORCED", forced["warnings"])

    def test_join_remote_clones_after_confirmation(self) -> None:
        be_src = self.make_repo("be-join-remote-src", root="remotes")
        remote = str(be_src)
        docs = self.make_repo("docs-join-remote", root="machine-new")
        empty_be = self.make_repo("tmp-be", root="machine-new")
        # 先用另一个本机目录接入并登记 remote
        code, data = self.run_layout(
            "apply",
            "--mode",
            "A",
            "--repo",
            str(docs),
            "--be-local",
            str(empty_be),
            "--be-remote",
            remote,
            "--confirm",
        )
        self.assertEqual(code, 0, data)
        # 清掉本机登记，模拟新电脑只有 docs 仓
        (docs / ".workflow/local-repos.json").unlink()
        # 只给 remote：先返回 clone 确认，不 clone
        code, pending = self.run_layout(
            "join", "--repo", str(docs), "--role", "be", "--remote", remote
        )
        self.assertEqual(code, 2, pending)
        self.assertEqual(pending["error"], "CLONE_CONFIRMATION_REQUIRED")
        target = Path(pending["clone_target"])
        self.assertEqual(target, (docs.parent / "be-join-remote-src").resolve())
        self.assertFalse(target.exists())
        # 给错 remote：clone 前就拒绝
        code, mismatch = self.run_layout(
            "join",
            "--repo",
            str(docs),
            "--role",
            "be",
            "--remote",
            "https://github.com/other/wrong.git",
        )
        self.assertEqual(code, 1, mismatch)
        self.assertEqual(mismatch["error"], "REMOTE_MISMATCH")
        # 用户确认后 clone
        code, joined = self.run_layout(
            "join",
            "--repo",
            str(docs),
            "--role",
            "be",
            "--remote",
            remote,
            "--confirm-clone",
        )
        self.assertEqual(code, 0, joined)
        self.assertTrue(joined["ok"])
        self.assertEqual(joined["local"], str(target.resolve()))
        self.assertTrue((target / ".git").is_dir())
        self.assertIn(
            ".workflow/local-docs.json",
            (target / ".git/info/exclude").read_text(encoding="utf-8"),
        )
        self.assertIn(
            {
                "op": "clone",
                "role": "be",
                "remote": remote,
                "path": str(target.resolve()),
            },
            joined["changed"],
        )
        # remote-only 重跑：默认目标已存在则复用本机目录，不重复 clone（幂等）
        code, again = self.run_layout(
            "join",
            "--repo",
            str(docs),
            "--role",
            "be",
            "--remote",
            remote,
            "--confirm-clone",
        )
        self.assertEqual(code, 0, again)
        self.assertEqual(again["changed"], [])
        self.assertEqual(again["local"], str(target.resolve()))
        code, where = self.run_layout("where", "--repo", str(docs), "--role", "be")
        self.assertEqual(code, 0, where)
        self.assertEqual(where["path"], str(target.resolve()))
        # 指定 clone 目标目录
        target2 = self.tmp / "machine-new" / "custom-be"
        code, joined2 = self.run_layout(
            "join",
            "--repo",
            str(docs),
            "--role",
            "be",
            "--remote",
            remote,
            "--local",
            str(target2),
            "--confirm-clone",
        )
        self.assertEqual(code, 0, joined2)
        self.assertTrue((target2 / ".git").is_dir())

    def test_join_errors_not_onboarded_missing_dir_and_business(self) -> None:
        empty = self.make_repo("docs-join-empty")
        be = self.make_repo("be-join-e")
        code, data = self.run_layout(
            "join", "--repo", str(empty), "--role", "be", "--local", str(be)
        )
        self.assertEqual(code, 1, data)
        self.assertEqual(data["error"], "NOT_ONBOARDED")
        docs = self.make_repo("docs-join-errs")
        be_a = self.make_repo("be-join-e2")
        self._onboarded_docs(docs, "https://github.com/example/app.git", be_a)
        code, data = self.run_layout(
            "join",
            "--repo",
            str(docs),
            "--role",
            "be",
            "--local",
            str(self.tmp / "no-such-dir"),
        )
        self.assertEqual(code, 1, data)
        self.assertEqual(data["error"], "LOCAL_NOT_FOUND")
        # 多业务：缺 --business 报 BUSINESS_REQUIRED，未知业务报 UNKNOWN_BUSINESS
        docs_m = self.make_repo("docs-join-multi")
        r1 = "https://github.com/example/a1.git"
        r2 = "https://github.com/example/a2.git"
        for biz in ("a1", "a2"):
            code, data = self.run_layout(
                "apply",
                "--mode",
                "A",
                "--project",
                biz,
                "--docs-root",
                biz,
                "--repo",
                str(docs_m),
                "--be-local",
                str(self.make_repo(f"be-{biz}")),
                "--be-remote",
                r1 if biz == "a1" else r2,
                "--confirm",
            )
            self.assertEqual(code, 0, data)
        local = self.make_repo("be-join-multi", root="machine-m")
        self.git(local, "remote", "add", "origin", r1)
        code, data = self.run_layout(
            "join", "--repo", str(docs_m), "--role", "be", "--local", str(local)
        )
        self.assertEqual(code, 1, data)
        self.assertEqual(data["error"], "BUSINESS_REQUIRED")
        code, data = self.run_layout(
            "join",
            "--repo",
            str(docs_m),
            "--role",
            "be",
            "--local",
            str(local),
            "--business",
            "nope",
        )
        self.assertEqual(code, 1, data)
        self.assertEqual(data["error"], "UNKNOWN_BUSINESS")
        code, ok = self.run_layout(
            "join",
            "--repo",
            str(docs_m),
            "--role",
            "be",
            "--local",
            str(local),
            "--business",
            "a1",
        )
        self.assertEqual(code, 0, ok)
        self.assertEqual(ok["business"], "a1")

    def test_status_separates_committed_worktree_and_local_binding(self) -> None:
        remote = "https://github.com/example/status-be.git"
        docs = self.make_repo("docs-status")
        be_a = self.make_repo("be-status-a")
        self.git(be_a, "remote", "add", "origin", remote)
        self._onboarded_docs(docs, remote, be_a)

        # 1) 已 join 但产物未提交：只有本机工作区可见
        before = subprocess.run(
            ["git", "-C", str(be_a), "status", "--porcelain"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        code, st1 = self.run_layout("status", "--repo", str(be_a))
        after = subprocess.run(
            ["git", "-C", str(be_a), "status", "--porcelain"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        self.assertEqual(code, 0, st1)
        self.assertEqual(before, after, "status 必须只读，不改工作区")
        self.assertTrue(st1["worktree_onboarded"])
        self.assertFalse(st1["committed_onboarded"])
        self.assertTrue(st1["local_bound"])
        self.assertIn("尚未 commit", st1["summary"])

        # 2) 提交入库后：committed_onboarded 变 True
        self.git(be_a, "add", "AGENTS.md", ".gitignore", "docs/development")
        self.git(be_a, "commit", "-qm", "chore: onboard workflow")
        code, st2 = self.run_layout("status", "--repo", str(be_a), "--role", "be")
        self.assertEqual(code, 0, st2)
        self.assertTrue(st2["committed_onboarded"])
        self.assertTrue(st2["local_bound"])
        self.assertTrue(st2["remote_match"])
        self.assertIn("可直接开发", st2["summary"])

        # 3) 另一台电脑 clone：仓库已接入但本机未 join
        be_b = self.tmp / "machine-b" / "be-clone"
        be_b.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["git", "clone", "-q", str(be_a), str(be_b)],
            check=True,
            capture_output=True,
        )
        self.git(be_b, "remote", "set-url", "origin", remote)
        code, st3 = self.run_layout("status", "--repo", str(be_b))
        self.assertEqual(code, 0, st3)
        self.assertTrue(st3["committed_onboarded"])
        self.assertFalse(st3["local_bound"])
        self.assertIn("/workflow-join", "".join(st3["next_actions"]))

        # 4) 本机 join 后三层齐备
        code, _ = self.run_layout(
            "join", "--repo", str(docs), "--role", "be", "--local", str(be_b)
        )
        self.assertEqual(code, 0)
        code, st4 = self.run_layout("status", "--repo", str(be_b))
        self.assertEqual(code, 0, st4)
        self.assertTrue(st4["committed_onboarded"])
        self.assertTrue(st4["local_bound"])
        self.assertTrue(st4["remote_match"])

        # 5) 文档仓视角：共享登记 + 各代码仓本机状态
        code, st_docs = self.run_layout("status", "--repo", str(docs))
        self.assertEqual(code, 0, st_docs)
        self.assertEqual(st_docs["scope"], "docs")
        self.assertTrue(st_docs["roles"]["be"]["remote_registered"])
        self.assertTrue(st_docs["roles"]["be"]["code_repo_status"]["local_bound"])
        self.assertFalse(st_docs["roles"]["fe"]["remote_registered"])


if __name__ == "__main__":
    unittest.main()
