#!/usr/bin/env python3
"""scripts/acceptance_gate.py 阈值/负向测试。"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "acceptance_gate.py"


def trigger_payload(passed: int, neg_pass: int = 5) -> dict:
    return {
        "summary": {
            "platform": "demo",
            "total": 19,
            "passed": passed,
            "should_trigger_passed": passed - 5,
            "should_trigger_total": 14,
            "should_not_trigger_passed": neg_pass,
            "should_not_trigger_total": 5,
            "failed": [],
        }
    }


def conformance_payload(
    passed: int, asserts_pass: int, forbidden: int, failures: list[dict] | None = None
) -> dict:
    return {
        "groups": [
            {
                "platform": "demo",
                "model": "opencode-go/deepseek-v4.1-flash",
                "skills_commits": ["abc1234"],
                "total_runs": 36 if passed >= 35 else 18,
                "passed_runs": passed,
                "assertions_passed": asserts_pass,
                "assertions_total": asserts_pass if asserts_pass else 1,
                "forbidden_hits": forbidden,
                "failures": failures or [],
            }
        ]
    }


class AcceptanceGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="acceptance-gate-"))
        self.addCleanup(
            lambda: __import__("shutil").rmtree(self.tmp, ignore_errors=True)
        )
        manifest = self.tmp / "platforms/demo/manifest.yml"
        manifest.parent.mkdir(parents=True)
        manifest.write_text(
            "platform: demo\ndisplay_name: Demo\nsupport_tier: tier1\nverified: true\n"
            "capabilities:\n  skill_discovery: true\n  shell: false\n",
            encoding="utf-8",
        )
        (self.tmp / "trigger.json").write_text(
            json.dumps(trigger_payload(19)), encoding="utf-8"
        )
        self.main = conformance_payload(36, 100, 0)
        (self.tmp / "main.json").write_text(json.dumps(self.main), encoding="utf-8")
        self.sub = conformance_payload(18, 30, 0)
        (self.tmp / "sub.json").write_text(json.dumps(self.sub), encoding="utf-8")
        (self.tmp / "ext.json").write_text(json.dumps(self.sub), encoding="utf-8")
        self.config = {
            "baseline": "abc1234",
            "platforms": {
                "demo": {
                    "claimed_tier": "tier1",
                    "trigger": "trigger.json",
                    "main": "main.json",
                    "subcases": "sub.json",
                    "extended": "ext.json",
                }
            },
        }
        (self.tmp / "config.json").write_text(json.dumps(self.config), encoding="utf-8")

    def run_gate(self) -> tuple[int, dict]:
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--config",
                str(self.tmp / "config.json"),
                "--root",
                str(self.tmp),
            ],
            text=True,
            capture_output=True,
        )
        return proc.returncode, json.loads(proc.stdout)

    def test_positive_tier1(self) -> None:
        rc, report = self.run_gate()
        self.assertEqual(rc, 0, report)
        self.assertTrue(report["ok"])

    def test_tier1_rejects_low_trigger(self) -> None:
        (self.tmp / "trigger.json").write_text(
            json.dumps(trigger_payload(17)), encoding="utf-8"
        )
        rc, report = self.run_gate()
        self.assertEqual(rc, 1)
        self.assertTrue(any("trigger eval passed" in e for e in report["errors"]))

    def test_tier1_rejects_forbidden(self) -> None:
        (self.tmp / "main.json").write_text(
            json.dumps(conformance_payload(36, 100, 1)), encoding="utf-8"
        )
        rc, report = self.run_gate()
        self.assertEqual(rc, 1)
        self.assertTrue(any("forbidden" in e for e in report["errors"]))

    def test_tier1_rejects_unknown_capability(self) -> None:
        manifest = self.tmp / "platforms/demo/manifest.yml"
        manifest.write_text(
            manifest.read_text(encoding="utf-8") + "  mcp: unknown\n", encoding="utf-8"
        )
        rc, report = self.run_gate()
        self.assertEqual(rc, 1)
        self.assertTrue(any("unknown=['mcp']" in e for e in report["errors"]))

    def _enable_trigger_waiver(
        self, current_total: int = 34, actual_evals: int = 34
    ) -> None:
        (self.tmp / "evals").mkdir(exist_ok=True)
        (self.tmp / "evals/evals.json").write_text(
            json.dumps({"evals": [{"id": f"case-{i}"} for i in range(actual_evals)]}),
            encoding="utf-8",
        )
        self.config["trigger_total_waiver"] = {
            "current_total": current_total,
            "accepted_total": 19,
            "reason": "demo waiver",
            "owner": "tester",
            "expires": "2027-01-31",
        }
        (self.tmp / "config.json").write_text(json.dumps(self.config), encoding="utf-8")

    def test_trigger_total_waiver_accepts_legacy_results_and_warns(self) -> None:
        self._enable_trigger_waiver()
        rc, report = self.run_gate()
        self.assertEqual(rc, 0, report)
        self.assertTrue(any("trigger_total_waiver" in w for w in report["warnings"]))

    def test_trigger_total_waiver_current_total_mismatch_fails(self) -> None:
        self._enable_trigger_waiver(current_total=34, actual_evals=33)
        rc, report = self.run_gate()
        self.assertEqual(rc, 1, report)
        self.assertTrue(
            any(
                "trigger_total_waiver current_total=34, evals.json=33" in e
                for e in report["errors"]
            )
        )

    def test_manifest_tier_mismatch(self) -> None:
        manifest = self.tmp / "platforms/demo/manifest.yml"
        manifest.write_text(
            manifest.read_text(encoding="utf-8").replace(
                "support_tier: tier1", "support_tier: tier2"
            ),
            encoding="utf-8",
        )
        rc, report = self.run_gate()
        self.assertEqual(rc, 1)
        self.assertTrue(any("manifest support_tier" in e for e in report["errors"]))

    def test_repo_trigger_waiver_matches_evals_total(self) -> None:
        acceptance = json.loads(
            (REPO_ROOT / "docs/platform-acceptance.json").read_text(encoding="utf-8")
        )
        evals = json.loads((REPO_ROOT / "evals/evals.json").read_text(encoding="utf-8"))
        waiver = acceptance.get("trigger_total_waiver")
        if isinstance(waiver, dict):
            self.assertEqual(
                waiver.get("current_total"),
                len(evals.get("evals", [])),
                "docs/platform-acceptance.json trigger_total_waiver.current_total 必须与 evals.json 一致",
            )


if __name__ == "__main__":
    unittest.main()
