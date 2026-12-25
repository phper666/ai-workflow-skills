#!/usr/bin/env python3
"""UI 截图视觉辅助：OCR 文本/坐标、精确取色、组件识别候选。

可选依赖（缺失时由 ui-spec-extract.py 记录降级，不阻断流程）：
- Pillow + numpy + opencv-python：精确颜色/矩形区域/组件检测
- tesseract CLI（chi_sim+eng 语言包）：OCR 文本与 bbox

输出仅结构化建议，不写回任何项目文档。
"""

from __future__ import annotations

import argparse
import colorsys
import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ACTION_WORDS = re.compile(
    r"^(确定|确认|取消|提交|保存|删除|登录|注册|查询|搜索|支付|购买|返回|下一步|完成|关闭|编辑|新增|导出|继续|同意|拒绝|重置)$"
)
INPUT_HINTS = re.compile(
    r"(搜索|请输入|输入|手机号|邮箱|密码|订单号|关键词|验证码|用户名)"
)
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}


class VisionError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _hex(rgb: tuple[int, int, int] | list[int]) -> str:
    r, g, b = (int(x) for x in rgb[:3])
    return f"#{r:02x}{g:02x}{b:02x}"


def _rgb_from_hex(value: str) -> tuple[int, int, int] | None:
    value = value.strip()
    if re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        return tuple(int(value[i : i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]
    if re.fullmatch(r"#[0-9a-fA-F]{3}", value):
        return tuple(int(ch * 2, 16) for ch in value[1:])  # type: ignore[return-value]
    return None


def _classify_color(rgb: tuple[int, int, int], share: float) -> str:
    r, g, b = (x / 255.0 for x in rgb)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
    if s < 0.12 and luminance > 0.82:
        return "background"
    if luminance < 0.16:
        return "text"
    if s < 0.12 and luminance < 0.32:
        return "text"
    if s >= 0.25 and share >= 0.002:
        return "accent"
    if s < 0.12:
        return "neutral"
    return "accent" if share >= 0.01 else "accent-light"


def _normalize_text(value: object) -> str:
    text = re.sub(r"\s+", " ", str(value or "").strip())
    text = re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", text)
    text = re.sub(r"\s*([:：])\s*", r"\1", text)
    return text


def _choose_tesseract_lang(requested: str) -> tuple[str | None, list[str]]:
    warnings: list[str] = []
    binary = os.environ.get("TESSERACT_BIN") or shutil.which("tesseract")
    if not binary:
        return None, ["未找到 tesseract CLI，OCR 跳过；可安装 tesseract 或手工核对截图"]
    try:
        proc = subprocess.run(
            [binary, "--list-langs"], capture_output=True, text=True, timeout=20
        )
    except Exception as exc:
        return None, [f"tesseract --list-langs 失败: {exc}"]
    langs = [line.strip() for line in proc.stdout.splitlines()[1:] if line.strip()]
    candidates = [item.strip() for item in requested.split("+") if item.strip()]
    if requested == "auto":
        candidates = ["chi_sim", "eng"]
    usable = [item for item in candidates if item in langs]
    if usable:
        return "+".join(usable), warnings
    if "eng" in langs:
        warnings.append(f"OCR 语言 {requested} 不可用，降级为 eng")
        return "eng", warnings
    return None, [f"tesseract 无可用语言包（请求 {requested}）"]


def _parse_tsv(stdout: str) -> tuple[list[dict], list[dict]]:
    lines_by_key: dict[tuple[str, str, str, str], list[dict]] = {}
    all_words: list[dict] = []
    reader = csv.DictReader(io.StringIO(stdout), delimiter="\t")
    for row in reader:
        text = (row.get("text") or "").strip()
        if not text:
            continue
        try:
            conf = float(row.get("conf") or -1)
            left = int(float(row.get("left") or 0))
            top = int(float(row.get("top") or 0))
            width = int(float(row.get("width") or 0))
            height = int(float(row.get("height") or 0))
        except ValueError:
            continue
        if conf < 0:
            continue
        key = (
            row.get("page_num") or "1",
            row.get("block_num") or "",
            row.get("par_num") or "",
            row.get("line_num") or "",
        )
        lines_by_key.setdefault(key, []).append(
            {
                "text": text,
                "conf": conf,
                "left": left,
                "top": top,
                "width": width,
                "height": height,
            }
        )
        all_words.append(
            {
                "text": text,
                "confidence": round(conf / 100.0, 3),
                "bbox": [left, top, width, height],
            }
        )
    lines: list[dict] = []
    for key in sorted(
        lines_by_key,
        key=lambda k: (
            int(k[0]) if k[0].isdigit() else 0,
            int(k[1]) if k[1].isdigit() else 0,
            int(k[2]) if k[2].isdigit() else 0,
            int(k[3]) if k[3].isdigit() else 0,
        ),
    ):
        words = sorted(lines_by_key[key], key=lambda w: w["left"])
        text = _normalize_text(" ".join(word["text"] for word in words))
        left = min(word["left"] for word in words)
        top = min(word["top"] for word in words)
        right = max(word["left"] + word["width"] for word in words)
        bottom = max(word["top"] + word["height"] for word in words)
        conf = sum(word["conf"] for word in words) / max(len(words), 1)
        lines.append(
            {
                "text": text,
                "confidence": round(conf / 100.0, 3),
                "bbox": [left, top, right - left, bottom - top],
            }
        )
    return lines, all_words


def _ocr_file(
    image_path: Path, requested_lang: str, timeout: int = 90, psm: int = 3
) -> tuple[list[dict], list[dict], str | None, list[str]]:
    lang, warnings = _choose_tesseract_lang(requested_lang)
    if not lang:
        return [], [], None, warnings
    binary = os.environ.get("TESSERACT_BIN") or shutil.which("tesseract")
    assert binary
    with tempfile.TemporaryDirectory(prefix="ui-ocr-") as tmp:
        tmp_dir = Path(tmp)
        local_name = f"input{image_path.suffix.lower() or '.png'}"
        shutil.copy2(image_path, tmp_dir / local_name)
        try:
            proc = subprocess.run(
                [binary, local_name, "stdout", "-l", lang, "--psm", str(psm), "tsv"],
                cwd=tmp_dir,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return [], [], lang, warnings + [f"tesseract 超时（{timeout}s）"]
        except Exception as exc:
            return [], [], lang, warnings + [f"tesseract 执行失败: {exc}"]
        if proc.returncode != 0:
            return (
                [],
                [],
                lang,
                warnings + [f"tesseract 失败: {proc.stderr.strip()[:200]}"],
            )
        lines, words = _parse_tsv(proc.stdout)
        return lines, words, lang, warnings


def _ocr_crop(pil_image, requested_lang: str) -> list[dict]:
    with tempfile.TemporaryDirectory(prefix="ui-ocr-crop-") as tmp:
        tmp_dir = Path(tmp)
        crop = pil_image
        if crop.width < 360:
            crop = crop.resize((crop.width * 2, crop.height * 2), resample=3)
        for psm in (6, 11):
            crop_path = tmp_dir / "crop.png"
            crop.save(crop_path)
            lines, _, _, _ = _ocr_file(crop_path, requested_lang, psm=psm)
            if lines:
                return lines
        # White text on dark/saturated buttons often OCRs better inverted.
        inverted = crop.convert("RGB")
        pixels = inverted.load()
        for y in range(inverted.height):
            for x in range(inverted.width):
                r, g, b = pixels[x, y]
                pixels[x, y] = (255 - r, 255 - g, 255 - b)
        inv_path = tmp_dir / "crop-inverted.png"
        inverted.save(inv_path)
        lines, _, _, _ = _ocr_file(inv_path, requested_lang, psm=6)
        return lines


def _color_stats(pil_image) -> dict:
    import numpy as np  # type: ignore

    array = np.asarray(pil_image.convert("RGB"))
    sampled = False
    pixels = array.reshape(-1, 3)
    if pixels.shape[0] > 4_000_000:
        pixels = pixels[::2]
        sampled = True
    # np.unique on packed RGB channels is fast for screenshots
    unique, counts = np.unique(pixels, axis=0, return_counts=True)
    total = int(counts.sum())
    order = np.argsort(-counts)
    palette: list[dict] = []
    for idx in order[:32]:
        rgb = tuple(int(x) for x in unique[idx])
        share = float(counts[idx]) / max(total, 1)
        palette.append(
            {
                "hex": _hex(rgb),
                "rgb": list(rgb),
                "count": int(counts[idx]),
                "share": round(share, 6),
                "suggested_role": _classify_color(rgb, share),
            }
        )
    return {
        "mode": "exact" if len(unique) <= 4096 else "exact_top_with_many_colors",
        "unique_color_count": int(len(unique)),
        "sampled": sampled,
        "background": palette[0]["hex"] if palette else None,
        "accents": [
            item["hex"] for item in palette if item["suggested_role"] == "accent"
        ][:6],
        "text_colors": [
            item["hex"] for item in palette if item["suggested_role"] == "text"
        ][:4],
        "palette": palette,
    }


def _bbox_contains(outer: list[int], inner: list[int]) -> bool:
    ox, oy, ow, oh = outer
    ix, iy, iw, ih = inner
    cx, cy = ix + iw / 2, iy + ih / 2
    return ox <= cx <= ox + ow and oy <= cy <= oy + oh


def analyze_image(image_path: Path, ocr_lang: str = "chi_sim+eng") -> dict:
    image_path = image_path.resolve()
    if not image_path.is_file():
        raise VisionError("IMAGE_NOT_FOUND", f"图片不存在: {image_path}")
    if image_path.suffix.lower() not in IMAGE_SUFFIXES:
        raise VisionError("IMAGE_FORMAT", f"不支持的图片格式: {image_path.suffix}")
    try:
        from PIL import Image  # type: ignore

        pil_image = Image.open(image_path).convert("RGB")
    except ImportError as exc:
        raise VisionError(
            "VISION_DEPS_MISSING",
            "缺少 Pillow/Pillow 依赖，无法做截图颜色/组件分析；可手工核对或安装 Pillow+numpy+opencv-python",
        ) from exc
    except Exception as exc:
        raise VisionError("IMAGE_INVALID", f"图片无法读取: {exc}") from exc

    warnings: list[str] = []
    width, height = pil_image.size
    colors = _color_stats(pil_image)
    ocr_lines, ocr_words, ocr_used_lang, ocr_warnings = _ocr_file(image_path, ocr_lang)
    warnings.extend(ocr_warnings)

    components: list[dict] = []
    used_ocr_indices: set[int] = set()

    # Optional OpenCV visual region detection
    try:
        import cv2  # type: ignore
        import numpy as np  # type: ignore

        array = np.asarray(pil_image)
        bg_hex = colors.get("background")
        bg_rgb = _rgb_from_hex(bg_hex) if bg_hex else None
        if bg_rgb is not None:
            diff = np.abs(array.astype(np.int16) - np.array(bg_rgb, dtype=np.int16))
            distance = diff.sum(axis=2)
            mask = (distance > 36).astype("uint8") * 255
        else:
            mask = cv2.cvtColor(array, cv2.COLOR_RGB2GRAY)
            mask = cv2.Canny(mask, 60, 160)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        regions = []
        image_area = float(width * height)
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            if w < 12 or h < 10:
                continue
            area = w * h
            if area < image_area * 0.002 or area > image_area * 0.82:
                continue
            contour_area = cv2.contourArea(contour)
            rectangularity = contour_area / max(area, 1)
            region_rgb = array[y : y + h, x : x + w].reshape(-1, 3)
            # most common exact non-background color
            uniq, counts = np.unique(region_rgb, axis=0, return_counts=True)
            order = np.argsort(-counts)
            fill_rgb = None
            for idx in order:
                candidate = tuple(int(v) for v in uniq[idx])
                if bg_rgb is None or candidate != bg_rgb:
                    fill_rgb = candidate
                    break
            if fill_rgb is None:
                fill_rgb = tuple(int(v) for v in uniq[order[0]])
            fill_hex = _hex(fill_rgb)
            aspect = w / max(h, 1)
            area_ratio = area / image_area
            region_type = "panel"
            if 1.15 <= aspect <= 7.0 and area_ratio <= 0.22 and rectangularity >= 0.45:
                region_type = "button_like"
            regions.append(
                {
                    "bbox": [int(x), int(y), int(w), int(h)],
                    "fill": fill_hex,
                    "area_ratio": area_ratio,
                    "aspect": aspect,
                    "rectangularity": rectangularity,
                    "type": region_type,
                }
            )
        regions.sort(key=lambda r: -r["area_ratio"])
        for region in regions[:16]:
            x, y, w, h = region["bbox"]
            inside_words = [
                word
                for word in ocr_words
                if _bbox_contains(region["bbox"], word["bbox"])
            ]
            text = _normalize_text(" ".join(word["text"] for word in inside_words))
            method = "visual+ocr"
            if not text and region["type"] == "button_like":
                crop = pil_image.crop((x, y, x + w, y + h))
                crop_lines = _ocr_crop(crop, ocr_lang)
                if crop_lines:
                    text = _normalize_text(
                        " ".join(line["text"] for line in crop_lines)
                    )
                    method = "visual+ocr_crop"
            if not text:
                continue
            compact = text.replace(" ", "")
            action_like = bool(ACTION_WORDS.match(compact)) or any(
                word in compact
                for word in (
                    "提交",
                    "查询",
                    "取消",
                    "确定",
                    "保存",
                    "删除",
                    "登录",
                    "支付",
                    "购买",
                )
            )
            if region["area_ratio"] >= 0.06 and y < height * 0.2 and w > width * 0.6:
                ctype = "header"
            elif (
                INPUT_HINTS.search(compact)
                and region["aspect"] >= 2.0
                and h <= height * 0.16
            ):
                ctype = "input"
            elif region["type"] == "button_like" or action_like:
                ctype = "button"
            elif region["area_ratio"] >= 0.06:
                ctype = "card"
            else:
                ctype = "panel"
            components.append(
                {
                    "type": ctype,
                    "text": text,
                    "bbox": region["bbox"],
                    "fill_color": region["fill"],
                    "confidence": 0.78 if method == "visual+ocr" else 0.68,
                    "method": method,
                }
            )

        # Accent-colored regions (buttons/badges/headers) inside cards are not
        # returned by RETR_EXTERNAL on the background-difference mask.
        hsv = cv2.cvtColor(array, cv2.COLOR_RGB2HSV)
        accent_mask = ((hsv[:, :, 1] > 60) & (hsv[:, :, 2] > 35)).astype("uint8") * 255
        accent_mask = cv2.morphologyEx(
            accent_mask,
            cv2.MORPH_CLOSE,
            cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3)),
        )
        accent_contours, _ = cv2.findContours(
            accent_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        accent_regions: list[dict] = []
        for contour in accent_contours:
            x, y, w, h = cv2.boundingRect(contour)
            if w < 24 or h < 16:
                continue
            area = w * h
            if area < image_area * 0.0015 or area > image_area * 0.45:
                continue
            contour_area = cv2.contourArea(contour)
            rectangularity = contour_area / max(area, 1)
            if rectangularity < 0.4:
                continue
            region_rgb = array[y : y + h, x : x + w].reshape(-1, 3)
            uniq, counts = np.unique(region_rgb, axis=0, return_counts=True)
            order = np.argsort(-counts)
            fill_rgb = tuple(int(v) for v in uniq[order[0]])
            for idx in order:
                cand = tuple(int(v) for v in uniq[idx])
                r, g, b = (v / 255.0 for v in cand)
                _, sat, val = colorsys.rgb_to_hsv(r, g, b)
                if sat > 0.25 and val > 0.2:
                    fill_rgb = cand
                    break
            aspect = w / max(h, 1)
            area_ratio = area / image_area
            accent_regions.append(
                {
                    "bbox": [int(x), int(y), int(w), int(h)],
                    "fill": _hex(fill_rgb),
                    "aspect": aspect,
                    "area_ratio": area_ratio,
                }
            )
        accent_regions.sort(key=lambda r: -r["area_ratio"])
        for region in accent_regions[:12]:
            x, y, w, h = region["bbox"]
            inside_words = [
                word
                for word in ocr_words
                if _bbox_contains(region["bbox"], word["bbox"])
            ]
            text = _normalize_text(" ".join(word["text"] for word in inside_words))
            method = "visual+ocr"
            if not text:
                crop = pil_image.crop((x, y, x + w, y + h))
                crop_lines = _ocr_crop(crop, ocr_lang)
                if crop_lines:
                    text = _normalize_text(
                        " ".join(line["text"] for line in crop_lines)
                    )
                    method = "visual+ocr_crop"
            compact = text.replace(" ", "")
            if region["area_ratio"] >= 0.04 and y < height * 0.22 and w > width * 0.5:
                ctype = "header"
            elif (
                1.1 <= region["aspect"] <= 7.0
                and region["area_ratio"] <= 0.25
                and (ACTION_WORDS.match(compact) or True)
            ):
                ctype = "button"
            elif region["area_ratio"] >= 0.05:
                ctype = "banner" if region["aspect"] >= 2.5 else "panel"
            else:
                ctype = "badge"
            # Skip if an identical bbox/fill already exists
            if any(
                item["bbox"] == region["bbox"]
                and item.get("fill_color") == region["fill"]
                for item in components
            ):
                continue
            components.append(
                {
                    "type": ctype,
                    "text": text,
                    "bbox": region["bbox"],
                    "fill_color": region["fill"],
                    "confidence": 0.82 if method == "visual+ocr" else 0.60,
                    "method": method if text else "visual_only",
                }
            )
    except ImportError:
        warnings.append(
            "未安装 opencv-python/numpy，跳过基于像素区域的组件检测，仅用 OCR 启发式"
        )
    except Exception as exc:
        warnings.append(f"视觉区域检测降级: {exc}")

    # OCR heuristic components / text blocks
    if ocr_lines:
        heights = sorted(line["bbox"][3] for line in ocr_lines)
        median_height = heights[len(heights) // 2] if heights else 0
        for index, line in enumerate(ocr_lines):
            if index in used_ocr_indices:
                continue
            text = line["text"].strip()
            if not text:
                continue
            bbox = line["bbox"]
            if any(
                _bbox_contains(item["bbox"], bbox) or _bbox_contains(bbox, item["bbox"])
                for item in components
            ):
                continue
            w, h = bbox[2], bbox[3]
            compact = text.replace(" ", "")
            ctype = "text"
            if ACTION_WORDS.match(compact) or any(
                word in compact
                for word in (
                    "提交",
                    "取消",
                    "查询",
                    "确定",
                    "保存",
                    "删除",
                    "登录",
                    "支付",
                    "购买",
                )
            ):
                ctype = "button"
            elif INPUT_HINTS.search(compact) and w / max(h, 1) >= 2.8:
                ctype = "input"
            elif h >= max(median_height * 1.35, 26) and (
                index == 0 or bbox[1] < height * 0.25
            ):
                ctype = "heading"
            components.append(
                {
                    "type": ctype,
                    "text": text,
                    "bbox": bbox,
                    "fill_color": None,
                    "confidence": round(line["confidence"], 3),
                    "method": "ocr_heuristic",
                }
            )

    components.sort(key=lambda item: (item["bbox"][1], item["bbox"][0]))
    # de-duplicate identical text + overlapping bbox
    deduped: list[dict] = []
    for item in components:
        duplicate = any(
            other["text"] == item["text"]
            and abs(other["bbox"][0] - item["bbox"][0]) < 6
            and abs(other["bbox"][1] - item["bbox"][1]) < 6
            for other in deduped
        )
        if not duplicate:
            deduped.append(item)

    return {
        "ok": True,
        "image": str(image_path),
        "width": width,
        "height": height,
        "ocr_engine": "tesseract" if ocr_used_lang else None,
        "ocr_lang": ocr_used_lang,
        "ocr_available": bool(ocr_used_lang),
        "ocr_lines": ocr_lines,
        "ocr_text": "\n".join(line["text"] for line in ocr_lines),
        "colors": colors,
        "components": deduped,
        "warnings": warnings,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    analyze = sub.add_parser(
        "analyze", help="分析单张 UI 截图（OCR/精确取色/组件候选）"
    )
    analyze.add_argument("--image", required=True)
    analyze.add_argument("--ocr-lang", default="chi_sim+eng")
    analyze.set_defaults(func=lambda args: _run_analyze(args))
    return parser


def _run_analyze(args: argparse.Namespace) -> int:
    try:
        result = analyze_image(Path(args.image), args.ocr_lang)
    except VisionError as exc:
        print(
            json.dumps(
                {"ok": False, "error": {"code": exc.code, "message": exc.message}},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
