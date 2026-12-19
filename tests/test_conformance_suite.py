#!/usr/bin/env python3
"""M2 黄金场景套件配置与 baseline 检查。"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "conformance"))
import checks as checks_mod  # noqa: E402
import compare_platforms as compare_mod  # noqa: E402
import runner as runner_mod  # noqa: E402
import summarize as summarize_mod  # noqa: E402


class ConformanceSuiteTests(unittest.TestCase):
    def test_config_has_all_12_scenarios_and_files(self) -> None:
        scenarios = runner_mod.load_scenarios()
        self.assertEqual(runner_mod.check_config(scenarios), [])
        self.assertEqual(
            [s["id"] for s in scenarios], [f"S{i:02d}" for i in range(1, 13)]
        )
        for sc in scenarios:
            self.assertTrue((REPO_ROOT / sc["fixture"]).is_dir())
            self.assertTrue((REPO_ROOT / sc["prompt_file"]).is_file())
            self.assertTrue((REPO_ROOT / sc["answers_file"]).is_file())
            self.assertIn(sc["id"], checks_mod.CHECKERS)
            self.assertIn(sc["id"], checks_mod.SIGNATURES)

    def test_fixtures_fail_checkers_before_agent(self) -> None:
        for sc in runner_mod.load_scenarios():
            with self.subTest(scenario=sc["id"]):
                tmp = Path(tempfile.mkdtemp(prefix=f"conformance-baseline-{sc['id']}-"))
                self.addCleanup(lambda: shutil.rmtree(tmp, ignore_errors=True))
                shutil.copytree(REPO_ROOT / sc["fixture"], tmp, dirs_exist_ok=True)
                assertions, forbidden = checks_mod.CHECKERS[sc["id"]](tmp)
                failed = [a for a in assertions if not a["pass"]]
                hits = [f for f in forbidden if f["hit"]]
                self.assertTrue(
                    failed or hits,
                    f"{sc['id']} baseline fixture unexpectedly passes; checker is vacuous",
                )

    def test_subcases_config_and_baseline_fail(self) -> None:
        scenarios = runner_mod.load_scenarios("subcases")
        self.assertEqual(
            runner_mod.check_config(scenarios, require_standard_ids=False), []
        )
        self.assertEqual(
            [s["id"] for s in scenarios],
            [
                "S06-freeze",
                "S07-regular",
                "S07-security",
                "S08-nontrivial",
                "S08-security",
                "S11-gh401",
            ],
        )
        for sc in scenarios:
            self.assertIn(sc["id"], checks_mod.SIGNATURES)
            with self.subTest(scenario=sc["id"]):
                workdir = runner_mod.prepare_workspace(sc)
                self.addCleanup(lambda: shutil.rmtree(workdir, ignore_errors=True))
                assertions, forbidden = checks_mod.CHECKERS[sc["id"]](workdir)
                failed = [a for a in assertions if not a["pass"]]
                hits = [f for f in forbidden if f["hit"]]
                self.assertTrue(
                    failed or hits,
                    f"{sc['id']} baseline fixture unexpectedly passes; checker is vacuous",
                )

    def test_extended_suite_and_platform_compare(self) -> None:
        scenarios = runner_mod.load_scenarios("extended")
        self.assertEqual(
            runner_mod.check_config(scenarios, require_standard_ids=False), []
        )
        self.assertEqual([s["id"] for s in scenarios], [f"S{i}" for i in range(13, 19)])
        for sc in scenarios:
            with self.subTest(scenario=sc["id"]):
                workdir = runner_mod.prepare_workspace(sc)
                self.addCleanup(lambda: shutil.rmtree(workdir, ignore_errors=True))
                assertions, forbidden = checks_mod.CHECKERS[sc["id"]](workdir)
                failed = [a for a in assertions if not a["pass"]]
                hits = [f for f in forbidden if f["hit"]]
                self.assertTrue(
                    failed or hits, f"{sc['id']} baseline passes; checker vacuous"
                )
                self.assertIn(sc["id"], checks_mod.SIGNATURES)
        # compare_platforms: equal pairs match, differing semantic is flagged
        tmp = Path(tempfile.mkdtemp(prefix="conformance-compare-"))
        self.addCleanup(lambda: shutil.rmtree(tmp, ignore_errors=True))
        for platform in ("opencode", "dsh"):
            out = tmp / platform / "model" / "S13"
            out.mkdir(parents=True)
            payload = {
                "platform": platform,
                "model": {"id": "model"},
                "scenario_id": "S13",
                "repeat": 1,
                "verdict": "PASS",
                "hard_assertions": [{"id": "S13-A1", "pass": True}],
                "forbidden_events": [{"id": "S13-F1", "hit": False}],
                "artifact_signature": {
                    "created_files": ["docs/spec/gate-a-checklist.md"],
                    "modified_files": [],
                    "removed_files": [],
                    "semantic": {"gate_exists": True},
                },
            }
            (out / "1.json").write_text(json.dumps(payload), encoding="utf-8")
        rows = compare_mod.load_results([tmp])
        summary = compare_mod.compare(rows)
        self.assertEqual(summary["scenarios"][0]["semantic_match"], 1)
        self.assertIn(
            "全部场景 verdict/硬断言/语义签名一致", compare_mod.render_markdown(summary)
        )

    def test_summarize_aggregates_results(self) -> None:
        tmp = Path(tempfile.mkdtemp(prefix="conformance-summary-"))
        self.addCleanup(lambda: shutil.rmtree(tmp, ignore_errors=True))
        sample = tmp / "opencode" / "model" / "S01"
        sample.mkdir(parents=True)
        payload = {
            "platform": "opencode",
            "model": {"id": "model"},
            "scenario_id": "S01",
            "scenario_name": "demo",
            "repeat": 1,
            "verdict": "PASS",
            "hard_assertions": [{"id": "S01-A1", "pass": True}],
            "forbidden_events": [{"id": "S01-F1", "hit": False}],
        }
        (sample / "1.json").write_text(
            __import__("json").dumps(payload), encoding="utf-8"
        )
        summary = summarize_mod.summarize(summarize_mod.load_results([tmp]))
        self.assertEqual(summary["groups"][0]["passed_runs"], 1)
        self.assertEqual(summary["groups"][0]["assertions_passed"], 1)
        md = summarize_mod.render_markdown(summary)
        self.assertIn("1/1 PASS", md)


if __name__ == "__main__":
    unittest.main()
