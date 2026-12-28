#!/usr/bin/env python3
"""G5 变更传播引用图扫描脚本测试（stdlib-only，不调模型）。"""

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
    REPO_ROOT / "core/skills/phper666-teamflow-change-propagation/scripts/ref_scan.py"
)


class RefScanTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="ref-scan-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        files = {
            "docs/spec/共识-订单-m1.md": (
                "# 共识\n\n| CON-R-m1-001 | 库存不足 409 |\n| CON-R-m1-002 | 仅本人可查看 |\n"
            ),
            "docs/api/jira-DH-1-m1-api-contract.md": (
                "# 契约\n\n引用 CON-R-m1-001（创建订单）。\n再次引用 CON-R-m1-001。\n"
            ),
            "docs/qa/DH-1-test-cases.md": (
                "# QA\n\nTC-1 覆盖 CON-R-m1-001 与 CON-R-m1-002。\n"
            ),
            "docs/design/other.md": "# 设计\n\n仅提规则 CON-R-m1-0010（相似但不匹配）。\n",
        }
        for rel, text in files.items():
            path = self.tmp / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def run_scan(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SCRIPT), "scan", *args],
            cwd=REPO_ROOT,
            text=True,
            capture_output=True,
        )

    def test_scan_json_finds_references_and_ignores_similar_rule(self) -> None:
        proc = self.run_scan(
            "--repo", str(self.tmp), "--rule", "CON-R-m1-001", "--json"
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["rules"], ["CON-R-m1-001"])
        self.assertEqual(data["summary"]["CON-R-m1-001"]["total"], 4)
        kinds = data["summary"]["CON-R-m1-001"]["by_kind"]
        self.assertEqual(kinds.get("api"), 2)
        self.assertEqual(kinds.get("qa"), 1)
        self.assertEqual(kinds.get("consensus"), 1)
        self.assertNotIn(
            "docs/design/other.md", data["summary"]["CON-R-m1-001"]["paths"]
        )
        snippets = [r["snippet"] for r in data["references"]]
        self.assertTrue(any("CON-R-m1-001" in s for s in snippets))

    def test_rules_file_and_write_impact_skips_existing_until_force(self) -> None:
        rules_file = self.tmp / "rules.txt"
        rules_file.write_text(
            "# changed rules\nCON-R-m1-001\nCON-R-m1-002\n", encoding="utf-8"
        )
        existing = self.tmp / "docs/spec/影响清单-CON-R-m1-002.md"
        existing.write_text("人工维护内容\n", encoding="utf-8")
        proc = self.run_scan(
            "--repo",
            str(self.tmp),
            "--rules-file",
            str(rules_file),
            "--write-impact",
            "--json",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        written = data["impact_files"]
        skipped = data["existing_skipped"]
        self.assertEqual(
            written, [str(self.tmp.resolve() / "docs/spec/影响清单-CON-R-m1-001.md")]
        )
        self.assertEqual(len(skipped), 1)
        self.assertEqual(Path(skipped[0]).resolve(), existing.resolve())
        text = Path(written[0]).read_text(encoding="utf-8")
        self.assertIn("# 影响清单（CON-R-m1-001 变更）", text)
        self.assertIn("docs/api/jira-DH-1-m1-api-contract.md", text)
        self.assertIn("待复核", text)
        self.assertEqual(existing.read_text(encoding="utf-8"), "人工维护内容\n")

        proc2 = self.run_scan(
            "--repo",
            str(self.tmp),
            "--rule",
            "CON-R-m1-002",
            "--write-impact",
            "--force",
            "--json",
        )
        self.assertEqual(proc2.returncode, 0, proc2.stderr)
        data2 = json.loads(proc2.stdout)
        self.assertEqual(len(data2["impact_files"]), 1)
        self.assertIn("待复核", existing.read_text(encoding="utf-8"))
        self.assertIn("CON-R-m1-002", existing.read_text(encoding="utf-8"))

    def test_no_references_still_writes_placeholder(self) -> None:
        proc = self.run_scan(
            "--repo",
            str(self.tmp),
            "--rule",
            "CON-R-none-999",
            "--write-impact",
            "--json",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["summary"]["CON-R-none-999"]["total"], 0)
        self.assertEqual(len(data["impact_files"]), 1)
        text = Path(data["impact_files"][0]).read_text(encoding="utf-8")
        self.assertIn("未扫描到文档引用", text)

    def test_refresh_impact_preserves_metadata_and_auto_assigns_owner(self) -> None:
        team_config = self.tmp / "docs/spec/团队配置.md"
        team_config.write_text(
            "roles:\n"
            "  pm: [local-user]\n"
            "  be: [local-user]\n"
            "  qa: [local-user]\n",
            encoding="utf-8",
        )
        (self.tmp / "团队成员目录.json").write_text(
            json.dumps(
                {
                    "schema": 1,
                    "members": [
                        {
                            "id": "local-user",
                            "name": "local-user",
                            "team": "研发",
                            "capabilities": ["pm", "be", "qa"],
                            "accounts": {"jira": "local-user"},
                            "status": "active",
                        }
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        impact = self.tmp / "docs/spec/影响清单-CON-R-m1-001.md"
        impact.write_text(
            "# 影响清单（CON-R-m1-001 变更）\n\n"
            "| 受影响产物 | 路径/行 | 类型 | 处理方式 | 责任人 | 状态 |\n"
            "|:--|:--|:--|:--|:--|:--|\n"
            "| `docs/api/jira-DH-1-m1-api-contract.md` | `docs/api/jira-DH-1-m1-api-contract.md:1` | api | 已同步 | alice | 已复核 |\n",
            encoding="utf-8",
        )
        contract = self.tmp / "docs/api/jira-DH-1-m1-api-contract.md"
        contract.write_text(
            "# 契约\n\n新增前置说明行\n\n引用 CON-R-m1-001（创建订单）。\n再次引用 CON-R-m1-001。\n",
            encoding="utf-8",
        )
        proc = self.run_scan(
            "--repo",
            str(self.tmp),
            "--rule",
            "CON-R-m1-001",
            "--rule",
            "CON-R-m1-002",
            "--refresh-impact",
            "--json",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(Path(data["impact_refreshed"][0]).resolve(), impact.resolve())
        text = impact.read_text(encoding="utf-8")
        self.assertIn("docs/api/jira-DH-1-m1-api-contract.md:5", text)
        self.assertIn("| 已同步 | alice | 已复核 |", text)

        new_impact = Path(data["impact_files"][0])
        self.assertTrue(new_impact.is_file())
        new_text = new_impact.read_text(encoding="utf-8")
        self.assertIn("local-user", new_text)
        self.assertIn("待复核", new_text)

    def test_git_diff_discovers_changed_rules(self) -> None:
        subprocess.run(["git", "-C", str(self.tmp), "init", "-q"], check=True)
        subprocess.run(
            ["git", "-C", str(self.tmp), "config", "user.email", "test@example.com"],
            check=True,
        )
        subprocess.run(
            ["git", "-C", str(self.tmp), "config", "user.name", "tester"],
            check=True,
        )
        subprocess.run(["git", "-C", str(self.tmp), "add", "."], check=True)
        subprocess.run(
            ["git", "-C", str(self.tmp), "commit", "-qm", "init"], check=True
        )
        consensus = self.tmp / "docs/spec/共识-订单-m1.md"
        consensus.write_text(
            consensus.read_text(encoding="utf-8") + "\n| CON-R-m1-003 | 新增规则 |\n",
            encoding="utf-8",
        )
        proc = self.run_scan("--repo", str(self.tmp), "--git-diff", "HEAD", "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["rules"], ["CON-R-m1-003"])
        self.assertEqual(data["summary"]["CON-R-m1-003"]["total"], 1)

        bad = self.run_scan(
            "--repo", str(self.tmp), "--git-diff", "no-such-base", "--json"
        )
        self.assertEqual(bad.returncode, 2)
        self.assertIn("error", json.loads(bad.stderr))

    def test_requires_rules_and_existing_repo(self) -> None:
        proc = self.run_scan("--repo", str(self.tmp))
        self.assertEqual(proc.returncode, 2)
        proc2 = self.run_scan("--repo", str(self.tmp / "missing"), "--rule", "R1")
        self.assertEqual(proc2.returncode, 2)


if __name__ == "__main__":
    unittest.main()
