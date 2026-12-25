#!/usr/bin/env python3
"""Phase 3：真实样例文档转换与 UI 截图 OCR/取色/组件识别测试。"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CONVERT = REPO_ROOT / "scripts/intake-convert.py"
VISION = REPO_ROOT / "scripts/ui-vision-extract.py"
UI_EXTRACT = REPO_ROOT / "scripts/ui-spec-extract.py"
HTML_DRAFT = REPO_ROOT / "scripts/ui-html-draft.py"
SOURCES = REPO_ROOT / "evals/workflow-behavior/fixtures/real-intake-suite/sources"


def run_json(script: Path, *args: str, env: dict | None = None) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        text=True,
        timeout=180,
        env=env,
    )
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise AssertionError(
            f"non-json output rc={proc.returncode}: {proc.stdout!r} {proc.stderr!r}"
        )
    return proc.returncode, data


class DocsConverterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="phase3-convert-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))

    def test_docx_to_markdown_with_table_and_image(self) -> None:
        out = self.tmp / "docx"
        rc, payload = run_json(
            CONVERT,
            "convert",
            "--input",
            str(SOURCES / "order-cancel.docx"),
            "--kind",
            "prd",
            "--slug",
            "order-m1",
            "--out",
            str(out),
        )
        self.assertEqual(rc, 0, payload)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["converter"], "docx_stdlib_zip_xml")
        self.assertEqual(payload["prd_file"], "prd.md")
        self.assertTrue(payload["assets"])
        text = (out / "prd.md").read_text(encoding="utf-8")
        for token in (
            "订单取消需求 PRD",
            "R1",
            "取消成功后订单状态变为 CANCELLED",
            "ACC-1",
            "已发货订单取消进入人工审核队列",
            "assets/",
        ):
            self.assertIn(token, text)
        self.assertTrue((out / payload["assets"][0]).is_file())

    def test_pptx_to_markdown_with_slides_and_image(self) -> None:
        out = self.tmp / "pptx"
        rc, payload = run_json(
            CONVERT,
            "convert",
            "--input",
            str(SOURCES / "coupon-stack.pptx"),
            "--kind",
            "prd",
            "--slug",
            "coupon-m1",
            "--out",
            str(out),
        )
        self.assertEqual(rc, 0, payload)
        self.assertEqual(payload["converter"], "pptx_stdlib_zip_xml")
        text = (out / "prd.md").read_text(encoding="utf-8")
        for token in (
            "优惠券叠加规则",
            "业务规则与验收",
            "同一订单最多叠加 2 张优惠券",
            "COUPON_LIMIT",
            "第 3 页",
        ):
            self.assertIn(token, text)
        self.assertTrue(payload["assets"])

    def test_pdf_to_markdown(self) -> None:
        rc, providers = run_json(CONVERT, "providers")
        self.assertEqual(rc, 0, providers)
        pdf_providers = providers["providers"]["pdf_text"]
        if not any(bool(v) for v in pdf_providers.values()):
            self.skipTest("no PDF text provider")
        out = self.tmp / "pdf"
        rc, payload = run_json(
            CONVERT,
            "convert",
            "--input",
            str(SOURCES / "coupon-redeem.pdf"),
            "--kind",
            "prd",
            "--slug",
            "coupon-m1",
            "--out",
            str(out),
        )
        self.assertEqual(rc, 0, payload)
        text = (out / "prd.md").read_text(encoding="utf-8")
        for token in (
            "优惠券核销需求 PRD",
            "R1",
            "重复核销必须幂等拒绝",
            "ACC-1",
            "过期券拒绝",
        ):
            self.assertIn(token, text)
        self.assertEqual(text.count("R1 优惠券状态"), 1)

    def test_scanned_pdf_ocr_fallback(self) -> None:
        rc, providers = run_json(CONVERT, "providers")
        self.assertEqual(rc, 0, providers)
        if not providers["providers"]["pdf_render"].get(
            "pypdfium2"
        ) or not shutil.which("tesseract"):
            self.skipTest("pypdfium2/tesseract unavailable")
        out = self.tmp / "scanned-pdf-out"
        rc, payload = run_json(
            CONVERT,
            "convert",
            "--input",
            str(SOURCES / "order-scan.pdf"),
            "--kind",
            "prd",
            "--slug",
            "order-scan",
            "--out",
            str(out),
        )
        self.assertEqual(rc, 0, payload)
        self.assertEqual(payload["converter"], "pdf_render_ocr")
        text = (out / "prd.md").read_text(encoding="utf-8")
        for token in ("订单管理", "搜索订单号", "订单号", "状态"):
            self.assertIn(token, text)

    def test_real_legacy_doc_fixture_with_available_provider(self) -> None:
        rc, providers = run_json(CONVERT, "providers")
        self.assertEqual(rc, 0, providers)
        if not any(bool(v) for v in providers["providers"]["legacy_doc"].values()):
            self.skipTest("no legacy .doc provider")
        out = self.tmp / "legacy-real-out"
        rc, payload = run_json(
            CONVERT,
            "convert",
            "--input",
            str(SOURCES / "legacy-order.doc"),
            "--kind",
            "prd",
            "--slug",
            "legacy-order",
            "--out",
            str(out),
        )
        self.assertEqual(rc, 0, payload)
        self.assertIn(
            payload["converter"],
            {
                "libreoffice_docx_stdlib",
                "antiword",
                "catdoc",
                "textutil",
            },
        )
        text = (out / "prd.md").read_text(encoding="utf-8")
        for token in ("订单取消需求 PRD", "CANCELLED", "R1", "ACC-1"):
            self.assertIn(token, text)

    def test_legacy_doc_libreoffice_provider(self) -> None:
        bin_dir = self.tmp / "bin-libreoffice"
        bin_dir.mkdir()
        fake = bin_dir / "soffice"
        fake.write_text(
            "#!/usr/bin/env python3\n"
            "import pathlib, shutil, sys\n"
            "args=sys.argv[1:]\n"
            "outdir=pathlib.Path(args[args.index('--outdir')+1])\n"
            "src=pathlib.Path(args[-1])\n"
            f"shutil.copyfile({str(SOURCES / 'order-cancel.docx')!r}, outdir / (src.stem + '.docx'))\n",
            encoding="utf-8",
        )
        fake.chmod(0o755)
        dummy = self.tmp / "legacy.doc"
        dummy.write_bytes(b"fake legacy doc")
        env = dict(os.environ)
        env["SOFFICE_BIN"] = str(fake)
        out = self.tmp / "legacy-docx-out"
        rc, payload = run_json(
            CONVERT,
            "convert",
            "--input",
            str(dummy),
            "--kind",
            "prd",
            "--slug",
            "legacy",
            "--out",
            str(out),
            env=env,
        )
        self.assertEqual(rc, 0, payload)
        self.assertEqual(payload["converter"], "libreoffice_docx_stdlib")
        text = (out / "prd.md").read_text(encoding="utf-8")
        self.assertIn("订单取消需求 PRD", text)
        self.assertIn("ACC-1", text)

    def test_legacy_doc_antiword_fallback(self) -> None:
        bin_dir = self.tmp / "bin-antiword"
        bin_dir.mkdir()
        fake = bin_dir / "antiword"
        fake.write_text(
            "#!/usr/bin/env python3\nprint('旧版 DOC 需求\\n\\nR1 跨平台 antiword 转换成功')\n",
            encoding="utf-8",
        )
        fake.chmod(0o755)
        dummy = self.tmp / "legacy2.doc"
        dummy.write_bytes(b"fake legacy doc")
        env = dict(os.environ)
        env["SOFFICE_BIN"] = ""
        env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}"
        out = self.tmp / "legacy-antiword-out"
        rc, payload = run_json(
            CONVERT,
            "convert",
            "--input",
            str(dummy),
            "--kind",
            "prd",
            "--slug",
            "legacy2",
            "--out",
            str(out),
            env=env,
        )
        self.assertEqual(rc, 0, payload)
        self.assertEqual(payload["converter"], "antiword")
        text = (out / "prd.md").read_text(encoding="utf-8")
        self.assertIn("旧版 DOC 需求", text)
        self.assertIn("antiword 转换成功", text)

    def test_prototype_conversions(self) -> None:
        cases = [
            ("order-prototype.png", "image_copy"),
            ("order-cancel.docx", "docx_stdlib_zip_xml_media"),
            ("coupon-stack.pptx", "pptx_stdlib_zip_xml_media"),
        ]
        for filename, converter in cases:
            with self.subTest(filename=filename):
                out = self.tmp / f"proto-{filename}"
                rc, payload = run_json(
                    CONVERT,
                    "convert",
                    "--input",
                    str(SOURCES / filename),
                    "--kind",
                    "prototype",
                    "--slug",
                    "m1",
                    "--out",
                    str(out),
                )
                self.assertEqual(rc, 0, payload)
                self.assertEqual(payload["converter"], converter)
                self.assertEqual(payload["prototype_dir"], "prototype")
                self.assertTrue(payload["screens"])
                self.assertTrue((out / "prototype/README.md").is_file())
                for screen in payload["screens"]:
                    self.assertTrue((out / "prototype" / screen["file"]).is_file())


class UiVisionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="phase3-vision-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))

    def _require_vision(self) -> None:
        rc, data = run_json(
            VISION, "analyze", "--image", str(SOURCES / "order-prototype.png")
        )
        if rc != 0 and data.get("error", {}).get("code") == "VISION_DEPS_MISSING":
            self.skipTest("Pillow/numpy/opencv missing")
        if rc == 0 and not data.get("ocr_available"):
            self.skipTest("tesseract OCR unavailable")

    def test_order_screenshot_ocr_colors_components(self) -> None:
        self._require_vision()
        rc, data = run_json(
            VISION, "analyze", "--image", str(SOURCES / "order-prototype.png")
        )
        self.assertEqual(rc, 0, data)
        self.assertTrue(data["ocr_available"])
        colors = data["colors"]
        self.assertEqual(colors["background"], "#f5f7fa")
        for hex_value in ("#1e3a8a", "#2563eb", "#ef4444"):
            self.assertIn(hex_value, colors["accents"])
        types = {c["type"]: c for c in data["components"]}
        self.assertIn("header", types)
        self.assertIn("input", types)
        self.assertIn("button", types)
        self.assertIn("card", types)
        button_texts = [c["text"] for c in data["components"] if c["type"] == "button"]
        self.assertIn("提交查询", button_texts)
        self.assertIn("取消订单", button_texts)
        button_fills = {
            c["fill_color"] for c in data["components"] if c["type"] == "button"
        }
        self.assertIn("#2563eb", button_fills)
        self.assertIn("#ef4444", button_fills)
        self.assertIn("订单管理", data["ocr_text"])
        self.assertIn("搜索订单号", data["ocr_text"])

    def test_coupon_screenshot_extracts_conflict_text(self) -> None:
        self._require_vision()
        rc, data = run_json(
            VISION, "analyze", "--image", str(SOURCES / "coupon-prototype.png")
        )
        self.assertEqual(rc, 0, data)
        self.assertIn("已选优惠券", data["ocr_text"])
        self.assertIn("3 张", data["ocr_text"])
        for hex_value in ("#9a3412", "#16a34a"):
            self.assertIn(hex_value, data["colors"]["accents"])

    def test_ui_spec_proposal_includes_vision_analysis(self) -> None:
        self._require_vision()
        proto = self.tmp / "prototype"
        (proto / "screens").mkdir(parents=True)
        shutil.copy2(SOURCES / "order-prototype.png", proto / "screens/S-01-order.png")
        (proto / "README.md").write_text(
            "# 原型基线（order-m1）\n\n- 来源工具：Figma\n- 来源版本：v1.0\n",
            encoding="utf-8",
        )
        rc, payload = run_json(
            UI_EXTRACT,
            "propose",
            "--prototype-dir",
            str(proto),
            "--slug",
            "order-m1",
        )
        self.assertEqual(rc, 0, payload)
        proposal = payload["proposal_markdown"]
        self.assertIn("截图 OCR / 精确取色 / 组件识别", proposal)
        self.assertIn("订单管理", proposal)
        self.assertIn("#2563eb", proposal)
        self.assertIn("#ef4444", proposal)
        self.assertIn("提交查询", proposal)
        self.assertIn("取消订单", proposal)
        self.assertFalse(payload["written_to_ui_spec"])
        # invalid/fake image still degrades without crashing
        proto2 = self.tmp / "prototype-invalid"
        (proto2 / "screens").mkdir(parents=True)
        (proto2 / "screens/S-01.png").write_bytes(b"not-an-image")
        rc, payload2 = run_json(
            UI_EXTRACT,
            "propose",
            "--prototype-dir",
            str(proto2),
            "--slug",
            "x",
        )
        self.assertEqual(rc, 0, payload2)
        self.assertTrue(
            any(item.get("ok") is False for item in payload2.get("vision_results", []))
        )

    def test_ui_html_draft_is_labeled_low_fidelity(self) -> None:
        self._require_vision()
        proto = self.tmp / "prototype-html"
        (proto / "screens").mkdir(parents=True)
        shutil.copy2(SOURCES / "order-prototype.png", proto / "screens/S-01-order.png")
        (proto / "README.md").write_text("# 原型基线\n", encoding="utf-8")
        out = self.tmp / "draft.html"
        rc, payload = run_json(
            HTML_DRAFT,
            "generate",
            "--prototype-dir",
            str(proto),
            "--slug",
            "order-cancel",
            "--out",
            str(out),
        )
        self.assertEqual(rc, 0, payload)
        self.assertTrue(payload["draft"])
        self.assertTrue(payload["low_fidelity"])
        html = out.read_text(encoding="utf-8")
        self.assertIn("<!doctype html>", html)
        self.assertIn("LOW-FIDELITY DRAFT", html)
        self.assertIn("#2563eb", html.lower())
        self.assertIn("提交查询", html)
        self.assertIn("取消订单", html)
        self.assertIn("不得作为像素级验收依据", html)


if __name__ == "__main__":
    unittest.main()
