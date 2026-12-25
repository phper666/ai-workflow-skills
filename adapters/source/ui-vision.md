# UI 截图 OCR / 精确取色 / 组件识别

`scripts/ui-spec-extract.py propose` 对原型目录截图分析时，会调用 `scripts/ui-vision-extract.py analyze`；也可单独运行分析单张截图。

## 用法

```bash
# 单张截图分析（结构化 JSON）
python3 scripts/ui-vision-extract.py analyze --image sources/order-prototype.png

# 原型目录建议草稿（含结构化文件 + 截图 OCR/取色/组件）
python3 scripts/ui-spec-extract.py propose --repo . --slug order-m1 --out /tmp/ui-proposal.md
python3 scripts/ui-spec-extract.py propose --prototype-dir docs/prototype/2026-12-25-order-m1-prototype \
  --slug order-m1
```

## 能力

- **OCR**：调用本机 `tesseract`（默认 `chi_sim+eng`，支持 `--ocr-lang`）；输出文本、置信度、bbox；输出前对中文词间空格和标点做归一化。缺失 `tesseract` 时明确 warning 降级。
- **精确取色**：用 Pillow + numpy 统计截图像素（小图精确统计；超大图抽样标注），输出背景建议、强调色、主色板 hex/占比/角色建议（background/text/accent/neutral）。
- **组件识别候选**：
  - OpenCV 背景差 + 高饱和色区域轮廓：识别 header/button/card/input/panel 候选，采样精确填充色；
  - OCR 词/行 bbox + 关键词启发式：补充按钮/输入框/标题；对高饱和按钮 crop OCR 吃回文字；
  - 输出 `type/text/bbox/fill_color/confidence/method`，标注是候选，供人工评审。
- 可选依赖：Pillow、numpy、opencv-python、tesseract CLI；缺失时按能力降级，不阻断核心流程。

## 低保真 HTML 线框草稿（可选）

```bash
python3 scripts/ui-html-draft.py generate --repo . --slug order-m1 --out /tmp/order-draft.html
# 或直接指定原型目录
python3 scripts/ui-html-draft.py generate --prototype-dir docs/prototype/... --slug order-m1 --out /tmp/order-draft.html
```

- 只消费视觉分析结果生成可打开的 HTML 线框草稿，明确标注 **LOW-FIDELITY DRAFT**；
- 不还原真实 DOM/间距/字体/图标/交互状态/响应式，不得作为像素级验收依据，也不能替代原始设计/生产实现；
- 默认输出 JSON（含 `html` 与 warnings），`--out` 才写文件；不改 docs 基线。

## 边界

- 只输出建议 JSON/Markdown，**拒绝直接覆盖 `docs/ui/UI规范.md`**。
- OCR 文本可能误识别；精确取色是像素统计/角色建议，不等于设计语义；纯图片字体无法准确识别，必须人工核对。
- 组件识别是启发式候选（按钮/输入框/卡片/标题等），不替代设计稿/组件库核对。
- **不能把一张 UI 截图可靠地自动还原成生产 HTML**：当前分析不还原精确 DOM 结构/嵌套/绝对定位/间距/字体/图标/交互状态；只能辅助提取文本、配色与候选组件。若前端要按截图实现 HTML，应以原始设计稿/Figma 或 HTML 导出为主要输入，截图与 `docs/ui/UI规范.md` 作为视觉基线，由前端实现后经人工/QA 视觉核验；不要把 OCR/候选组件当像素级设计还原承诺。
