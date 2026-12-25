# 内置文档转换器（PDF / Word / PPT / 图片）

`scripts/intake-convert.py` 把产品提供的本地文档转成 intake staging 的规范化 Markdown 或原型资产；只写 staging，不覆盖 `docs/prd/`、`docs/prototype/`、`docs/spec/inputs/`。

## 用法

```bash
# 查看本机可用解析/渲染 provider
python3 scripts/intake-convert.py providers

# PRD 文档 -> staging prd.md + assets/
python3 scripts/intake-convert.py convert \
  --input sources/order-cancel.docx --kind prd --slug order-m1 --out /tmp/order-prd-staging

# PPT / PDF 同样可转 prd
python3 scripts/intake-convert.py convert \
  --input sources/coupon-stack.pptx --kind prd --slug coupon-m1 --out /tmp/coupon-prd-staging

# 原型 -> staging prototype/（README.md + screens/）
python3 scripts/intake-convert.py convert \
  --input sources/order-prototype.png --kind prototype --slug order-m1 --out /tmp/order-proto-staging
python3 scripts/intake-convert.py convert \
  --input sources/prototype.pdf --kind prototype --slug order-m1 --out /tmp/proto-pdf-staging
```

## 支持范围

| 输入 | `--kind prd` | `--kind prototype` | 实现 |
|:--|:--|:--|:--|
| `.docx` | 标题/段落/表格/图片 → Markdown + assets | 提取嵌入图片为 screens | Python 标准库 zip + XML 解析（内置） |
| `.doc`（旧版） | 转纯文本/尽量保留表格图片；优先 LibreOffice 转 docx 后标准库解析 | 通过 LibreOffice 转 docx 后提取图片；纯文本 provider 无图片 | 跨平台优先 `soffice`/`libreoffice`（Linux/Windows/macOS）；Linux 回退 `antiword`/`catdoc`；macOS 回退 `textutil` |
| `.pptx` | 幻灯片文本/表格/图片 → Markdown + assets | 提取嵌入图片为 screens | Python 标准库 zip + XML 解析（内置） |
| `.pdf` | 按页提取文本/表格（去重）→ Markdown；无文本层时渲染 + tesseract OCR 兜底 | 按页渲染 PNG 为 screens | 文本：`pdfplumber` / `pypdf` / `pdftotext` / `markitdown`；扫描件 OCR：`pypdfium2` + `tesseract`；渲染：`pypdfium2`（可选 provider） |
| `.png/.jpg/.jpeg/.webp/.bmp/.tif` | 不支持 | 复制为单张 screen | 标准库复制；配合 UI 视觉分析 |

## 输出

- `prd.md`：带来源文件、sha256、转换器、时间头；正文为规范化 Markdown；图片链接在 `assets/`。
- `prototype/README.md`：来源、时间、屏幕映射表（流程/ACC 待共识生成）；`prototype/screens/S-XX-*.png`。
- `manifest.json`：`converter` / `source_sha256` / `assets` / `screens` / `stats` / `warnings`；`staging_only=true`。

## 边界与降级

- 只读源文件；不改写原件；输出必须写空 staging 目录，避免覆盖已接受基线。
- 旧 `.doc` 不是 ZIP/XML（OLE 二进制），不能靠标准库可靠解析；跨平台建议安装 LibreOffice（`soffice --headless --convert-to docx`），Linux 可备选 `antiword`/`catdoc`，macOS 可用 `textutil`。没有 provider 时返回 `DOC_PROVIDER_MISSING`，要求先另存为 `.docx`/PDF；`.ppt` 旧格式不支持（按约定不处理，先转 `.pptx`/PDF/PNG）。
- PDF 文本 provider 缺失时返回 `PDF_PROVIDER_MISSING`；PDF 渲染 provider 缺失时返回 `PDF_RENDER_PROVIDER_MISSING`；**扫描 PDF（无文本层）**会自动渲染页面并用 tesseract OCR（`chi_sim+eng`）输出 Markdown；若 tesseract/pypdfium2 不可用则返回 `PDF_NO_TEXT`，要求提供清晰 PDF/截图或手工补充，不静默编造。PDF 文本 provider 顺序：`pdfplumber` → `pypdf` → `pdftotext` → `markitdown`。
- 转换结果仍需产品/PM 审查确认后，由 `consensus-doc` 保存为当前 accepted 基线。
