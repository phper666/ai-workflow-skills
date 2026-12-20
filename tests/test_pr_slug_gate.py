#!/usr/bin/env python3
"""pr-slug-gate 需求标识唯一性 gate 测试。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "pr-slug-gate.py"


class PrSlugGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="pr-slug-gate-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "tester")
        self.write("docs/spec/共识-coupon-m1.md", "# 共识\n")
        self.git("add", ".")
        self.git("commit", "-qm", "init")
        self.git("branch", "-M", "main")
        self.git("checkout", "-qb", "feature/m1")

    def git(self, *args: str) -> None:
        subprocess.run(["git", "-C", str(self.tmp), *args], check=True)

    def write(self, rel: str, content: str) -> None:
        path = self.tmp / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def run_gate(self, *args: str) -> tuple[int, dict]:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--repo", str(self.tmp), *args],
            capture_output=True,
            text=True,
        )
        return proc.returncode, json.loads(proc.stdout)

    def test_same_slug_same_requirement_docs_pass(self) -> None:
        self.write("docs/api/local-t-001-m1-api-contract.md", "# 契约\n")
        self.write("docs/design/T-001-coupon-m1-design.md", "# 设计\n")
        self.git("add", ".")
        self.git("commit", "-qm", "add m1 docs")
        code, data = self.run_gate("--base", "main", "--head", "feature/m1")
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])
        self.assertEqual(data["conflicts"], [])
        self.assertIn("docs/api/local-t-001-m1-api-contract.md", data["checked_slugs"])

    def test_new_consensus_with_occupied_slug_conflicts(self) -> None:
        self.write("docs/spec/共识-payment-m1.md", "# 共识\n")
        self.git("add", ".")
        self.git("commit", "-qm", "conflict")
        code, data = self.run_gate("--base", "main", "--head", "feature/m1")
        self.assertEqual(code, 1)
        self.assertFalse(data["ok"])
        self.assertEqual(len(data["conflicts"]), 1)
        conflict = data["conflicts"][0]
        self.assertEqual(conflict["slug"], "m1")
        self.assertEqual(conflict["suggestion"], "m1b")
        self.assertEqual(conflict["existing"], ["docs/spec/共识-coupon-m1.md"])

    def test_new_unused_slug_passes(self) -> None:
        self.write("docs/spec/共识-coupon-m2.md", "# 共识\n")
        self.git("add", ".")
        self.git("commit", "-qm", "new req")
        code, data = self.run_gate("--base", "main", "--head", "feature/m1")
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])

    def test_invalid_ref_exits_2(self) -> None:
        code, data = self.run_gate("--base", "no-such-ref", "--head", "feature/m1")
        self.assertEqual(code, 2)
        self.assertFalse(data["ok"])


if __name__ == "__main__":
    unittest.main()
