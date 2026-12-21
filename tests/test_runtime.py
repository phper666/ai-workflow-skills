#!/usr/bin/env python3
"""运行时前置检查脚本测试（ensure-python.sh + validate wrapper）。"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "ensure-python.sh"


class RuntimePreflightTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="runtime-preflight-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))

    def run_script(self, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
        merged = os.environ.copy()
        if env:
            merged.update(env)
        return subprocess.run(
            ["bash", str(SCRIPT), *args],
            capture_output=True,
            text=True,
            env=merged,
        )

    def fake_python(self, body: str) -> str:
        path = self.tmp / "python3"
        path.write_text("#!/usr/bin/env bash\n" + body + "\n", encoding="utf-8")
        path.chmod(0o755)
        return str(path)

    def test_current_python_passes_json(self) -> None:
        proc = self.run_script("--check")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertTrue(data["ok"])
        self.assertEqual(data["runtime"], "python3")
        self.assertEqual(data["required"], ">=3.10")

    def test_missing_python_reports_json_and_install_hint(self) -> None:
        proc = self.run_script(
            "--check", env={"PYTHON_BIN": str(self.tmp / "no-python")}
        )
        self.assertEqual(proc.returncode, 2)
        data = json.loads(proc.stdout)
        self.assertFalse(data["ok"])
        self.assertEqual(data["error"], "runtime_unavailable")
        self.assertIn("install_command", data)
        self.assertIn("manual_url", data)

    def test_old_python_reports_too_old(self) -> None:
        fake = self.fake_python('echo "3.9.18"')
        proc = self.run_script("--check", env={"PYTHON_BIN": fake})
        self.assertEqual(proc.returncode, 2)
        data = json.loads(proc.stdout)
        self.assertEqual(data["error"], "runtime_too_old")
        self.assertEqual(data["version"], "3.9.18")

    def test_broken_python_reports_runtime_error(self) -> None:
        fake = self.fake_python("exit 1")
        proc = self.run_script("--check", env={"PYTHON_BIN": fake})
        self.assertEqual(proc.returncode, 2)
        data = json.loads(proc.stdout)
        self.assertEqual(data["error"], "runtime_error")

    def test_quiet_mode_silent_on_success(self) -> None:
        proc = self.run_script("--check", "--quiet")
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout, "")

    def test_run_python_wrapper_runs_and_reports_runtime_error(self) -> None:
        proc = subprocess.run(
            ["bash", str(REPO_ROOT / "scripts/run-python.sh"), "-c", "print('ok')"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), "ok")
        missing = subprocess.run(
            ["bash", str(REPO_ROOT / "scripts/run-python.sh"), "-c", "print('x')"],
            capture_output=True,
            text=True,
            env={**os.environ, "PYTHON_BIN": str(self.tmp / "missing-python")},
        )
        self.assertEqual(missing.returncode, 2)
        data = json.loads(missing.stdout)
        self.assertEqual(data["error"], "runtime_unavailable")
        wrapper = subprocess.run(
            ["bash", str(REPO_ROOT / "scripts/workflow-check.sh"), "--help"],
            capture_output=True,
            text=True,
            env={**os.environ, "PYTHON_BIN": str(self.tmp / "missing-python")},
        )
        self.assertEqual(wrapper.returncode, 2)
        self.assertEqual(json.loads(wrapper.stdout)["error"], "runtime_unavailable")

    def test_validator_wrapper_gives_error_when_python_missing(self) -> None:
        proc = subprocess.run(
            [
                "bash",
                str(REPO_ROOT / "scripts/validate/validate-consensus.sh"),
                "docs/spec/共识-x.md",
            ],
            capture_output=True,
            text=True,
            env={**os.environ, "PYTHON_BIN": str(self.tmp / "missing-python")},
        )
        self.assertEqual(proc.returncode, 2)
        data = json.loads(proc.stdout)
        self.assertEqual(data["error"], "runtime_unavailable")


if __name__ == "__main__":
    unittest.main()
