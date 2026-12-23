#!/usr/bin/env python3
"""Eval 覆盖基线静态检查：触发用例覆盖全部 skills，行为场景/夹具存在。"""

from __future__ import annotations

import json
import unittest
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
EVALS = REPO_ROOT / "evals" / "evals.json"
SCENARIOS = REPO_ROOT / "evals" / "workflow-behavior" / "scenarios.json"
BEHAVIOR = REPO_ROOT / "evals" / "workflow-behavior"


class EvalCoverageTests(unittest.TestCase):
    def test_trigger_cases_cover_all_skills_positive_and_negative(self) -> None:
        skills = sorted(p.name for p in (REPO_ROOT / "core/skills").glob("phper666-*"))
        data = json.loads(EVALS.read_text(encoding="utf-8"))
        cases = data["evals"]
        ids = [c["id"] for c in cases]
        self.assertEqual(len(ids), len(set(ids)), "duplicate trigger eval id")
        by_skill: dict[str, dict[str, int]] = defaultdict(
            lambda: {"should_trigger": 0, "should_not_trigger": 0}
        )
        for case in cases:
            self.assertTrue(case.get("prompt"), case.get("id"))
            self.assertIsInstance(case.get("assertions"), list, case.get("id"))
            self.assertTrue(case["assertions"], case.get("id"))
            self.assertIn(case["type"], ("should_trigger", "should_not_trigger"))
            by_skill[case["skill"]][case["type"]] += 1
        self.assertEqual(sorted(by_skill), skills)
        for skill in skills:
            self.assertGreaterEqual(by_skill[skill]["should_trigger"], 1, skill)
            self.assertGreaterEqual(by_skill[skill]["should_not_trigger"], 1, skill)

    def test_behavior_scenarios_cover_critical_modes_and_fixtures(self) -> None:
        data = json.loads(SCENARIOS.read_text(encoding="utf-8"))
        scenarios = data["scenarios"]
        ids = [s["id"] for s in scenarios]
        self.assertEqual(len(ids), len(set(ids)), "duplicate behavior scenario id")
        required = {
            "consensus-doc-create-001",
            "implement-no-tools-001",
            "implement-with-tools-001",
            "story-clarify-001",
            "story-ticket-create-001",
            "story-delivery-verify-001",
            "qa-contract-review-001",
            "lessons-retrieval-001",
            "story-delivery-verify-pass-001",
            "workflow-setup-initial-001",
            "workflow-setup-tools-001",
            "workflow-setup-rerun-001",
            "tech-design-complex-001",
            "workflow-setup-phase09-001",
            "bugfix-staging-001",
            "contract-generate-001",
            "tech-design-regular-001",
            "change-propagation-001",
        }
        self.assertTrue(required.issubset(set(ids)), sorted(required - set(ids)))
        for scenario in scenarios:
            sid = scenario["id"]
            fixture = BEHAVIOR / scenario["fixture"]
            self.assertTrue(fixture.is_dir(), f"{sid}: {fixture}")
            self.assertTrue(list(fixture.rglob("*")), f"{sid}: empty fixture")
            self.assertIn("{skill_root}", scenario["prompt"], sid)
            self.assertTrue(scenario.get("assertions"), sid)
            for tag in scenario.get("git", {}).get("tags", []):
                self.assertTrue(isinstance(tag, str) and tag, sid)


if __name__ == "__main__":
    unittest.main()
