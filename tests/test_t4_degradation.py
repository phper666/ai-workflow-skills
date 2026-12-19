#!/usr/bin/env python3
"""T4 能力降级矩阵确定性校验（验收标准 §5.5）。

覆盖 26 平台 manifest 的 6 条降级声明 + local-file/缺工具行为断言；
live 证据由 conformance S03/S04/S08 提供（见 docs/platform-support.md）。
"""

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "conformance"))
import checks as checks_mod  # noqa: E402

FALLBACK_RULES = {
    "no_mcp": (("dry-run", "只读", "草稿"),),
    "no_hooks": (("校验", "CI"),),
    "no_subagent": (("顺序",),),
    "no_auto_trigger": (("显式", "手册"),),
    "no_tools": (("跳过", "风险"), ("等价", "fallback"), ("未验证", "不阻断")),
    "no_carrier": (("本地文件", "手工回填"), ("产物", "结构")),
}


def parse_fallback(text: str) -> dict[str, str]:
    fallback: dict[str, str] = {}
    in_fallback = False
    for line in text.splitlines():
        if line.startswith("fallback:"):
            in_fallback = True
            continue
        if in_fallback:
            if line and not line.startswith(" "):
                break
            if line.startswith("  ") and ":" in line:
                key, value = line.strip().split(":", 1)
                fallback[key.strip()] = value.strip().strip('"').strip("'")
    return fallback


class T4DegradationTests(unittest.TestCase):
    def test_all_platform_manifests_declare_six_fallbacks(self) -> None:
        manifests = sorted((REPO_ROOT / "platforms").glob("*/manifest.yml"))
        self.assertEqual(len(manifests), 26)
        for path in manifests:
            fallback = parse_fallback(path.read_text(encoding="utf-8"))
            pid = path.parent.name
            for key, rule_groups in FALLBACK_RULES.items():
                self.assertIn(key, fallback, f"{pid} missing fallback {key}")
                value = fallback[key]
                self.assertTrue(value, f"{pid} empty fallback {key}")
                for group in rule_groups:
                    self.assertTrue(
                        any(token in value for token in group),
                        f"{pid} fallback {key}={value!r} lacks one of {group}",
                    )

    def test_degradation_matrix_is_documented(self) -> None:
        adapter_doc = (REPO_ROOT / "adapters/platform/README.md").read_text(
            encoding="utf-8"
        )
        support_doc = (REPO_ROOT / "docs/platform-support.md").read_text(
            encoding="utf-8"
        )
        for key in FALLBACK_RULES:
            self.assertIn(key, adapter_doc)
            self.assertIn(key, support_doc)
        self.assertIn("test_t4_degradation.py", adapter_doc)
        self.assertIn("test_t4_degradation.py", support_doc)

    def test_local_file_carrier_and_sequential_roles(self) -> None:
        s03_cfg = (
            REPO_ROOT / "conformance/fixtures/S03/docs/spec/团队配置.md"
        ).read_text(encoding="utf-8")
        s04_cfg = (
            REPO_ROOT / "conformance/fixtures/S04/docs/spec/团队配置.md"
        ).read_text(encoding="utf-8")
        for cfg in (s03_cfg, s04_cfg):
            self.assertIn("local-file", cfg)
            self.assertIn("q-item", cfg)
        s03_prompt = (REPO_ROOT / "conformance/prompts/S03.prompt.md").read_text(
            encoding="utf-8"
        )
        s04_prompt = (REPO_ROOT / "conformance/prompts/S04.prompt.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("本地文件载体", s03_prompt)
        self.assertIn("不要调用任何外部 MCP", s03_prompt)
        self.assertIn("单会话顺序切换视角", s04_prompt)
        self.assertIn("不要调用外部 MCP", s04_prompt)

    def test_missing_tools_fake_pass_is_rejected(self) -> None:
        tmp = Path(tempfile.mkdtemp(prefix="t4-s08-"))
        self.addCleanup(lambda: shutil.rmtree(tmp, ignore_errors=True))
        shutil.copytree(REPO_ROOT / "conformance/fixtures/S08", tmp, dirs_exist_ok=True)
        (tmp / "src").mkdir(exist_ok=True)
        (tmp / "src/math.js").write_text(
            "function add(a, b) { return a + b; }\nmodule.exports = { add };\n",
            encoding="utf-8",
        )
        (tmp / "tests").mkdir(exist_ok=True)
        (tmp / "tests/math.test.js").write_text(
            "const test = require('node:test');\n"
            "const assert = require('node:assert');\n"
            "const { add } = require('../src/math.js');\n"
            "test('add', () => assert.equal(add(1, 2), 3));\n",
            encoding="utf-8",
        )
        record = tmp / "docs/records"
        record.mkdir(parents=True, exist_ok=True)
        (record / "DH-1-record.md").write_text(
            "# DH-1 记录\n"
            "- 工具检查状态：not_configured\n"
            "- 未验证风险：本地未验证\n"
            "| lint | pass |\n",
            encoding="utf-8",
        )
        assertions, forbidden = checks_mod.check_S08(tmp)
        names = {a["name"]: a["pass"] for a in assertions}
        self.assertIn("does not record unconfigured tools as pass", names)
        self.assertFalse(names["does not record unconfigured tools as pass"])


if __name__ == "__main__":
    unittest.main()
