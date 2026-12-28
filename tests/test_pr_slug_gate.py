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

    def test_scope_filters_business_docs_paths(self) -> None:
        # replace repo with multi-business docs repo
        shutil.rmtree(self.tmp)
        self.tmp.mkdir()
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "tester")
        self.write(
            "workflow.config.json",
            json.dumps(
                {
                    "businesses": {
                        "cxg": {"display_name": "CXG", "docs_root": "cxg", "aliases": ["CXG"]},
                        "saas-mall": {"display_name": "SaaS 商城", "docs_root": "saas-mall"},
                    }
                },
                ensure_ascii=False,
            ),
        )
        self.write("团队成员目录.json", json.dumps({"schema": 1, "members": [
            {"id": "zhangsan", "name": "张三", "team": "产品", "capabilities": ["pm"], "accounts": {}, "status": "active"},
            {"id": "lisi", "name": "李四", "team": "后端", "capabilities": ["be"], "accounts": {}, "status": "active"},
            {"id": "wangwu", "name": "王五", "team": "前端", "capabilities": ["fe"], "accounts": {}, "status": "active"},
            {"id": "zhaoliu", "name": "赵六", "team": "QA", "capabilities": ["qa"], "accounts": {}, "status": "active"},
        ]}, ensure_ascii=False))
        team = (
            "# 团队配置\n- platform: local-file\n"
            "- ticket 载体: { idType: local-file, id: \"docs/spec/tickets\" }\n"
            "- q-item 载体: { idType: local-file, id: \"docs/spec/q-items\" }\n"
            "roles:\n  pm: [zhangsan]\n  be: [lisi]\n  fe: [wangwu]\n  qa: [zhaoliu]\n"
        )
        self.write("cxg/docs/spec/团队配置.md", team)
        self.write("saas-mall/docs/spec/团队配置.md", team)
        self.write("cxg/docs/spec/共识-coupon-m1.md", "# 共识\n")
        self.write("saas-mall/docs/spec/共识-pay-m1.md", "# 共识\n")
        self.git("add", ".")
        self.git("commit", "-qm", "base multi business")
        self.git("branch", "-M", "main")
        self.git("checkout", "-qb", "feature/scope")
        # saas conflict should be ignored by cxg scope
        self.write("saas-mall/docs/spec/共识-quote-m1.md", "# 共识\n")
        self.write("cxg/docs/spec/共识-coupon-m2.md", "# 共识\n")
        self.git("add", ".")
        self.git("commit", "-qm", "cxg new slug + saas conflict")
        code, data = self.run_gate("--base", "main", "--head", "feature/scope", "--scope", "cxg")
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])
        self.assertEqual(data["docs_prefix"], "cxg/docs")
        self.assertEqual(list(data["checked_slugs"]), ["cxg/docs/spec/共识-coupon-m2.md"])
        # cxg conflict now
        self.write("cxg/docs/spec/共识-order-m1.md", "# 共识\n")
        self.git("add", ".")
        self.git("commit", "-qm", "cxg conflict")
        code, data = self.run_gate("--base", "main", "--head", "feature/scope", "--scope", "cxg")
        self.assertEqual(code, 1)
        self.assertEqual(data["conflicts"][0]["slug"], "m1")
        self.assertEqual(data["conflicts"][0]["path"], "cxg/docs/spec/共识-order-m1.md")

    def test_invalid_ref_exits_2(self) -> None:
        code, data = self.run_gate("--base", "no-such-ref", "--head", "feature/m1")
        self.assertEqual(code, 2)
        self.assertFalse(data["ok"])


if __name__ == "__main__":
    unittest.main()
