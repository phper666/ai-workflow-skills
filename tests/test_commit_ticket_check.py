#!/usr/bin/env python3
"""commit/PR ticket 强关联校验与 hooks 安装测试。"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CHECK = REPO_ROOT / "scripts" / "commit_ticket_check.py"
INSTALL = REPO_ROOT / "scripts" / "install_ticket_hooks.py"
URL = "https://github.com/phper666/project-docs/issues/42"


def git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


class CommitTicketCheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="commit-ticket-"))
        self.addCleanup(
            lambda: __import__("shutil").rmtree(self.tmp, ignore_errors=True)
        )
        self.code = self.tmp / "code"
        self.code.mkdir()
        git(self.code, "init", "-q", "-b", "main")
        git(self.code, "config", "user.email", "dev@example.com")
        git(self.code, "config", "user.name", "dev")
        (self.code / "README.md").write_text("# code\n", encoding="utf-8")
        git(self.code, "add", "README.md")
        git(self.code, "commit", "-qm", "chore: eval baseline")
        self.base = git(self.code, "rev-parse", "HEAD")
        git(self.code, "switch", "-q", "-c", "feature/m1")
        self.docs = self.tmp / "docs"
        (self.docs / "docs/spec/inputs").mkdir(parents=True)
        self.input_path = self.docs / "docs/spec/inputs/m1.json"
        self.set_ticket(
            {
                "platform": "github",
                "canonical_ref": "phper666/project-docs#42",
                "short_id": "issue-42",
                "url": URL,
            }
        )

    def set_ticket(self, ticket: dict | None) -> None:
        data = {"schema": 2, "slug": "m1", "module": "order", "title": "x"}
        if ticket is not None:
            data["ticket"] = ticket
        self.input_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def run_check(self, *args: str) -> tuple[int, dict]:
        proc = subprocess.run(
            [sys.executable, str(CHECK), "--repo", str(self.code), *args, "--json"],
            capture_output=True,
            text=True,
        )
        try:
            data = json.loads(proc.stdout)
        except json.JSONDecodeError:
            data = {"raw": proc.stdout, "stderr": proc.stderr}
        return proc.returncode, data

    def msg_file(self, text: str, name: str = "msg.txt") -> Path:
        p = self.tmp / name
        p.write_text(text, encoding="utf-8")
        return p

    def test_valid_and_invalid_commit_messages(self) -> None:
        good = self.msg_file(f"feat(m1): add handler\n\nRefs: {URL}\n", "good.txt")
        code, data = self.run_check(
            "--docs-repo", str(self.docs), "--commit-msg-file", str(good)
        )
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])

        missing = self.msg_file("feat(m1): add handler\n", "missing.txt")
        code, data = self.run_check(
            "--docs-repo", str(self.docs), "--commit-msg-file", str(missing)
        )
        self.assertEqual(code, 1, data)
        self.assertIn("MISSING_TICKET_REF", {e["code"] for e in data["errors"]})

        canonical_only = self.msg_file(
            "feat(m1): add handler\n\nRefs: phper666/project-docs#42\n",
            "canonical.txt",
        )
        code, data = self.run_check(
            "--docs-repo", str(self.docs), "--commit-msg-file", str(canonical_only)
        )
        self.assertEqual(code, 1, data)
        self.assertIn("TICKET_REF_MISMATCH", {e["code"] for e in data["errors"]})

        closing = self.msg_file(
            f"feat(m1): add handler\n\nCloses: {URL}\n", "closing.txt"
        )
        code, data = self.run_check(
            "--docs-repo", str(self.docs), "--commit-msg-file", str(closing)
        )
        self.assertEqual(code, 1, data)
        self.assertIn("CLOSING_KEYWORD_FORBIDDEN", {e["code"] for e in data["errors"]})

    def test_pr_body_and_range_validation(self) -> None:
        (self.code / "a.txt").write_text("a\n", encoding="utf-8")
        git(self.code, "add", "a.txt")
        git(self.code, "commit", "-qm", f"feat(m1): a\n\nRefs: {URL}")
        (self.code / "b.txt").write_text("b\n", encoding="utf-8")
        git(self.code, "add", "b.txt")
        git(self.code, "commit", "-qm", "feat(m1): b")
        code, data = self.run_check(
            "--docs-repo", str(self.docs), "--base", self.base, "--head", "HEAD"
        )
        self.assertEqual(code, 1, data)
        self.assertEqual(data["commit_count"], 2)
        self.assertTrue(any(e["code"] == "MISSING_TICKET_REF" for e in data["errors"]))

        pr_good = self.msg_file(f"## Summary\n\nRefs: {URL}\n", "pr-good.txt")
        code, data = self.run_check(
            "--docs-repo", str(self.docs), "--pr-body-file", str(pr_good)
        )
        self.assertEqual(code, 0, data)
        pr_bad = self.msg_file("## Summary\n\nno link\n", "pr-bad.txt")
        code, data = self.run_check(
            "--docs-repo", str(self.docs), "--pr-body-file", str(pr_bad)
        )
        self.assertEqual(code, 1, data)

    def test_mapping_via_local_docs_and_fix_branch(self) -> None:
        (self.code / ".workflow").mkdir()
        (self.code / ".workflow/local-docs.json").write_text(
            json.dumps(
                {
                    "business": "default",
                    "docs_repo": str(self.docs),
                    "docs_root": str(self.docs),
                }
            ),
            encoding="utf-8",
        )
        msg = self.msg_file(f"feat(m1): x\n\nRefs: {URL}\n", "local.txt")
        code, data = self.run_check("--commit-msg-file", str(msg))
        self.assertEqual(code, 0, data)
        code, data = self.run_check("--check-mapping")
        self.assertEqual(code, 0, data)

        git(self.code, "switch", "-q", "-c", "fix/issue-42")
        code, data = self.run_check("--check-mapping")
        self.assertEqual(code, 0, data)
        self.assertEqual(data["slug"], "m1")
        code, data = self.run_check("--commit-msg-file", str(msg))
        self.assertEqual(code, 0, data)

    def test_local_file_mapping_uses_canonical_ref(self) -> None:
        self.set_ticket(
            {
                "platform": "local-file",
                "canonical_ref": "T-001",
                "short_id": "T-001",
                "url": "docs/spec/tickets/T-001.md",
            }
        )
        msg = self.msg_file("fix(m1): x\n\nRefs: T-001\n", "local-ticket.txt")
        code, data = self.run_check(
            "--docs-repo", str(self.docs), "--commit-msg-file", str(msg)
        )
        self.assertEqual(code, 0, data)

    def test_missing_mapping_rejected(self) -> None:
        self.set_ticket(None)
        msg = self.msg_file(f"feat(m1): x\n\nRefs: {URL}\n", "no-map.txt")
        code, data = self.run_check(
            "--docs-repo", str(self.docs), "--commit-msg-file", str(msg)
        )
        self.assertEqual(code, 1, data)
        self.assertIn("TICKET_MAPPING_MISSING", {e["code"] for e in data["errors"]})

    def test_non_requirement_and_unmapped_fix_branches_skip(self) -> None:
        git(self.code, "switch", "-q", "main")
        code, data = self.run_check("--docs-repo", str(self.docs), "--check-mapping")
        self.assertEqual(code, 0, data)
        self.assertTrue(data.get("skipped"), data)
        self.assertEqual(data.get("skip_reason"), "not-requirement-branch")
        msg = self.msg_file("docs: update\n", "main-msg.txt")
        code, data = self.run_check(
            "--docs-repo", str(self.docs), "--commit-msg-file", str(msg)
        )
        self.assertEqual(code, 0, data)
        self.assertTrue(data.get("skipped"), data)

        git(self.code, "switch", "-q", "-c", "fix/BUG-9")
        code, data = self.run_check("--docs-repo", str(self.docs), "--check-mapping")
        self.assertEqual(code, 0, data)
        self.assertTrue(data.get("skipped"), data)
        self.assertEqual(data.get("skip_reason"), "ticket-mapping-not-found")
        msg_bug = self.msg_file(
            "fix(bug): repair\n\nRefs: BUG-9\n", "standalone-bug-msg.txt"
        )
        code, data = self.run_check(
            "--docs-repo", str(self.docs), "--commit-msg-file", str(msg_bug)
        )
        self.assertEqual(code, 0, data)
        self.assertTrue(data.get("skipped"), data)

    def test_detached_head_uses_branch_override(self) -> None:
        git(self.code, "checkout", "-q", "--detach")
        msg = self.msg_file(f"feat(m1): x\n\nRefs: {URL}\n", "detached.txt")
        code, data = self.run_check(
            "--docs-repo", str(self.docs), "--commit-msg-file", str(msg)
        )
        self.assertEqual(code, 1, data)
        self.assertIn("SLUG_REQUIRED", {e["code"] for e in data["errors"]})
        code, data = self.run_check(
            "--docs-repo",
            str(self.docs),
            "--branch",
            "feature/m1",
            "--commit-msg-file",
            str(msg),
        )
        self.assertEqual(code, 0, data)

    def test_install_hooks_and_run_commit_msg_hook(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                str(INSTALL),
                "--repo",
                str(self.code),
                "--docs-repo",
                str(self.docs),
                "--json",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        payload = json.loads(proc.stdout)
        self.assertTrue(payload["ok"])
        hooks = [Path(p) for p in payload["hooks"]]
        for hook in hooks:
            self.assertTrue(hook.is_file(), hook)
            self.assertTrue(hook.stat().st_mode & 0o111, hook)
        msg_good = self.msg_file(f"feat(m1): x\n\nRefs: {URL}\n", "hook-good.txt")
        proc = subprocess.run(
            [str(self.code / ".git/hooks/commit-msg"), str(msg_good)],
            cwd=self.code,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        msg_bad = self.msg_file("feat(m1): x\n", "hook-bad.txt")
        proc = subprocess.run(
            [str(self.code / ".git/hooks/commit-msg"), str(msg_bad)],
            cwd=self.code,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 1, proc.stderr + proc.stdout)
        proc = subprocess.run(
            [str(self.code / ".git/hooks/pre-commit")],
            cwd=self.code,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        # 非需求分支（main）提交不受 ticket hooks 阻断
        git(self.code, "switch", "-q", "main")
        (self.code / "doc.md").write_text("doc\n", encoding="utf-8")
        git(self.code, "add", "doc.md")
        proc = subprocess.run(
            ["git", "-C", str(self.code), "commit", "-m", "docs: update"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)


if __name__ == "__main__":
    unittest.main()
