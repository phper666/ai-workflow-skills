#!/usr/bin/env python3
"""内置文档转换器：将 PDF / Word / PPT（及图片）转为 intake staging 的 Markdown/原型资产。

设计：
- DOCX / PPTX 使用 Python 标准库（zipfile + ElementTree）读取 XML，内置解析
- PDF 文本优先使用本机可选解析器（pdfplumber / pypdf / pdftotext），不写回原件
- PDF 原型渲染、PPT/Word 嵌入图片提取为图片使用本机可选渲染器（pypdfium2）；缺失时明确降级
- 输出只写 staging 目录（prd.md / prototype/ / manifest.json），绝不直接改写 docs/ 基线
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
W = f"{{{W_NS}}}"
A = f"{{{A_NS}}}"
P = f"{{{P_NS}}}"
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9\u4e00-\u9fff_-]+")


class ConvertError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_component(name: str, fallback: str = "document") -> str:
    value = SAFE_NAME_RE.sub("-", (name or "").strip()).strip("-_")
    return (value or fallback)[:48]


def _prepare_out_dir(path: Path) -> Path:
    out = path.resolve()
    if out.exists():
        if not out.is_dir():
            raise ConvertError("OUT_NOT_DIR", f"staging 路径不是目录: {out}")
        if any(out.iterdir()):
            raise ConvertError("OUT_NOT_EMPTY", f"staging 目录必须为空: {out}")
    else:
        out.mkdir(parents=True, exist_ok=True)
    return out


def _provider_status() -> dict:
    def has_module(name: str) -> bool:
        try:
            __import__(name)
        except Exception:
            return False
        return True

    return {
        "docx": {"internal": True, "provider": "stdlib_zip_xml"},
        "pptx": {"internal": True, "provider": "stdlib_zip_xml"},
        "pdf_text": {
            "pdfplumber": has_module("pdfplumber"),
            "pypdf": has_module("pypdf"),
            "pdftotext": bool(shutil.which("pdftotext")),
            "markitdown": has_module("markitdown"),
        },
        "pdf_render": {"pypdfium2": has_module("pypdfium2")},
        "legacy_doc": {
            "libreoffice": bool(shutil.which("soffice") or shutil.which("libreoffice")),
            "antiword": bool(shutil.which("antiword")),
            "catdoc": bool(shutil.which("catdoc")),
            "textutil": bool(shutil.which("textutil")),
        },
        "images": sorted(IMAGE_SUFFIXES),
    }


def _md_escape(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", str(value or ""))
    return normalized.replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()


def _table_markdown(rows: list[list[str]]) -> list[str]:
    clean_rows = [
        [_md_escape(cell) for cell in row]
        for row in rows
        if any(str(c).strip() for c in row)
    ]
    if not clean_rows:
        return []
    width = max(len(row) for row in clean_rows)
    padded = [row + [""] * (width - len(row)) for row in clean_rows]
    lines = [
        "| " + " | ".join(padded[0]) + " |",
        "| " + " | ".join(["---"] * width) + " |",
    ]
    lines.extend("| " + " | ".join(row) + " |" for row in padded[1:])
    return lines + [""]


def _docx_title(path: Path, zip_file: zipfile.ZipFile) -> str:
    try:
        core = ET.fromstring(zip_file.read("docProps/core.xml"))
        for tag in ("{http://purl.org/dc/elements/1.1/}title",):
            node = core.find(tag)
            if node is not None and (node.text or "").strip():
                return node.text.strip()
    except Exception:
        pass
    return path.stem


def _docx_markdown(path: Path) -> tuple[str, list[str], list[str], dict[str, bytes]]:
    try:
        with zipfile.ZipFile(path) as zf:
            if "word/document.xml" not in zf.namelist():
                raise ConvertError(
                    "DOCX_INVALID", "缺少 word/document.xml，可能不是合法 DOCX"
                )
            title = _docx_title(path, zf)
            root = ET.fromstring(zf.read("word/document.xml"))
            body = root.find(f"{W}body")
            if body is None:
                raise ConvertError("DOCX_INVALID", "DOCX 缺少 body")
            lines: list[str] = []
            for child in body:
                if child.tag == f"{W}p":
                    text = "".join(t.text or "" for t in child.iter(f"{W}t")).strip()
                    if not text:
                        continue
                    style_node = child.find(f"{W}pPr/{W}pStyle")
                    style = (
                        style_node.get(f"{W}val") if style_node is not None else ""
                    ) or ""
                    lower = style.lower()
                    heading_level = None
                    match = re.search(r"heading\s*([1-6])", lower)
                    if match:
                        heading_level = min(6, int(match.group(1)) + 1)
                    elif lower in {"title", "subtitle"}:
                        heading_level = 1
                    outline = child.find(f"{W}pPr/{W}outlineLvl")
                    if heading_level is None and outline is not None:
                        try:
                            heading_level = min(6, int(outline.get(f"{W}val", "0")) + 2)
                        except ValueError:
                            heading_level = None
                    if heading_level is not None:
                        lines.append("#" * heading_level + " " + text)
                    elif child.find(f"{W}pPr/{W}numPr") is not None or "list" in lower:
                        lines.append("- " + text)
                    else:
                        lines.append(text)
                    lines.append("")
                elif child.tag == f"{W}tbl":
                    rows: list[list[str]] = []
                    for tr in child.findall(f"{W}tr"):
                        row: list[str] = []
                        for tc in tr.findall(f"{W}tc"):
                            parts = []
                            for p in tc.findall(f"{W}p"):
                                part = "".join(
                                    t.text or "" for t in p.iter(f"{W}t")
                                ).strip()
                                if part:
                                    parts.append(part)
                            row.append(" / ".join(parts))
                        rows.append(row)
                    lines.extend(_table_markdown(rows))
            media = sorted(
                name
                for name in zf.namelist()
                if name.startswith("word/media/") and not name.endswith("/")
            )
            media_data = {name: zf.read(name) for name in media}
            return title, lines, media, media_data
    except zipfile.BadZipFile as exc:
        raise ConvertError("DOCX_INVALID", f"无法读取 DOCX（zip 损坏）: {exc}") from exc


def _run_text_provider(argv: list[str], timeout: int = 120) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        return 127, "", "command not found"
    except subprocess.TimeoutExpired:
        return 124, "", f"timeout ({timeout}s)"
    return proc.returncode, proc.stdout, proc.stderr


def _soffice_binary() -> str | None:
    if "SOFFICE_BIN" in os.environ:
        return os.environ.get("SOFFICE_BIN") or None
    return shutil.which("soffice") or shutil.which("libreoffice")


def _legacy_doc_markdown(
    path: Path,
) -> tuple[str, list[str], list[str], dict[str, bytes], str]:
    """旧 .doc 跨平台转换：LibreOffice（优先，保留表格/图片）→ antiword → catdoc → macOS textutil。"""
    errors: list[str] = []
    soffice = _soffice_binary()
    if soffice:
        with tempfile.TemporaryDirectory(prefix="intake-doc-") as tmp:
            tmp_path = Path(tmp)
            out_dir = tmp_path / "out"
            out_dir.mkdir()
            profile = (tmp_path / "profile").as_uri()
            code, _stdout, stderr = _run_text_provider(
                [
                    soffice,
                    "--headless",
                    f"-env:UserInstallation={profile}",
                    "--convert-to",
                    "docx",
                    "--outdir",
                    str(out_dir),
                    str(path),
                ]
            )
            produced = sorted(out_dir.glob("*.docx"))
            if code == 0 and produced:
                title, lines, media, media_data = _docx_markdown(produced[0])
                return title, lines, media, media_data, "libreoffice_docx_stdlib"
            errors.append(f"libreoffice({code}): {(stderr or '').strip()[:120]}")
    for provider in ("antiword", "catdoc"):
        executable = shutil.which(provider)
        if not executable:
            continue
        code, stdout, stderr = _run_text_provider([executable, str(path)], timeout=60)
        if code == 0 and stdout.strip():
            return path.stem, stdout.splitlines(), [], {}, provider
        errors.append(f"{provider}({code}): {(stderr or '').strip()[:120]}")
    textutil = shutil.which("textutil")
    if textutil:
        code, stdout, stderr = _run_text_provider(
            [textutil, "-convert", "txt", "-stdout", str(path)], timeout=60
        )
        if code == 0:
            return path.stem, stdout.splitlines(), [], {}, "textutil"
        errors.append(f"textutil({code}): {(stderr or '').strip()[:120]}")
    if errors:
        raise ConvertError(
            "DOC_CONVERT_FAILED",
            "旧版 .doc 转换失败：" + "；".join(errors[:2]) + "；可先另存为 .docx",
        )
    raise ConvertError(
        "DOC_PROVIDER_MISSING",
        "旧版 .doc 需要可用 provider：优先安装 LibreOffice（soffice/libreoffice；Linux/Windows/macOS 通用），或 Linux antiword/catdoc，macOS 可用 textutil；也可先另存为 .docx/PDF",
    )


def _extract_docx_media(
    media: list[str],
    media_data: dict[str, bytes],
    out: Path,
    kind: str,
    slug: str,
) -> tuple[list[dict], list[str]]:
    screens: list[dict] = []
    assets: list[str] = []
    if kind == "prd":
        assets_dir = out / "assets"
        for idx, name in enumerate(media[:50], 1):
            data = media_data[name]
            suffix = Path(name).suffix.lower() or ".bin"
            target = (
                assets_dir
                / f"docx-{idx:02d}-{_safe_component(Path(name).stem)}{suffix}"
            )
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            assets.append(target.relative_to(out).as_posix())
        return screens, assets
    proto = out / "prototype"
    for name in media[:50]:
        suffix = Path(name).suffix.lower()
        if suffix not in IMAGE_SUFFIXES:
            continue
        screen_id = f"S-{len(screens) + 1:02d}"
        target = (
            proto
            / "screens"
            / f"{screen_id}-{_safe_component(Path(name).stem, 'image')}{suffix}"
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(media_data[name])
        screens.append(
            {
                "id": screen_id,
                "name": Path(name).stem,
                "file": target.relative_to(proto).as_posix(),
            }
        )
    return screens, assets


def _pptx_slide_xmls(zf: zipfile.ZipFile) -> list[str]:
    slides = []
    for name in zf.namelist():
        match = re.fullmatch(r"ppt/slides/slide(\d+)\.xml", name)
        if match:
            slides.append((int(match.group(1)), name))
    return [name for _, name in sorted(slides)]


def _pptx_shape_text(shape: ET.Element) -> tuple[list[str], bool]:
    paragraphs: list[str] = []
    is_title = False
    ph = shape.find(f".//{P}ph")
    if ph is not None and ph.get("type") in {"title", "ctrTitle"}:
        is_title = True
    tx_bodies = list(shape.findall(f".//{P}txBody")) + list(
        shape.findall(f".//{A}txBody")
    )
    seen_paragraphs: set[int] = set()
    for tx_body in tx_bodies:
        for p in tx_body.findall(f"{A}p"):
            if id(p) in seen_paragraphs:
                continue
            seen_paragraphs.add(id(p))
            text = "".join(t.text or "" for t in p.iter(f"{A}t")).strip()
            if text:
                paragraphs.append(text)
    return paragraphs, is_title


def _pptx_table(frame: ET.Element) -> list[list[str]]:
    rows: list[list[str]] = []
    for tr in frame.findall(f".//{A}tbl/{A}tr"):
        row = []
        for tc in tr.findall(f"{A}tc"):
            tx_bodies = list(tc.findall(f"{A}txBody")) + list(
                tc.findall(f".//{P}txBody")
            )
            paragraphs: list[str] = []
            for body in tx_bodies:
                for p in body.findall(f"{A}p"):
                    text = "".join(t.text or "" for t in p.iter(f"{A}t")).strip()
                    if text:
                        paragraphs.append(text)
            row.append(" / ".join(paragraphs))
        rows.append(row)
    return rows


def _pptx_markdown(path: Path) -> tuple[str, list[str], list[str], dict[str, bytes]]:
    try:
        with zipfile.ZipFile(path) as zf:
            slides = _pptx_slide_xmls(zf)
            if not slides:
                raise ConvertError(
                    "PPTX_INVALID", "未发现 ppt/slides/slide*.xml，可能不是合法 PPTX"
                )
            title = path.stem
            try:
                core = ET.fromstring(zf.read("docProps/core.xml"))
                node = core.find("{http://purl.org/dc/elements/1.1/}title")
                if node is not None and (node.text or "").strip():
                    title = node.text.strip()
            except Exception:
                pass
            lines: list[str] = []
            for index, slide_name in enumerate(slides, 1):
                root = ET.fromstring(zf.read(slide_name))
                slide_texts: list[str] = []
                title_text = ""
                for child in list(root.iter()):
                    if child.tag == f"{P}sp":
                        paragraphs, is_title = _pptx_shape_text(child)
                        if is_title and paragraphs and not title_text:
                            title_text = paragraphs[0]
                            slide_texts.extend(paragraphs[1:])
                        else:
                            slide_texts.extend(paragraphs)
                    elif child.tag == f"{P}graphicFrame":
                        rows = _pptx_table(child)
                        if rows:
                            slide_texts.append(
                                "__TABLE__" + json.dumps(rows, ensure_ascii=False)
                            )
                heading = f"## 第 {index} 页" + (
                    f"：{title_text}" if title_text else ""
                )
                lines.append(heading)
                lines.append("")
                for item in slide_texts:
                    if item.startswith("__TABLE__"):
                        rows = json.loads(item[len("__TABLE__") :])
                        lines.extend(_table_markdown(rows))
                    else:
                        lines.append("- " + item)
                if slide_texts:
                    lines.append("")
            media = sorted(
                name
                for name in zf.namelist()
                if name.startswith("ppt/media/") and not name.endswith("/")
            )
            media_data = {name: zf.read(name) for name in media}
            return title, lines, media, media_data
    except zipfile.BadZipFile as exc:
        raise ConvertError("PPTX_INVALID", f"无法读取 PPTX（zip 损坏）: {exc}") from exc


def _pdf_extract_text_only(path: Path, max_pages: int) -> tuple[str, list[str], str]:
    """使用文本层 provider 返回 (title, markdown_lines, provider)。"""
    logging.getLogger("pdfminer").setLevel(logging.ERROR)
    errors: list[str] = []
    try:
        import pdfplumber  # type: ignore

        lines: list[str] = []
        with pdfplumber.open(str(path)) as pdf:
            pages = pdf.pages[:max_pages]
            for index, page in enumerate(pages, 1):
                lines.append(f"## 第 {index} 页")
                lines.append("")
                text = unicodedata.normalize(
                    "NFKC", (page.extract_text() or "").strip()
                )
                text_norm = re.sub(r"\s+", "", text)
                if text:
                    lines.extend(text.splitlines())
                    lines.append("")
                try:
                    for table in page.extract_tables() or []:
                        flat = re.sub(
                            r"\s+",
                            "",
                            unicodedata.normalize(
                                "NFKC",
                                "".join(
                                    str(cell or "") for row in table for cell in row
                                ),
                            ),
                        )
                        if flat and flat[:24] in text_norm:
                            continue
                        lines.extend(_table_markdown(table))
                except Exception:
                    pass
        return path.stem, lines, "pdfplumber"
    except ImportError:
        pass
    except Exception as exc:
        errors.append(f"pdfplumber: {exc}")
    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(str(path))
        lines = []
        for index, page in enumerate(reader.pages[:max_pages], 1):
            lines.append(f"## 第 {index} 页")
            lines.append("")
            text = unicodedata.normalize("NFKC", (page.extract_text() or "").strip())
            if text:
                lines.extend(text.splitlines())
                lines.append("")
        return path.stem, lines, "pypdf"
    except ImportError:
        pass
    except Exception as exc:
        errors.append(f"pypdf: {exc}")
    pdftotext = shutil.which("pdftotext")
    if pdftotext:
        proc = subprocess.run(
            [pdftotext, "-layout", str(path), "-"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if proc.returncode == 0:
            text = unicodedata.normalize("NFKC", proc.stdout)
            pages = text.split("\f")
            lines = []
            for index, page in enumerate(pages[:max_pages], 1):
                lines.append(f"## 第 {index} 页")
                lines.append("")
                if page.strip():
                    lines.extend(page.strip().splitlines())
                    lines.append("")
            return path.stem, lines, "pdftotext"
        errors.append(f"pdftotext: {proc.stderr[:120]}")
    try:
        from markitdown import MarkItDown  # type: ignore

        result = MarkItDown().convert(str(path))
        text = unicodedata.normalize("NFKC", (result.text_content or "").strip())
        lines = text.splitlines() if text else []
        if lines:
            return path.stem, lines, "markitdown"
        errors.append("markitdown: 未提取到文本")
    except ImportError:
        pass
    except Exception as exc:
        errors.append(f"markitdown: {exc}")
    raise (
        ConvertError(
            "PDF_PROVIDER_MISSING",
            "没有可用 PDF 文本解析器（需要 pdfplumber/pypdf/pdftotext 之一）；可先导出 Word/Markdown 或使用系统工具",
        )
        if not errors
        else ConvertError(
            "PDF_CONVERT_FAILED",
            "PDF 解析失败：" + "；".join(errors[:2]),
        )
    )


def _lines_have_text(lines: list[str]) -> bool:
    for line in lines:
        if line.startswith("## 第 ") and line.endswith(" 页"):
            continue
        if line.strip():
            return True
    return False


def _tesseract_provider() -> tuple[str | None, str | None]:
    binary = os.environ.get("TESSERACT_BIN") or shutil.which("tesseract")
    if not binary:
        return None, None
    try:
        proc = subprocess.run(
            [binary, "--list-langs"], capture_output=True, text=True, timeout=20
        )
    except Exception:
        return binary, None
    langs = [line.strip() for line in proc.stdout.splitlines()[1:] if line.strip()]
    usable = [lang for lang in ("chi_sim", "eng") if lang in langs]
    return binary, ("+".join(usable) if usable else None)


def _ocr_png_bytes(png: bytes, binary: str, lang: str, psm: int = 3) -> str:
    with tempfile.TemporaryDirectory(prefix="intake-pdf-ocr-") as tmp:
        tmp_dir = Path(tmp)
        image_path = tmp_dir / "page.png"
        image_path.write_bytes(png)
        try:
            proc = subprocess.run(
                [binary, "page.png", "stdout", "-l", lang, "--psm", str(psm)],
                cwd=tmp_dir,
                capture_output=True,
                text=True,
                timeout=120,
            )
        except Exception:
            return ""
        if proc.returncode != 0:
            return ""
        return unicodedata.normalize("NFKC", proc.stdout.strip())


def _pdf_extract_text(path: Path, max_pages: int) -> tuple[str, list[str], str]:
    """优先 PDF 文本层；无文本层（扫描件）回退渲染 + tesseract OCR。"""
    errors: list[str] = []
    try:
        title, lines, provider = _pdf_extract_text_only(path, max_pages)
        if _lines_have_text(lines):
            return title, lines, provider
        errors.append(f"{provider}: 无文本层")
    except ConvertError as exc:
        errors.append(exc.message)
    binary, lang = _tesseract_provider()
    if not binary or not lang:
        raise ConvertError(
            "PDF_NO_TEXT",
            "PDF 无可用文本层，且未找到可用 tesseract 语言包（chi_sim/eng）做 OCR；"
            + ("；".join(errors[:1]) if errors else ""),
        )
    try:
        pngs = _pdf_render_pages(path, max_pages)
    except ConvertError as exc:
        raise ConvertError(
            "PDF_NO_TEXT", f"PDF 无文本层且 OCR 渲染失败: {exc.message}"
        ) from exc
    lines: list[str] = []
    any_text = False
    for index, png in enumerate(pngs, 1):
        text = _ocr_png_bytes(png, binary, lang)
        lines.append(f"## 第 {index} 页")
        lines.append("")
        if text:
            any_text = True
            lines.extend(text.splitlines())
            lines.append("")
    if not any_text:
        raise ConvertError(
            "PDF_TEXT_EMPTY",
            "PDF 无文本层且 OCR 未识别到文本；请提供清晰 PDF/截图或手工补充",
        )
    return path.stem, lines, "pdf_render_ocr"


def _pdf_render_pages(path: Path, max_pages: int) -> list[bytes]:
    try:
        import pypdfium2 as pdfium  # type: ignore

        pdf = pdfium.PdfDocument(str(path))
        images: list[bytes] = []
        for index in range(min(len(pdf), max_pages)):
            bitmap = pdf[index].render(scale=1.6)
            pil_image = bitmap.to_pil()
            import io

            buffer = io.BytesIO()
            pil_image.save(buffer, format="PNG")
            images.append(buffer.getvalue())
        return images
    except ImportError as exc:
        raise ConvertError(
            "PDF_RENDER_PROVIDER_MISSING",
            "PDF 原型渲染需要 pypdfium2（或先导出 PNG/PDF 截图）",
        ) from exc
    except Exception as exc:
        raise ConvertError("PDF_RENDER_FAILED", f"PDF 页面渲染失败: {exc}") from exc


def _write_prototype_readme(
    proto_dir: Path,
    *,
    source_file: str,
    source_format: str,
    fetched_at: str,
    slug: str,
    screens: list[dict],
    converter: str,
) -> None:
    rows = []
    for screen in screens:
        rows.append(
            f"| {screen.get('id', '')} | {screen.get('name', '')} | `{screen.get('file', '')}` | 待补充 | 待共识生成 |"
        )
    if not rows:
        rows.append("| — | 未提取到图片 | — | — | — |")
    text = (
        f"# 原型基线（{slug or '<slug>'})\n\n"
        f"- 来源工具：{source_format}（{converter} 文档转换器）\n"
        f"- 来源文件：`{source_file}`\n"
        f"- 采集时间：{fetched_at}\n"
        "- UI 影响：是\n"
        f"- 关联输入元数据：`docs/spec/inputs/{slug or '<slug>'}.json`\n"
        "- 提取方式：intake-convert.py staging 草稿，待审查/确认后才可接受为基线\n\n"
        "## 页面 / 屏幕映射\n\n"
        "| 屏幕 ID | 名称 | 文件 | 所属流程 | 对应验收标准 |\n"
        "|:--|:--|:--|:--|:--|\n" + "\n".join(rows) + "\n"
    )
    (proto_dir / "README.md").write_text(text, encoding="utf-8")


def _prototype_from_screens(
    out: Path,
    screens: list[dict],
    source_file: str,
    source_format: str,
    fetched_at: str,
    slug: str,
    converter: str,
) -> dict:
    proto_dir = out / "prototype"
    (proto_dir / "screens").mkdir(parents=True, exist_ok=True)
    if not screens:
        raise ConvertError(
            "NO_PROTOTYPE_SCREENS",
            "未提取到原型图片/页面；PPT/Word 请确认含嵌入图片，或导出 PDF/PNG 后再转换",
        )
    _write_prototype_readme(
        proto_dir,
        source_file=source_file,
        source_format=source_format,
        fetched_at=fetched_at,
        slug=slug,
        screens=screens,
        converter=converter,
    )
    return {
        "prototype_dir": "prototype",
        "screens": screens,
        "prd_file": None,
    }


def convert_document(
    source: Path,
    kind: str,
    out_dir: Path,
    *,
    slug: str = "",
    title: str = "",
    max_pages: int = 20,
) -> dict:
    source = source.resolve()
    if not source.is_file():
        raise ConvertError("INPUT_NOT_FOUND", f"输入文件不存在: {source}")
    if kind not in {"prd", "prototype"}:
        raise ConvertError("KIND", "kind 必须为 prd 或 prototype")
    suffix = source.suffix.lower()
    out = _prepare_out_dir(out_dir)
    warnings: list[str] = []
    fetched_at = _now_iso()
    source_sha = _file_sha256(source)
    converter = ""
    extracted_title = title or source.stem
    md_lines: list[str] = []
    media: list[str] = []
    screens: list[dict] = []
    assets: list[str] = []
    stats: dict = {}

    if suffix in {".docx", ".doc"} and kind == "prd":
        if suffix == ".doc":
            title_from_doc, md_lines, media, media_data, converter = (
                _legacy_doc_markdown(source)
            )
            if media_data:
                screens, assets = _extract_docx_media(
                    media, media_data, out, kind, slug
                )
            extracted_title = title or title_from_doc
        else:
            title_from_docx, md_lines, media, media_data = _docx_markdown(source)
            screens, assets = _extract_docx_media(media, media_data, out, kind, slug)
            extracted_title = title or title_from_docx
            converter = "docx_stdlib_zip_xml"
        stats["images"] = len(media)
    elif suffix == ".pptx" and kind == "prd":
        title_from_pptx, md_lines, media, media_data = _pptx_markdown(source)
        screens, assets = _extract_docx_media(media, media_data, out, kind, slug)
        extracted_title = title or title_from_pptx
        converter = "pptx_stdlib_zip_xml"
        stats["media"] = len(media)
    elif suffix == ".pdf" and kind == "prd":
        title_from_pdf, md_lines, converter = _pdf_extract_text(source, max_pages)
        extracted_title = title or title_from_pdf
        stats["text_lines"] = len(md_lines)
    elif kind == "prototype":
        if suffix == ".pdf":
            pngs = _pdf_render_pages(source, max_pages)
            for png in pngs:
                screen_id = f"S-{len(screens) + 1:02d}"
                rel = f"screens/{screen_id}-page-{len(screens) + 1:02d}.png"
                target = out / "prototype" / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(png)
                screens.append(
                    {
                        "id": screen_id,
                        "name": f"第 {len(screens) + 1} 页",
                        "file": rel,
                    }
                )
            converter = "pdfium_render"
            stats["pages"] = len(screens)
        elif suffix in {".docx", ".pptx", ".doc"}:
            if suffix == ".docx":
                _, _, media, media_data = _docx_markdown(source)
                screens, _ = _extract_docx_media(media, media_data, out, kind, slug)
                converter = "docx_stdlib_zip_xml_media"
            elif suffix == ".pptx":
                _, _, media, media_data = _pptx_markdown(source)
                screens, _ = _extract_docx_media(media, media_data, out, kind, slug)
                converter = "pptx_stdlib_zip_xml_media"
            else:
                _, _, media, media_data, doc_converter = _legacy_doc_markdown(source)
                screens, _ = _extract_docx_media(media, media_data, out, kind, slug)
                converter = f"{doc_converter}_media"
            stats["media"] = len(media)
        elif suffix in IMAGE_SUFFIXES:
            screen_id = "S-01"
            rel = (
                f"screens/{screen_id}-{_safe_component(source.stem, 'screen')}{suffix}"
            )
            target = out / "prototype" / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            screens.append({"id": screen_id, "name": source.stem, "file": rel})
            converter = "image_copy"
            stats["images"] = 1
        else:
            raise ConvertError(
                "FORMAT_UNSUPPORTED",
                f"prototype 不支持该格式 {suffix}；支持 PDF/PNG/JPG/DOCX/PPTX（或先导出图片）",
            )
    else:
        raise ConvertError(
            "FORMAT_UNSUPPORTED",
            f"暂不支持 {suffix}（prd 支持 .docx/.doc/.pptx/.pdf；prototype 支持 .pdf/图片/.docx/.pptx）",
        )

    manifest: dict = {
        "schema": 1,
        "ok": True,
        "kind": kind,
        "source_file": str(source),
        "source_format": suffix.lstrip("."),
        "source_sha256": source_sha,
        "converter": converter,
        "title": extracted_title,
        "fetched_at": fetched_at,
        "prd_file": None,
        "prototype_dir": None,
        "screens": [],
        "assets": assets,
        "stats": stats,
        "warnings": warnings,
        "staging_only": True,
    }

    if kind == "prd":
        header = [
            f"# {extracted_title}",
            "",
            f"> 来源文件：`{source.name}`（{suffix.lstrip('.')}）",
            f"> 源文件 sha256：`{source_sha}`",
            f"> 转换器：`{converter}`",
            f"> 转换时间：{fetched_at}",
            "> 说明：staging 草稿；需产品/PM 审查确认后接受为当前基线。",
            "",
        ]
        body = "\n".join(md_lines).strip()
        if not body:
            warnings.append(
                "未提取到文本；可能是扫描 PDF/空文档，请检查原文件或使用 OCR/手工补充"
            )
            body = "_未提取到文本内容_"
        if assets:
            body += "\n\n## 提取图片\n\n" + "\n".join(f"- `{item}`" for item in assets)
        (out / "prd.md").write_text("\n".join(header) + body + "\n", encoding="utf-8")
        manifest["prd_file"] = "prd.md"
    else:
        proto_info = _prototype_from_screens(
            out,
            screens,
            source.name,
            suffix.lstrip("."),
            fetched_at,
            slug,
            converter,
        )
        manifest.update(proto_info)

    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def cmd_providers(_args: argparse.Namespace) -> int:
    print(
        json.dumps(
            {"ok": True, "providers": _provider_status()}, ensure_ascii=False, indent=2
        )
    )
    return 0


def cmd_convert(args: argparse.Namespace) -> int:
    manifest = convert_document(
        Path(args.input),
        args.kind,
        Path(args.out),
        slug=args.slug,
        title=args.title or "",
        max_pages=args.max_pages,
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    providers = sub.add_parser("providers", help="查看本机可用的文档解析/渲染 provider")
    providers.set_defaults(func=cmd_providers)
    convert = sub.add_parser(
        "convert", help="将 PDF/Word/PPT/图片转为 staging Markdown 或原型资产"
    )
    convert.add_argument("--input", required=True)
    convert.add_argument("--kind", choices=["prd", "prototype"], default="prd")
    convert.add_argument(
        "--out", required=True, help="staging 输出目录（必须为空/不存在）"
    )
    convert.add_argument("--slug", default="")
    convert.add_argument("--title", default=None)
    convert.add_argument("--max-pages", type=int, default=20)
    convert.set_defaults(func=cmd_convert)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except ConvertError as exc:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": {"code": exc.code, "message": exc.message},
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
