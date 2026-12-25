#!/usr/bin/env python3
"""从 UI 截图视觉分析结果生成低保真 HTML 线框草稿（非像素级还原）。

边界：
- 明确标注 LOW-FIDELITY DRAFT；只消费 `ui-spec-extract.py`/`ui-vision-extract.py` 的
  OCR 文本、颜色候选、组件候选，生成可打开的 HTML 线框草稿；
- 不还原真实 DOM/间距/字体/图标/交互逻辑/响应式，不替代设计稿或生产实现；
- 不修改 docs/prototype 或 docs/ui 基线；只写指定 --out 文件或输出 JSON。
"""

from __future__ import annotations

import argparse
import html
import json
import subprocess
import sys
from pathlib import Path

UI_SPEC = Path(__file__).resolve().with_name("ui-spec-extract.py")


def _normalize_result(payload: dict, prototype_dir: Path | None) -> list[dict]:
    vision = payload.get("vision_results")
    if isinstance(vision, list):
        return vision
    # Allow passing output of ui-vision-extract.py directly via --vision-json
    if payload.get("ok") and isinstance(payload.get("components"), list):
        return [payload]
    return []


def build_html(slug: str, results: list[dict]) -> str:
    bg = "#f5f7fa"
    accents: list[str] = []
    for result in results:
        colors = result.get("colors") if isinstance(result.get("colors"), dict) else {}
        if colors.get("background"):
            bg = colors["background"]
        for item in colors.get("accents") or []:
            if item not in accents:
                accents.append(item)
    accent_css = accents[0] if accents else "#2563eb"
    lines = [
        "<!doctype html>",
        '<html lang="zh-CN">',
        "<head>",
        '  <meta charset="utf-8">',
        f"  <title>低保真 HTML 草稿 - {html.escape(slug or 'prototype')}</title>",
        "  <style>",
        f"    :root {{ --bg: {bg}; --accent: {accent_css}; --ink: #111827; --muted: #64748b; }}",
        "    body { margin: 0; font-family: system-ui, -apple-system, 'PingFang SC', sans-serif; background: var(--bg); color: var(--ink); }",
        "    .draft-banner { background: #fff7ed; color: #9a3412; border-bottom: 2px solid #fdba74; padding: 10px 16px; font-weight: 600; }",
        "    main { max-width: 960px; margin: 24px auto; padding: 0 16px; }",
        "    section { background: #fff; border: 1px dashed #94a3b8; border-radius: 10px; padding: 16px; margin-bottom: 20px; }",
        "    .header { background: var(--accent); color: #fff; padding: 14px 18px; border-radius: 8px; font-size: 1.4rem; font-weight: 700; }",
        "    .card { border: 1px solid #e2e8f0; border-radius: 8px; padding: 14px; margin: 12px 0; }",
        "    .row { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; margin: 10px 0; }",
        "    button { background: var(--accent); color: #fff; border: 0; border-radius: 6px; padding: 10px 18px; }",
        "    input { padding: 10px 12px; border: 1px solid #cbd5e1; border-radius: 6px; min-width: 220px; }",
        "    pre { white-space: pre-wrap; color: var(--muted); }",
        "  </style>",
        "</head>",
        "<body>",
        '  <div class="draft-banner">LOW-FIDELITY DRAFT — 自动生成线框草稿，不是像素级还原；需设计/前端人工实现与视觉评审</div>',
        "  <main>",
        f"    <h1>UI 低保真草稿：{html.escape(slug or 'prototype')}</h1>",
    ]
    if not results:
        lines.append(
            "    <section><p>未获取到截图视觉分析结果，无法生成线框草稿；需人工查看原型。</p></section>"
        )
    for index, result in enumerate(results, 1):
        image = result.get("image") or f"screen-{index}"
        lines.append(f'    <section data-screen="{html.escape(str(image))}">')
        lines.append(f"      <h2>屏幕 {index}: {html.escape(str(image))}</h2>")
        if not result.get("ok"):
            lines.append(
                f"      <p>视觉分析不可用：{html.escape(str(result.get('error', '未知错误')))}</p>"
            )
            lines.append("    </section>")
            continue
        colors = result.get("colors") if isinstance(result.get("colors"), dict) else {}
        palette = colors.get("palette") or []
        if palette:
            lines.append("      <p>候选色板：")
            for item in palette[:6]:
                hx = html.escape(str(item.get("hex", "")))
                lines.append(
                    f'        <span style="display:inline-block;padding:2px 6px;margin:2px;background:{hx};color:#111;border:1px solid #ccc;border-radius:4px">{hx}</span>'
                )
            lines.append("      </p>")
        components = result.get("components") or []
        if components:
            lines.append('      <div class="wireframe">')
            for item in components:
                ctype = str(item.get("type") or "text")
                text = html.escape(str(item.get("text") or ""))
                fill = str(item.get("fill_color") or "")
                if ctype == "header":
                    lines.append(
                        f'        <div class="header" style="background:{html.escape(fill or accent_css)}">{text or "Header"}</div>'
                    )
                elif ctype == "button":
                    lines.append(
                        f'        <button style="background:{html.escape(fill or accent_css)}">{text or "Button"}</button>'
                    )
                elif ctype == "input":
                    lines.append(
                        f'        <input aria-label="{text}" placeholder="{text or "Input"}">'
                    )
                elif ctype == "card":
                    lines.append(
                        f'        <div class="card" style="background:{html.escape(fill or "#ffffff")}">{text}</div>'
                    )
                elif ctype in {"banner", "panel"}:
                    lines.append(
                        f'        <div class="card" style="background:{html.escape(fill or "#ffffff")}">{text}</div>'
                    )
                else:
                    lines.append(f"        <p>{text}</p>")
            lines.append("      </div>")
        elif result.get("ocr_text"):
            lines.append(f"      <pre>{html.escape(str(result.get('ocr_text')))}</pre>")
        else:
            lines.append("      <p>无 OCR/组件结果，需人工查看截图。</p>")
        lines.append("    </section>")
    lines.extend(
        [
            "    <section>",
            "      <h2>提取限制</h2>",
            "      <p>本 HTML 仅为低保真线框草稿，不还原 DOM 嵌套、间距、字体、图标、交互状态或响应式；不得作为像素级验收依据。</p>",
            "    </section>",
            "  </main>",
            "</body>",
            "</html>",
        ]
    )
    return "\n".join(lines) + "\n"


def cmd_generate(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    slug = args.slug or ""
    if args.vision_json:
        payload = json.loads(Path(args.vision_json).read_text(encoding="utf-8"))
        results = _normalize_result(payload, None)
    else:
        cmd = [sys.executable, str(UI_SPEC), "propose"]
        if args.prototype_dir:
            cmd += ["--prototype-dir", str(Path(args.prototype_dir).resolve())]
        else:
            if not args.slug:
                print(
                    json.dumps(
                        {
                            "ok": False,
                            "error": {
                                "code": "ARGS",
                                "message": "需 --repo/--slug 或 --prototype-dir",
                            },
                        },
                        ensure_ascii=False,
                        indent=2,
                    )
                )
                return 1
            cmd += ["--repo", str(repo), "--slug", args.slug]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        try:
            payload = json.loads(proc.stdout)
        except json.JSONDecodeError:
            print(
                json.dumps(
                    {
                        "ok": False,
                        "error": {
                            "code": "UI_SPEC_FAILED",
                            "message": proc.stderr[:300] or proc.stdout[:300],
                        },
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 1
        if proc.returncode != 0 or not payload.get("ok"):
            print(
                json.dumps(
                    {
                        "ok": False,
                        "error": payload.get("error") or "ui-spec-extract failed",
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 1
        results = _normalize_result(payload, None)
    html_text = build_html(slug, results)
    output = {
        "ok": True,
        "slug": slug or None,
        "draft": True,
        "low_fidelity": True,
        "warnings": [
            "低保真 HTML 线框草稿，不还原 DOM/间距/字体/交互状态/响应式；不得作为像素级验收依据"
        ],
        "html": html_text,
        "written": None,
    }
    if args.out:
        out_path = Path(args.out).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html_text, encoding="utf-8")
        output["written"] = str(out_path)
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    generate = sub.add_parser(
        "generate", help="从 UI 截图视觉分析生成低保真 HTML 线框草稿"
    )
    generate.add_argument("--repo", default=".")
    generate.add_argument("--slug", default=None)
    generate.add_argument("--prototype-dir", default=None)
    generate.add_argument(
        "--vision-json",
        default=None,
        help="可选：直接传入 ui-vision-extract.py 输出 JSON",
    )
    generate.add_argument("--out", default=None, help="输出 HTML 草稿路径")
    generate.set_defaults(func=cmd_generate)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
