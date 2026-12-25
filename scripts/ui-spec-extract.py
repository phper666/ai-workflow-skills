#!/usr/bin/env python3
"""Phase 2 UI 规范提取辅助：从原型目录的 CSS/HTML/design-tokens 生成建议草稿。

边界：
- 只输出建议 `proposal_markdown`（可在 staging 草稿文件保存），不直接改写 `docs/ui/UI规范.md`
- 必须由产品/设计/技术评审确认后，再由 consensus-doc/tech-design 更新 UI 规范并记录来源版本
- 仅图片/截图时不做伪造提取，明确提示人工核对
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

UI_VISION_SCRIPT = Path(__file__).resolve().with_name("ui-vision-extract.py")
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}

COLOR_TOKEN_RE = re.compile(r"^(#[0-9a-fA-F]{3,8}|rgba?\([^)]+\))$")
COLOR_HEX_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")
COLOR_RGB_RE = re.compile(r"rgba?\([^)]+\)")
FONT_FAMILY_RE = re.compile(r"font-family\s*:\s*([^;}{]+)", re.I)
FONT_SIZE_RE = re.compile(r"font-size\s*:\s*([^;}{]+)", re.I)
FONT_WEIGHT_RE = re.compile(r"font-weight\s*:\s*([^;}{]+)", re.I)
RADIUS_RE = re.compile(
    r"(?:border-radius|border-(?:top|bottom)-(?:left|right)-radius)\s*:\s*([^;}{]+)",
    re.I,
)
SPACING_RE = re.compile(
    r"(?:gap|row-gap|column-gap|padding(?:-[a-z-]+)?|margin(?:-[a-z-]+)?)\s*:\s*([^;}{]+)",
    re.I,
)
COMPONENT_RE = re.compile(
    r"\.([A-Za-z_][\w-]*(?:button|btn|card|input|modal|dialog|table|badge|tag|dropdown|popover)[\w-]*)",
    re.I,
)
TEXT_SUFFIXES = {".css", ".html", ".htm", ".jsx", ".tsx", ".vue", ".svg"}
TOKEN_NAME_HINTS = ("token", "theme", "design")
MAX_TEXT_BYTES = 500_000
MAX_ITEMS = 12


class ExtractError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _clean(value: object) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip())


def _read_text(path: Path) -> str:
    if not path.is_file():
        return ""
    try:
        with path.open("r", encoding="utf-8", errors="ignore") as handle:
            return handle.read(MAX_TEXT_BYTES)
    except OSError:
        return ""


def _flatten_tokens(node: object, prefix: str = ""):
    if isinstance(node, dict):
        for key, value in node.items():
            child = f"{prefix}.{key}" if prefix else str(key)
            yield from _flatten_tokens(value, child)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            if isinstance(value, (str, int, float, bool)):
                yield prefix, str(value)
            else:
                yield from _flatten_tokens(value, f"{prefix}[{index}]")
    elif isinstance(node, (str, int, float, bool)):
        yield prefix, str(node)


def _parse_readme_meta(prototype_dir: Path) -> dict:
    meta: dict = {}
    text = _read_text(prototype_dir / "README.md")
    mapping = {
        "来源工具": "tool",
        "来源链接": "source_url",
        "来源版本": "source_version",
        "采集时间": "fetched_at",
        "关联输入元数据": "input_metadata",
    }
    for line in text.splitlines():
        stripped = line.strip().lstrip("-* ").strip()
        for label, key in mapping.items():
            if stripped.startswith(label):
                rest = stripped[len(label) :].lstrip("：: ").strip()
                if rest:
                    meta[key] = rest.strip("`")
                break
    return meta


def _load_token_files(prototype_dir: Path) -> list[Path]:
    candidates = []
    for path in sorted(prototype_dir.rglob("*.json")):
        if path.name == "manifest.json":
            continue
        lowered = path.name.lower()
        in_tokens_dir = any(
            part.lower() in ("tokens", "design-tokens") for part in path.parts
        )
        if in_tokens_dir or any(hint in lowered for hint in TOKEN_NAME_HINTS):
            candidates.append(path)
    return candidates[:10]


def extract_prototype(prototype_dir: Path) -> dict:
    prototype_dir = prototype_dir.resolve()
    if not prototype_dir.is_dir():
        raise ExtractError("PROTOTYPE_NOT_FOUND", f"原型目录不存在: {prototype_dir}")
    colors: Counter[str] = Counter()
    fonts: Counter[str] = Counter()
    font_sizes: Counter[str] = Counter()
    radii: Counter[str] = Counter()
    spacing: Counter[str] = Counter()
    components: Counter[str] = Counter()
    token_names: Counter[str] = Counter()
    structured_sources: list[str] = []
    scanned_text = 0

    for token_path in _load_token_files(prototype_dir):
        try:
            raw = token_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue
        structured_sources.append(token_path.relative_to(prototype_dir).as_posix())
        for key, value in _flatten_tokens(data):
            key_l = key.lower()
            value_s = _clean(value)
            if not value_s:
                continue
            if COLOR_TOKEN_RE.fullmatch(value_s) or (
                any(
                    k in key_l
                    for k in (
                        "color",
                        "colour",
                        "background",
                        "foreground",
                        "brand",
                        "primary",
                    )
                )
                and (COLOR_TOKEN_RE.fullmatch(value_s) or "color" in key_l)
            ):
                if COLOR_TOKEN_RE.fullmatch(value_s):
                    colors[value_s] += 1
                    token_names[key] += 1
            elif (
                "font" in key_l
                and ("family" in key_l or "font" in key_l)
                and "size" not in key_l
            ):
                fonts[value_s] += 1
                token_names[key] += 1
            elif "font" in key_l and any(
                k in key_l for k in ("size", "line", "weight", "letter")
            ):
                font_sizes[f"{key}: {value_s}"] += 1
                token_names[key] += 1
            elif "radius" in key_l:
                radii[value_s] += 1
                token_names[key] += 1
            elif any(
                k in key_l for k in ("space", "spacing", "gap", "padding", "margin")
            ):
                spacing[value_s] += 1
                token_names[key] += 1
            elif "component" in key_l or "button" in key_l or "card" in key_l:
                components[f"{key}: {value_s}"] += 1
                token_names[key] += 1

    for path in sorted(prototype_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = _read_text(path)
        if not text.strip():
            continue
        scanned_text += 1
        structured_sources.append(path.relative_to(prototype_dir).as_posix())
        for match in COLOR_HEX_RE.findall(text):
            colors[match.lower()] += 1
        for match in COLOR_RGB_RE.findall(text):
            colors[_clean(match).lower()] += 1
        for match in FONT_FAMILY_RE.findall(text):
            value = _clean(match).strip("'\"")
            if value:
                fonts[value] += 1
        for match in FONT_SIZE_RE.findall(text):
            value = _clean(match)
            if value:
                font_sizes[f"font-size: {value}"] += 1
        for match in FONT_WEIGHT_RE.findall(text):
            value = _clean(match)
            if value:
                font_sizes[f"font-weight: {value}"] += 1
        for match in RADIUS_RE.findall(text):
            value = _clean(match)
            if value:
                radii[value] += 1
        for match in SPACING_RE.findall(text):
            value = _clean(match)
            if value:
                spacing[value] += 1
        for match in COMPONENT_RE.findall(text):
            components[match] += 1

    return {
        "colors": colors.most_common(MAX_ITEMS),
        "fonts": fonts.most_common(MAX_ITEMS),
        "font_sizes": font_sizes.most_common(MAX_ITEMS),
        "radii": radii.most_common(MAX_ITEMS),
        "spacing": spacing.most_common(MAX_ITEMS),
        "components": components.most_common(MAX_ITEMS),
        "sources": sorted(set(structured_sources))[:20],
        "scanned_text_files": scanned_text,
        "readme_meta": _parse_readme_meta(prototype_dir),
    }


def _bullets(items: list[tuple[str, int]], empty: str) -> str:
    if not items:
        return f"- {empty}\n"
    return "".join(f"- `{value}`（出现 {count} 次）\n" for value, count in items)


def analyze_screenshots(
    prototype_dir: Path, *, ocr_lang: str = "chi_sim+eng", max_images: int = 12
) -> list[dict]:
    images = sorted(
        path
        for path in prototype_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
    )[:max_images]
    results: list[dict] = []
    for image in images:
        rel = image.relative_to(prototype_dir).as_posix()
        if not UI_VISION_SCRIPT.is_file():
            results.append(
                {"image": rel, "ok": False, "error": "ui-vision-extract.py 不存在"}
            )
            continue
        try:
            proc = subprocess.run(
                [
                    sys.executable,
                    str(UI_VISION_SCRIPT),
                    "analyze",
                    "--image",
                    str(image),
                    "--ocr-lang",
                    ocr_lang,
                ],
                capture_output=True,
                text=True,
                timeout=120,
            )
            payload = json.loads(proc.stdout)
        except Exception as exc:
            results.append({"image": rel, "ok": False, "error": str(exc)})
            continue
        if (
            proc.returncode != 0
            or not isinstance(payload, dict)
            or not payload.get("ok")
        ):
            error = payload.get("error") if isinstance(payload, dict) else None
            msg = (
                error.get("message")
                if isinstance(error, dict)
                else (proc.stderr[:200] or "视觉分析失败")
            )
            results.append({"image": rel, "ok": False, "error": msg})
            continue
        payload["image"] = rel
        results.append(payload)
    return results


def render_vision_sections(vision_results: list[dict]) -> str:
    if not vision_results:
        return ""
    lines = ["## 截图 OCR / 精确取色 / 组件识别（自动分析候选）\n\n"]
    for result in vision_results:
        image = result.get("image", "")
        lines.append(f"### `{image}`\n\n")
        if not result.get("ok"):
            lines.append(f"- 视觉分析失败/降级：{result.get('error', '未知错误')}\n")
            lines.append("- 需人工查看截图核对，不伪造颜色/组件。\n\n")
            continue
        lines.append(
            f"- 尺寸：{result.get('width')}x{result.get('height')}；OCR 引擎：{result.get('ocr_engine') or '不可用'}；语言：{result.get('ocr_lang') or '—'}\n"
        )
        ocr_text = (result.get("ocr_text") or "").strip()
        if ocr_text:
            lines.append("- OCR 文本：\n")
            for item in ocr_text.splitlines():
                lines.append(f"  - {item}\n")
        else:
            lines.append(
                "- OCR 文本：未识别到文本（可能图片模糊/无文字或 OCR 不可用）\n"
            )
        colors = result.get("colors") or {}
        palette = colors.get("palette") or []
        if palette:
            accents = ", ".join(f"`{c}`" for c in colors.get("accents", [])) or "未识别"
            lines.append(
                f"- 背景建议：`{colors.get('background')}`；强调色：{accents}\n"
            )
            lines.append("- 主色板（精确像素统计）：\n")
            for item in palette[:8]:
                lines.append(
                    f"  - `{item.get('hex')}`：{round(float(item.get('share', 0)) * 100, 2)}% 像素，建议角色 {item.get('suggested_role')}\n"
                )
        components = result.get("components") or []
        if components:
            lines.append("- 组件识别候选：\n")
            lines.append("  | 类型 | 文本 | bbox | 填充色 | 方法 | 置信度 |\n")
            lines.append("  |:--|:--|:--|:--|:--|:--|\n")
            for item in components:
                lines.append(
                    "  | {type} | {text} | `{bbox}` | `{fill}` | {method} | {conf} |\n".format(
                        type=item.get("type"),
                        text=_clean(item.get("text")) or "（未识别文字）",
                        bbox=item.get("bbox"),
                        fill=item.get("fill_color") or "—",
                        method=item.get("method"),
                        conf=item.get("confidence"),
                    )
                )
        elif not palette:
            lines.append(
                "- 未提取到截图颜色/组件；需人工核对或安装 Pillow/numpy/opencv-python + tesseract。\n"
            )
        for warning in result.get("warnings") or []:
            lines.append(f"- 注意：{warning}\n")
        lines.append("\n")
    return "".join(lines)


def render_proposal(
    slug: str,
    prototype_dir: Path,
    extracted: dict,
    source: dict,
    vision_results: list[dict] | None = None,
) -> str:
    meta = extracted.get("readme_meta", {})
    tool = source.get("tool") or meta.get("tool") or "unknown"
    version = source.get("source_version") or meta.get("source_version") or "unknown"
    vision_text = render_vision_sections(vision_results or [])
    return (
        "# UI 规范提取建议（草稿，待人工确认）\n\n"
        f"- 需求标识：`{slug or '<slug>'}`\n"
        f"- 原型目录：`{prototype_dir}`\n"
        f"- 来源工具：{tool}\n"
        f"- 来源版本：{version}\n"
        f"- 来源元数据：`docs/spec/inputs/{slug or '<slug>'}.json`\n"
        f"- 已扫描结构化文件：{', '.join(f'`{s}`' for s in extracted['sources']) or '无'}\n\n"
        "> 本文件只是自动提取建议，**不得直接覆盖 `docs/ui/UI规范.md`**。"
        "必须由产品/设计/技术评审确认后，再由 `consensus-doc` / `tech-design` 更新 UI 规范并记录来源与版本。\n\n"
        "## 配色\n\n"
        + _bullets(
            extracted["colors"],
            "未从 CSS/HTML/design tokens 提取到颜色，需人工查看原型截图",
        )
        + "\n## 字体\n\n"
        + _bullets(extracted["fonts"], "未提取到字体族，需人工确认")
        + "\n## 字号 / 字重\n\n"
        + _bullets(extracted["font_sizes"], "未提取到字号/字重")
        + "\n## 圆角\n\n"
        + _bullets(extracted["radii"], "未提取到圆角")
        + "\n## 间距 / 留白\n\n"
        + _bullets(extracted["spacing"], "未提取到间距")
        + "\n## 组件 / 布局线索\n\n"
        + _bullets(extracted["components"], "未提取到组件/布局文本线索，需人工查看原型")
        + "\n"
        + vision_text
        + "## 提取限制与人工确认\n\n"
        "- 自动提取来自原型目录中的 CSS / HTML / JSX / Vue / SVG 与 design-tokens JSON；"
        "截图颜色/OCR/组件为候选建议，纯图片或截图且 OCR/视觉库不可用时明确降级，必须人工核对。\n"
        "- 截图精确取色只做像素统计与角色建议，不等同设计系统语义；OCR 文本可能有误识别。\n"
        "- 需人工确认配色语义（主色/背景/文字/状态）、字体层级、组件状态（hover/disabled/error）与布局规则。\n"
        "- 确认后再写入 `docs/ui/UI规范.md` 版本记录，并绑定当前共识版本；不得用本建议替代评审。\n"
    )


def _resolve_source(args: argparse.Namespace, repo: Path) -> tuple[Path, str, dict]:
    source: dict = {}
    if args.prototype_dir:
        prototype_dir = Path(args.prototype_dir).resolve()
        meta = _parse_readme_meta(prototype_dir)
        source.update(
            {
                "tool": meta.get("tool"),
                "source_version": meta.get("source_version"),
                "source_url": meta.get("source_url"),
            }
        )
        return prototype_dir, args.slug or "", source
    if not args.slug:
        raise ExtractError("ARGS", "需提供 --repo + --slug，或直接提供 --prototype-dir")
    input_path = repo / "docs/spec/inputs" / f"{args.slug}.json"
    if not input_path.is_file():
        raise ExtractError("INPUT_NOT_FOUND", f"输入元数据不存在: {input_path}")
    try:
        data = json.loads(input_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ExtractError("INPUT_JSON", f"输入元数据不是合法 JSON: {exc}") from exc
    baseline = data.get("baseline") if isinstance(data, dict) else None
    prototype = baseline.get("prototype") if isinstance(baseline, dict) else None
    if not isinstance(prototype, dict):
        raise ExtractError("PROTOTYPE_NOT_FOUND", "输入元数据没有 prototype 基线")
    if prototype.get("status") == "not_applicable":
        raise ExtractError(
            "PROTOTYPE_NOT_APPLICABLE", "该需求标记为非 UI（prototype not_applicable）"
        )
    rel = prototype.get("path")
    if not isinstance(rel, str) or not rel:
        raise ExtractError("PROTOTYPE_PATH", "输入元数据缺少 prototype.path")
    prototype_dir = (repo / rel).resolve()
    try:
        prototype_dir.relative_to(repo.resolve())
    except ValueError as exc:
        raise ExtractError("PROTOTYPE_PATH", "原型路径越出仓库") from exc
    if not prototype_dir.is_dir():
        raise ExtractError("PROTOTYPE_NOT_FOUND", f"原型目录不存在: {rel}")
    source.update(
        {
            "tool": prototype.get("tool"),
            "source_version": prototype.get("source_version"),
            "source_url": prototype.get("source_url"),
            "fetched_at": prototype.get("fetched_at"),
        }
    )
    return prototype_dir, args.slug, source


def cmd_propose(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    prototype_dir, slug, source = _resolve_source(args, repo)
    extracted = extract_prototype(prototype_dir)
    vision_results = (
        []
        if args.no_vision
        else analyze_screenshots(
            prototype_dir,
            ocr_lang=args.ocr_lang,
            max_images=args.max_images,
        )
    )
    proposal = render_proposal(slug, prototype_dir, extracted, source, vision_results)
    payload = {
        "ok": True,
        "slug": slug or None,
        "prototype_dir": str(prototype_dir),
        "source": source,
        "counts": {
            "colors": len(extracted["colors"]),
            "fonts": len(extracted["fonts"]),
            "font_sizes": len(extracted["font_sizes"]),
            "radii": len(extracted["radii"]),
            "spacing": len(extracted["spacing"]),
            "components": len(extracted["components"]),
            "scanned_text_files": extracted["scanned_text_files"],
            "structured_sources": extracted["sources"],
            "screenshots": len(vision_results),
        },
        "vision_results": vision_results,
        "proposal_markdown": proposal,
        "requires_human_confirmation": True,
        "written_to_ui_spec": False,
    }
    if args.out:
        out_path = Path(args.out).resolve()
        if out_path.name.lower() == "ui规范.md":
            raise ExtractError(
                "UI_SPEC_WRITE_FORBIDDEN",
                "禁止自动覆盖 docs/ui/UI规范.md；请输出草稿/建议文件，人工评审确认后再更新 UI 规范",
            )
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(proposal, encoding="utf-8")
        payload["out"] = str(out_path)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    propose = sub.add_parser("propose", help="生成 UI 规范提取建议（不直接写 UI 规范）")
    propose.add_argument("--repo", default=".")
    propose.add_argument("--slug", default=None)
    propose.add_argument("--prototype-dir", default=None)
    propose.add_argument(
        "--out", default=None, help="可选：保存建议草稿文件（不得为 UI规范.md）"
    )
    propose.add_argument(
        "--ocr-lang", default="chi_sim+eng", help="OCR 语言（默认 chi_sim+eng）"
    )
    propose.add_argument(
        "--max-images", type=int, default=12, help="最多分析的截图数量"
    )
    propose.add_argument(
        "--no-vision", action="store_true", help="跳过截图 OCR/取色/组件分析"
    )
    propose.set_defaults(func=cmd_propose)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except ExtractError as exc:
        print(
            json.dumps(
                {"ok": False, "error": {"code": exc.code, "message": exc.message}},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
