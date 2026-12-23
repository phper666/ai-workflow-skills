#!/usr/bin/env python3
"""工具链能力扩展的真实集成测试。

运行：python3 -m unittest discover -s tests -v
依赖：Python 3 标准库 unittest（无需 PyYAML）；被测执行器由 `TOOLCHAIN_RUNTIME`
选择 node / bun / python3。可用 `sh tests/run-tests.sh` 对可用运行时跑同一套用例。
测试会用临时 fixture 可执行文件真实启动子进程，验证：
- 配置校验 / 安全不可豁免
- preflight 判级矩阵 / fallback / 缺失阻断
- provider 执行、解析、证据落盘、只回摘要
- 自定义 JSON provider 扩展
- skill 文档契约（文件存在且接线正确）
"""

from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLCHAIN = (
    REPO_ROOT / "core/skills/phper666-teamflow-implement-discipline" / "scripts" / "toolchain"
)


def base_config() -> dict:
    return {
        "version": 1,
        "providers": {
            "fake-eslint": {
                "capability": "lint",
                "detect": "fake-eslint --version",
                "run": "fake-eslint lint",
                "version_regex": r"(\d+\.\d+\.\d+)",
                "timeout": 30,
                "output": "eslint-json",
            },
            "fake-tsc": {
                "capability": "typecheck",
                "detect": "fake-tsc --version",
                "run": "fake-tsc check",
                "version_regex": r"(\d+\.\d+\.\d+)",
                "timeout": 30,
                "output": "tsc-text",
            },
            "fake-ocr": {
                "capability": "code_review",
                "detect": "fake-ocr --version",
                "run": "fake-ocr review",
                "version_regex": r"(\d+\.\d+\.\d+)",
                "timeout": 30,
                "output": "exit-code",
            },
            "fake-semgrep": {
                "capability": "security_scan",
                "detect": "fake-semgrep --version",
                "run": "fake-semgrep scan",
                "version_regex": r"(\d+\.\d+\.\d+)",
                "timeout": 30,
                "output": "semgrep-json",
            },
        },
        "capabilities": {
            "lint": {
                "required_for": ["regular", "complex", "security_sensitive"],
                "provider": "fake-eslint",
                "fallback": [],
            },
            "typecheck": {
                "required_for": ["complex", "security_sensitive"],
                "provider": "fake-tsc",
                "fallback": [],
            },
            "code_review": {
                "required_for": ["complex", "security_sensitive"],
                "provider": "fake-ocr",
                "fallback": [],
            },
            "security_scan": {
                "required_for": ["security_sensitive"],
                "provider": "fake-semgrep",
                "fallback": [],
            },
        },
    }


class ToolchainTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="toolchain-test-"))
        self.addCleanup(self._cleanup)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.cfg_path = self.root / "docs" / "spec" / "tools.json"
        self.env = os.environ.copy()
        self.env["PATH"] = f"{self.bin}:{self.env.get('PATH', '')}"
        # 外部可用 TOOLCHAIN_RUNTIME=node|bun|python3 跑同一套用例（双实现一致性矩阵）。

    def _cleanup(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def write_config(self, config: dict | None = None) -> Path:
        config = config or base_config()
        self.cfg_path.parent.mkdir(parents=True, exist_ok=True)
        self.cfg_path.write_text(
            json.dumps(config, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return self.cfg_path

    def install_fake_tool(
        self,
        name: str,
        *,
        version: str = "1.2.3",
        stdout: str = "",
        stderr: str = "",
        run_exit: int = 0,
        detect_exit: int = 0,
    ) -> Path:
        path = self.bin / name
        script = f"""#!/bin/sh
for a in "$@"; do
  if [ "$a" = "--version" ]; then
    printf '%s\\n' {json.dumps(version)}
    exit {detect_exit}
  fi
done
cat <<'__STDOUT__'
{stdout}
__STDOUT__
cat <<'__STDERR__' >&2
{stderr}
__STDERR__
exit {run_exit}
"""
        path.write_text(script, encoding="utf-8")
        path.chmod(0o755)
        return path

    def run_cli(
        self, *args: str, cwd: Path | None = None, env: dict | None = None
    ) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["sh", str(TOOLCHAIN), *args],
            cwd=str(cwd or self.root),
            env=env or self.env,
            capture_output=True,
            text=True,
        )

    def assert_json(self, proc: subprocess.CompletedProcess) -> dict:
        self.assertTrue(proc.stdout.strip(), f"stdout empty; stderr={proc.stderr!r}")
        return json.loads(proc.stdout)


class ValidateTests(ToolchainTestCase):
    def test_template_config_is_valid(self) -> None:
        proc = self.run_cli(
            "validate",
            "--config",
            str(REPO_ROOT / "core/templates" / "tools.json"),
            cwd=REPO_ROOT,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        data = self.assert_json(proc)
        self.assertTrue(data["ok"])
        self.assertEqual(
            set(data["capabilities"]),
            {"lint", "typecheck", "code_review", "security_scan"},
        )
        self.assertIn(data["runtime"], {"node", "bun", "python3"})
        self.assertTrue(data["runtime_version"])
        self.assertEqual(data["helper_version"], "1")

    def test_dispatcher_without_runtime_fails_actionably(self) -> None:
        empty_bin = self.root / "empty-bin"
        empty_bin.mkdir()
        env = os.environ.copy()
        env["PATH"] = str(empty_bin)
        env.pop("TOOLCHAIN_RUNTIME", None)
        sh = "/bin/sh" if Path("/bin/sh").exists() else "sh"
        proc = subprocess.run(
            [sh, str(TOOLCHAIN), "runtime"],
            cwd=str(self.root),
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("未找到可用运行时", proc.stderr)

    def test_unconfigured_capabilities_are_reported_not_blocking(self) -> None:
        cfg = base_config()
        for cap in ("typecheck", "code_review", "security_scan"):
            del cfg["capabilities"][cap]
        self.write_config(cfg)
        self.install_fake_tool("fake-eslint")
        proc = self.run_cli(
            "preflight", "--config", str(self.cfg_path), "--level", "security_sensitive"
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        data = self.assert_json(proc)
        self.assertTrue(data["ok"])
        self.assertEqual(
            {item["capability"] for item in data["not_configured"]},
            {"typecheck", "code_review", "security_scan"},
        )
        self.assertEqual(data["blocked"], [])

    def test_run_unconfigured_capability_is_blocked_with_clear_error(self) -> None:
        cfg = base_config()
        del cfg["capabilities"]["security_scan"]
        self.write_config(cfg)
        proc = self.run_cli(
            "run",
            "--config",
            str(self.cfg_path),
            "--level",
            "security_sensitive",
            "--capability",
            "security_scan",
        )
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        data = self.assert_json(proc)
        self.assertEqual(data["status"], "blocked")
        self.assertTrue(any("未配置" in error for error in data["errors"]))

    def test_runtime_command_reports_runtime(self) -> None:
        proc = self.run_cli("runtime")
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        data = self.assert_json(proc)
        expected = os.environ.get("TOOLCHAIN_RUNTIME")
        if expected:
            expected_norm = "python3" if expected == "python" else expected
            self.assertEqual(data["runtime"], expected_norm)
        else:
            self.assertIn(data["runtime"], {"node", "bun", "python3"})
        self.assertTrue(data["runtime_version"])
        self.assertEqual(data["helper_version"], "1")

    def test_configured_capability_requires_provider(self) -> None:
        cfg = base_config()
        cfg["capabilities"]["security_scan"].pop("provider", None)
        self.write_config(cfg)
        proc = self.run_cli("validate", "--config", str(self.cfg_path))
        self.assertEqual(proc.returncode, 2, proc.stdout)
        data = self.assert_json(proc)
        self.assertFalse(data["ok"])
        self.assertTrue(
            any("security_scan" in e and "provider" in e for e in data["errors"])
        )

    def test_provider_capability_mismatch_rejected(self) -> None:
        cfg = base_config()
        cfg["capabilities"]["lint"]["provider"] = "fake-tsc"
        self.write_config(cfg)
        proc = self.run_cli("validate", "--config", str(self.cfg_path))
        self.assertEqual(proc.returncode, 2)
        data = self.assert_json(proc)
        self.assertTrue(any("fake-tsc" in e and "lint" in e for e in data["errors"]))

    def test_partial_capability_subset_is_allowed(self) -> None:
        cfg = base_config()
        del cfg["capabilities"]["code_review"]
        self.write_config(cfg)
        proc = self.run_cli("validate", "--config", str(self.cfg_path))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        data = self.assert_json(proc)
        self.assertTrue(data["ok"])
        self.assertEqual(
            set(data["capabilities"]),
            {"lint", "typecheck", "security_scan"},
        )

    def test_empty_tools_config_is_allowed(self) -> None:
        self.write_config({"version": 1, "providers": {}, "capabilities": {}})
        proc = self.run_cli("validate", "--config", str(self.cfg_path))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue(self.assert_json(proc)["ok"])

    def test_version_boolean_rejected(self) -> None:
        cfg = base_config()
        cfg["version"] = True
        self.write_config(cfg)
        proc = self.run_cli("validate", "--config", str(self.cfg_path))
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        data = self.assert_json(proc)
        self.assertFalse(data["ok"])
        self.assertIn("version 必须为 1", data["errors"])

    def test_relative_config_resolves_against_root_not_cwd(self) -> None:
        self.write_config()
        cwd = Path(tempfile.mkdtemp(prefix="toolchain-cwd-"))
        self.addCleanup(shutil.rmtree, cwd, True)
        stray = cwd / "docs" / "spec" / "tools.json"
        stray.parent.mkdir(parents=True)
        stray.write_text('{"version": 99}', encoding="utf-8")
        proc = self.run_cli(
            "validate",
            "--config",
            "docs/spec/tools.json",
            "--root",
            str(self.root),
            cwd=cwd,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        data = self.assert_json(proc)
        self.assertTrue(data["ok"])
        self.assertEqual(Path(data["config"]).resolve(), self.cfg_path.resolve())


class PreflightTests(ToolchainTestCase):
    def test_regular_only_requires_lint(self) -> None:
        cfg = base_config()
        self.write_config(cfg)
        self.install_fake_tool("fake-eslint", version="9.0.1")
        proc = self.run_cli(
            "preflight", "--config", str(self.cfg_path), "--level", "regular"
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        data = self.assert_json(proc)
        self.assertTrue(data["ok"])
        resolved = {item["capability"]: item for item in data["resolved"]}
        self.assertEqual(set(resolved), {"lint"})
        self.assertEqual(resolved["lint"]["provider"], "fake-eslint")
        self.assertEqual(resolved["lint"]["version"], "9.0.1")

    def test_complex_blocks_when_typecheck_and_review_missing(self) -> None:
        self.write_config()
        self.install_fake_tool("fake-eslint")
        proc = self.run_cli(
            "preflight", "--config", str(self.cfg_path), "--level", "complex"
        )
        self.assertEqual(proc.returncode, 2, proc.stdout)
        data = self.assert_json(proc)
        self.assertFalse(data["ok"])
        blocked = {item["capability"] for item in data["blocked"]}
        self.assertEqual(blocked, {"typecheck", "code_review"})
        for item in data["blocked"]:
            self.assertIn("hint", item)

    def test_fallback_provider_used_when_primary_detect_fails(self) -> None:
        cfg = base_config()
        cfg["providers"]["fake-biome"] = {
            "capability": "lint",
            "detect": "fake-biome --version",
            "run": "fake-biome check",
            "version_regex": r"(\d+\.\d+\.\d+)",
            "output": "exit-code",
        }
        cfg["capabilities"]["lint"]["fallback"] = ["fake-biome"]
        self.write_config(cfg)
        self.install_fake_tool("fake-eslint", detect_exit=1)
        self.install_fake_tool("fake-biome", version="2.3.4")
        proc = self.run_cli(
            "preflight", "--config", str(self.cfg_path), "--level", "regular"
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        data = self.assert_json(proc)
        lint = next(item for item in data["resolved"] if item["capability"] == "lint")
        self.assertEqual(lint["provider"], "fake-biome")
        self.assertTrue(lint["fallback_used"])
        self.assertEqual(lint["version"], "2.3.4")

    def test_security_sensitive_blocks_without_security_provider(self) -> None:
        self.write_config()
        for name in ("fake-eslint", "fake-tsc", "fake-ocr"):
            self.install_fake_tool(name)
        proc = self.run_cli(
            "preflight", "--config", str(self.cfg_path), "--level", "security_sensitive"
        )
        self.assertEqual(proc.returncode, 2)
        data = self.assert_json(proc)
        blocked = {item["capability"] for item in data["blocked"]}
        self.assertIn("security_scan", blocked)

    def test_security_sensitive_passes_with_fallback_security_provider(self) -> None:
        cfg = base_config()
        cfg["providers"]["fake-gitleaks"] = {
            "capability": "security_scan",
            "detect": "fake-gitleaks --version",
            "run": "fake-gitleaks scan",
            "version_regex": r"(\d+\.\d+\.\d+)",
            "output": "exit-code",
        }
        cfg["capabilities"]["security_scan"]["fallback"] = ["fake-gitleaks"]
        self.write_config(cfg)
        for name in ("fake-eslint", "fake-tsc", "fake-ocr"):
            self.install_fake_tool(name)
        self.install_fake_tool("fake-semgrep", detect_exit=1)
        self.install_fake_tool("fake-gitleaks", version="8.20.0")
        proc = self.run_cli(
            "preflight", "--config", str(self.cfg_path), "--level", "security_sensitive"
        )
        self.assertEqual(proc.returncode, 0, proc.stdout)
        data = self.assert_json(proc)
        sec = next(
            item for item in data["resolved"] if item["capability"] == "security_scan"
        )
        self.assertEqual(sec["provider"], "fake-gitleaks")
        self.assertTrue(sec["fallback_used"])


class RunProviderTests(ToolchainTestCase):
    def test_eslint_json_parse_and_evidence_summary_only(self) -> None:
        self.write_config()
        payload = json.dumps(
            [
                {
                    "filePath": "a.js",
                    "errorCount": 1,
                    "warningCount": 2,
                    "fatalErrorCount": 0,
                }
            ]
        )
        self.install_fake_tool(
            "fake-eslint",
            version="9.0.1",
            stdout=payload,
            stderr="stderr-note",
            run_exit=1,
        )
        proc = self.run_cli(
            "run",
            "--config",
            str(self.cfg_path),
            "--level",
            "complex",
            "--capability",
            "lint",
            "--evidence-dir",
            ".workflow/evidence",
        )
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        data = self.assert_json(proc)
        self.assertEqual(data["provider"], "fake-eslint")
        self.assertEqual(data["version"], "9.0.1")
        self.assertEqual(data["status"], "fail")
        self.assertEqual(data["counts"], {"errors": 1, "warnings": 2})
        self.assertEqual(data["severity_counts"], {"BLOCKER": 1, "MAJOR": 2})
        self.assertFalse(data["fallback_used"])
        raw_log = self.root / data["raw_log"]
        self.assertTrue(raw_log.is_file())
        self.assertIn("errorCount", raw_log.read_text(encoding="utf-8"))
        evidence = json.loads(
            (self.root / data["evidence_file"]).read_text(encoding="utf-8")
        )
        self.assertEqual(evidence["provider"], "fake-eslint")
        self.assertEqual(evidence["status"], "fail")
        self.assertNotIn("stderr-note", proc.stdout)

    def test_exit_code_provider_raw_output_stays_in_file(self) -> None:
        self.write_config()
        marker = "RAW_MARKER_REVIEW_OUTPUT_SHOULD_NOT_ENTER_CONTEXT"
        self.install_fake_tool(
            "fake-ocr", version="1.14.9", stdout=marker + "\n", run_exit=0
        )
        proc = self.run_cli(
            "run",
            "--config",
            str(self.cfg_path),
            "--level",
            "complex",
            "--capability",
            "code_review",
            "--evidence-dir",
            ".workflow/evidence",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        data = self.assert_json(proc)
        self.assertEqual(data["status"], "pass")
        self.assertNotIn(marker, proc.stdout)
        raw_log = self.root / data["raw_log"]
        self.assertIn(marker, raw_log.read_text(encoding="utf-8"))

    def test_exit_code_provider_failure_returns_1(self) -> None:
        self.write_config()
        self.install_fake_tool("fake-ocr", stdout="findings found", run_exit=1)
        proc = self.run_cli(
            "run",
            "--config",
            str(self.cfg_path),
            "--level",
            "complex",
            "--capability",
            "code_review",
        )
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        data = self.assert_json(proc)
        self.assertEqual(data["status"], "fail")
        self.assertEqual(data["exit_code"], 1)

    def test_tsc_text_parser_counts_errors(self) -> None:
        self.write_config()
        out = (
            "src/a.ts(1,1): error TS2322: Type 'string' is not assignable to type 'number'.\n"
            "src/b.ts(2,3): error TS1005: ';' expected.\n"
        )
        self.install_fake_tool("fake-tsc", version="5.9.3", stdout=out, run_exit=2)
        proc = self.run_cli(
            "run",
            "--config",
            str(self.cfg_path),
            "--level",
            "complex",
            "--capability",
            "typecheck",
        )
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        data = self.assert_json(proc)
        self.assertEqual(data["counts"], {"errors": 2})
        self.assertEqual(data["severity_counts"], {"BLOCKER": 2})
        self.assertEqual(data["version"], "5.9.3")

    def test_semgrep_json_parser_and_severity_mapping(self) -> None:
        self.write_config()
        payload = json.dumps(
            {
                "results": [
                    {"extra": {"severity": "ERROR"}},
                    {"extra": {"severity": "WARNING"}},
                ],
                "errors": [],
            }
        )
        self.install_fake_tool(
            "fake-semgrep", version="1.172.0", stdout=payload, run_exit=1
        )
        proc = self.run_cli(
            "run",
            "--config",
            str(self.cfg_path),
            "--level",
            "security_sensitive",
            "--capability",
            "security_scan",
        )
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        data = self.assert_json(proc)
        self.assertEqual(data["counts"], {"findings": 2, "errors": 0})
        self.assertEqual(data["severity_counts"], {"BLOCKER": 1, "MAJOR": 1})
        self.assertEqual(data["status"], "fail")

    def test_custom_json_provider_is_pluggable(self) -> None:
        cfg = base_config()
        cfg["providers"]["acme-sec"] = {
            "capability": "security_scan",
            "detect": "acme-sec --version",
            "run": "acme-sec scan --json",
            "version_regex": r"(\d+\.\d+\.\d+)",
            "output": "json",
            "parse": {
                "findings": "summary.findings",
                "errors": "summary.errors",
            },
        }
        cfg["capabilities"]["security_scan"]["provider"] = "acme-sec"
        self.write_config(cfg)
        payload = json.dumps({"summary": {"findings": 2, "errors": 0}})
        self.install_fake_tool("acme-sec", version="4.2.0", stdout=payload, run_exit=0)
        proc = self.run_cli(
            "run",
            "--config",
            str(self.cfg_path),
            "--level",
            "security_sensitive",
            "--capability",
            "security_scan",
        )
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        data = self.assert_json(proc)
        self.assertEqual(data["provider"], "acme-sec")
        self.assertEqual(data["version"], "4.2.0")
        self.assertEqual(data["counts"], {"findings": 2, "errors": 0})
        self.assertEqual(data["status"], "fail")

    def test_parse_error_returns_3_and_records_error(self) -> None:
        self.write_config()
        self.install_fake_tool("fake-eslint", stdout="not-json-at-all", run_exit=0)
        proc = self.run_cli(
            "run",
            "--config",
            str(self.cfg_path),
            "--level",
            "regular",
            "--capability",
            "lint",
        )
        self.assertEqual(proc.returncode, 3, proc.stdout + proc.stderr)
        data = self.assert_json(proc)
        self.assertEqual(data["status"], "error")
        evidence = json.loads(
            (self.root / data["evidence_file"]).read_text(encoding="utf-8")
        )
        self.assertEqual(evidence["status"], "error")

    def test_cli_argument_parity_rejects_unknown_and_missing_values(self) -> None:
        self.write_config()
        cases = [
            ("validate", "--config", str(self.cfg_path), "--evidenceDir", "x"),
            ("validate", "--config", "--root", str(self.root)),
            (
                "run",
                "--config",
                str(self.cfg_path),
                "--level",
                "regular",
                "--capability",
                "lint",
                "--evidenceDir",
                "x",
            ),
            ("validate", "--config", str(self.cfg_path), "--bogus", "x"),
        ]
        for args in cases:
            proc = self.run_cli(*args)
            self.assertEqual(proc.returncode, 2, f"{args}: {proc.stdout} {proc.stderr}")
        ok = self.run_cli(
            "validate", "--config", str(self.cfg_path), "--root", str(self.root)
        )
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        self.assertTrue(self.assert_json(ok)["ok"])
        negative = self.run_cli(
            "validate", "--config", str(self.cfg_path), "--root", "-1"
        )
        self.assertEqual(negative.returncode, 0, negative.stdout + negative.stderr)

    def test_provider_timeout_kills_process_group(self) -> None:
        config = base_config()
        config["providers"]["slow-tool"] = {
            "capability": "lint",
            "detect": "slow-tool --version",
            "run": "slow-tool run",
            "version_regex": r"(\d+\.\d+\.\d+)",
            "timeout": 1,
            "output": "exit-code",
        }
        config["capabilities"]["lint"]["provider"] = "slow-tool"
        self.write_config(config)
        tool = self.bin / "slow-tool"
        tool.write_text(
            """#!/bin/sh
for a in "$@"; do
  if [ "$a" = "--version" ]; then
    printf '%s\\n' "slow 1.0.0"
    exit 0
  fi
done
sleep 15 &
wait
""",
            encoding="utf-8",
        )
        tool.chmod(0o755)
        started = time.monotonic()
        proc = self.run_cli(
            "run",
            "--config",
            str(self.cfg_path),
            "--level",
            "regular",
            "--capability",
            "lint",
            "--evidence-dir",
            ".workflow/evidence",
        )
        elapsed = time.monotonic() - started
        self.assertEqual(proc.returncode, 3, proc.stdout + proc.stderr)
        data = self.assert_json(proc)
        self.assertEqual(data["exit_code"], 124)
        self.assertEqual(data["status"], "error")
        self.assertIn("超时", data["parse_error"])
        self.assertLess(elapsed, 8, f"timeout left descendants running: {elapsed:.1f}s")

    def test_detect_timeout_kills_process_group(self) -> None:
        config = base_config()
        config["providers"]["slow-detect"] = {
            "capability": "lint",
            "detect": "slow-detect --version",
            "run": "slow-detect run",
            "timeout": 1,
            "output": "exit-code",
        }
        config["capabilities"]["lint"]["provider"] = "slow-detect"
        self.write_config(config)
        tool = self.bin / "slow-detect"
        tool.write_text(
            """#!/bin/sh
if [ "$1" = "--version" ]; then
  sleep 15 &
  wait
fi
exit 0
""",
            encoding="utf-8",
        )
        tool.chmod(0o755)
        started = time.monotonic()
        proc = self.run_cli(
            "preflight", "--config", str(self.cfg_path), "--level", "regular"
        )
        elapsed = time.monotonic() - started
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        data = self.assert_json(proc)
        self.assertEqual(data["blocked"][0]["tried"][0]["exit_code"], 124)
        self.assertLess(
            elapsed, 8, f"detect timeout left descendants running: {elapsed:.1f}s"
        )

    def test_end_to_end_all_four_capabilities(self) -> None:
        self.write_config()
        self.install_fake_tool("fake-eslint", version="9.0.1", stdout="[]", run_exit=0)
        self.install_fake_tool("fake-tsc", version="5.9.3", stdout="", run_exit=0)
        self.install_fake_tool(
            "fake-ocr", version="1.14.9", stdout="review ok", run_exit=0
        )
        self.install_fake_tool(
            "fake-semgrep",
            version="1.172.0",
            stdout=json.dumps({"results": [], "errors": []}),
            run_exit=0,
        )
        pre = self.run_cli(
            "preflight", "--config", str(self.cfg_path), "--level", "security_sensitive"
        )
        self.assertEqual(pre.returncode, 0, pre.stdout + pre.stderr)
        evidence_dir = self.root / ".workflow" / "evidence"
        for cap in ("lint", "typecheck", "code_review", "security_scan"):
            proc = self.run_cli(
                "run",
                "--config",
                str(self.cfg_path),
                "--level",
                "security_sensitive",
                "--capability",
                cap,
                "--evidence-dir",
                ".workflow/evidence",
            )
            self.assertEqual(proc.returncode, 0, f"{cap}: {proc.stdout} {proc.stderr}")
            data = self.assert_json(proc)
            self.assertEqual(data["status"], "pass")
            self.assertTrue((self.root / data["raw_log"]).is_file())
        evidence_files = sorted(p.name for p in evidence_dir.glob("*.json"))
        self.assertEqual(
            evidence_files,
            ["code_review.json", "lint.json", "security_scan.json", "typecheck.json"],
        )


class DocContractTests(unittest.TestCase):
    def test_required_assets_exist(self) -> None:
        paths = [
            "core/templates/tools.json",
            "core/templates/代码质量标准模板.md",
            "core/templates/代码审查清单模板.md",
            "core/skills/phper666-teamflow-implement-discipline/references/tool-capabilities.md",
            "core/skills/phper666-teamflow-implement-discipline/references/tool-providers.md",
            "core/skills/phper666-teamflow-implement-discipline/scripts/toolchain",
            "core/skills/phper666-teamflow-implement-discipline/scripts/toolchain.mjs",
            "core/skills/phper666-teamflow-implement-discipline/scripts/toolchain.py",
            "core/skills/phper666-teamflow-story-to-contract/references/qa-test-cases-template.md",
        ]
        for rel in paths:
            self.assertTrue((REPO_ROOT / rel).is_file(), f"missing {rel}")

    def test_skills_are_wired_to_capability_toolchain(self) -> None:
        impl = (
            REPO_ROOT / "core/skills/phper666-teamflow-implement-discipline" / "SKILL.md"
        ).read_text(encoding="utf-8")
        setup = (REPO_ROOT / "core/skills/phper666-teamflow-workflow-setup" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        tech = (REPO_ROOT / "core/skills/phper666-teamflow-tech-design" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        story = (
            REPO_ROOT / "core/skills/phper666-teamflow-story-to-contract" / "SKILL.md"
        ).read_text(encoding="utf-8")
        lesson = (
            REPO_ROOT / "core/skills/phper666-teamflow-lesson-deposit" / "SKILL.md"
        ).read_text(encoding="utf-8")
        for token in (
            "docs/spec/tools.json",
            "preflight",
            "code_review",
            "security_scan",
            "tool-capabilities.md",
            "scripts/toolchain",
            "docs/quality",
            "docs/lessons",
            "not_configured",
            "不阻断",
        ):
            self.assertIn(token, impl, f"implement-discipline missing {token}")
        for token in (
            "Phase 1.5",
            "docs/spec/tools.json",
            "validate",
            "scripts/toolchain",
            "runtime",
            "可选",
            "补装",
            "不阻断",
        ):
            self.assertIn(token, setup, f"workflow-setup missing {token}")
        self.assertIn("docs/spec/tools.json", tech)
        self.assertIn("可选", tech)
        for token in (
            "docs/qa/<id>-test-cases.md",
            "TC-",
            "qa-test-cases-template.md",
            "QA",
            "security_scan",
            "不阻断",
        ):
            self.assertIn(token, story, f"story-to-contract missing {token}")
        for token in ("promoted_to", "docs/quality", "读取与升级"):
            self.assertIn(token, lesson, f"lesson-deposit missing {token}")

    def test_template_declares_four_capabilities(self) -> None:
        data = json.loads(
            (REPO_ROOT / "core/templates" / "tools.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            set(data["capabilities"]),
            {"lint", "typecheck", "code_review", "security_scan"},
        )


if __name__ == "__main__":
    unittest.main()
