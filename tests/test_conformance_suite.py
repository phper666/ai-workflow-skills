#!/usr/bin/env python3
"""M2 黄金场景套件配置与 baseline 检查。"""

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "conformance"))
import checks as checks_mod  # noqa: E402
import runner as runner_mod  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
