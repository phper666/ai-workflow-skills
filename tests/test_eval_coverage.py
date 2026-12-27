#!/usr/bin/env python3
"""Eval 覆盖基线静态检查：触发用例覆盖全部 skills，行为场景/夹具存在。"""

from __future__ import annotations

import json
import re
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

    def test_behavior_prompts_reference_existing_skill_paths(self) -> None:
        data = json.loads(SCENARIOS.read_text(encoding="utf-8"))
        for scenario in data["scenarios"]:
            sid = scenario["id"]
            refs = re.findall(r"\{skill_root\}/([^\s`，。；（）]+)", scenario["prompt"])
            for ref in refs:
                if ref.endswith("SKILL.md"):
                    self.assertTrue(ref.startswith("core/skills/"), f"{sid}: stale skill path {ref}")
                    self.assertTrue((REPO_ROOT / ref).is_file(), f"{sid}: missing {ref}")
                elif "/scripts/" in ref and not ref.endswith("/"):
                    self.assertTrue((REPO_ROOT / ref).is_file(), f"{sid}: missing {ref}")

    def test_behavior_scenarios_cover_all_skills(self) -> None:
        data = json.loads(SCENARIOS.read_text(encoding="utf-8"))
        skills = sorted(p.name for p in (REPO_ROOT / "core/skills").glob("phper666-*"))
        covered: set[str] = set()
        for scenario in data["scenarios"]:
            for part in scenario.get("skill", "").split("+"):
                name = part.strip()
                if name:
                    covered.add(name)
        self.assertEqual(covered, set(skills))

    def test_latest_behavior_baseline_covers_all_scenarios(self) -> None:
        scenario_data = json.loads(SCENARIOS.read_text(encoding="utf-8"))
        required = {s["id"] for s in scenario_data["scenarios"]}
        baselines = sorted((BEHAVIOR / "results").glob("baseline-*.json"))
        self.assertTrue(baselines, "missing behavior baseline JSON")
        latest = baselines[-1]
        data = json.loads(latest.read_text(encoding="utf-8"))
        results = data.get("results", [])
        covered = {r.get("scenario") for r in results if isinstance(r, dict)}
        waiver = data.get("coverage_waiver") or {}
        allowed_missing = set(waiver.get("missing_scenarios", []))
        allowed_failed = set(waiver.get("failed_scenarios", []))
        missing = required - covered
        self.assertFalse(
            missing - allowed_missing,
            f"{latest.name}: baseline missing scenarios {sorted(missing)}",
        )
        self.assertFalse(
            covered - required,
            f"{latest.name}: baseline has unknown scenarios {sorted(covered - required)}",
        )
        summary = data.get("summary") or {}
        self.assertEqual(summary.get("total"), len(results), latest.name)
        self.assertEqual(
            summary.get("passed"),
            sum(1 for r in results if r.get("pass")),
            latest.name,
        )
        failed = {
            r.get("scenario") for r in results if isinstance(r, dict) and not r.get("pass")
        }
        self.assertFalse(
            failed - allowed_failed,
            f"{latest.name}: failing baseline scenarios {sorted(failed)}",
        )
        if waiver:
            for key in ("owner", "expires", "reason"):
                self.assertTrue(waiver.get(key), f"{latest.name}: waiver missing {key}")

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
            "workflow-setup-ask-001",
            "workflow-setup-missing-repo-001",
            "bugfix-staging-001",
            "contract-generate-001",
            "tech-design-regular-001",
            "change-propagation-001",
            "git-commit-001",
            "git-rollback-001",
            "git-pr-001",
            "git-worktree-001",
            "consensus-scan-001",
            "project-overview-001",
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
