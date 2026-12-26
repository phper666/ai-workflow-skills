# UI 规范

> 状态：草稿（由原型截图视觉提取生成，待产品/设计/技术确认）
> 来源需求：`order-cancel-proto`（订单取消，模式 C 原型接入）
> 来源版本：`docs/prototype/2026-12-25-order-cancel-proto-prototype/`（2026-12-25，internal，eval fixture）
> 来源元数据：`docs/spec/inputs/order-cancel-proto.json`
> 提取方式：`scripts/ui-vision-extract.py analyze` + `scripts/ui-spec-extract.py propose`（OCR=tesseract chi_sim+eng，像素取色/组件候选）

## 1. 配色（精确像素统计，候选）

| 角色（建议） | 色值 | 占比 | 说明 |
|:--|:--|:--|:--|
| background | `#F5F7FA` | 43.47% | 页面主背景 |
| background/surface | `#FFFFFF` | 34.08% | 卡片/输入框背景 |
| accent/header | `#1E3A8A` | 17.02% | 顶部导航/标题栏背景（候选） |
| accent/primary-button | `#2563EB` | 1.94% | “提交查询”按钮（候选） |
| accent/danger-button | `#EF4444` | 1.52% | “取消订单”按钮（候选） |
| border/divider | `#E2E8F0` | 0.63% | 边框/分隔（候选） |
| border/input | `#CBD5E1` | 0.33% | 输入边框（候选） |
| text/primary | `#111827` | 0.11% | 主文本（候选） |

> 注：颜色为截图像素统计与角色建议，不等同设计系统语义；最终语义（主色/状态色/文字层级）需设计确认。

## 2. 字体/字号/字重

- 原型截图未提取到可确认字体族/字号/字重 token（无 CSS/HTML/design tokens）。
- OCR 可见文本：`订单管理`、`搜索订单号`、`订单号:20261225001`、`状态:待发货`、`提交查询`、`取消订单`。
- 需人工确认：字体族、标题/正文/按钮字号与字重层级。

## 3. 组件（视觉+OCR 候选）

| 类型 | 文本/OCR | bbox (x,y,w,h) | 填充色 | 置信度 | 方法 |
|:--|:--|:--|:--|:--:|:--|
| header | 订单管理 | [0, 0, 1000, 121] | #1E3A8A | 0.78 | visual+ocr |
| input | 搜索订单号 | [60, 170, 531, 61] | #FFFFFF | 0.78 | visual+ocr |
| button | 提交查询 | [660, 170, 241, 61] | #2563EB | 0.68 | visual+ocr_crop |
| card | 订单号:20261225001 状态:待发货 | [60, 290, 841, 271] | #FFFFFF | 0.78 | visual+ocr |
| button | 取消订单 | [90, 460, 191, 61] | #EF4444 | 0.60 | visual+ocr_crop |

## 4. 布局/间距（候选观察）

- 页面宽度基线：1000px（截图宽）。
- 顶部 header 高约 121px，深蓝底白字。
- 搜索区：输入框位于左（x=60, y=170, 531x61），查询按钮位于右（x=660, y=170, 241x61），同高对齐。
- 订单卡片：白底卡片（x=60, y=290, 841x271），内含订单号/状态文本与危险色取消按钮（x=90, y=460, 191x61）。
- 间距/圆角/阴影/响应式规则：截图无法可靠提取，需设计确认。

## 5. 提取限制与人工确认

- 自动提取基于截图 OCR/像素统计/组件候选，不是像素级 HTML 还原；无法可靠恢复 DOM 嵌套、精确间距、字体、交互状态。
- 需人工确认：配色语义、字体层级、组件状态（hover/disabled/loading/error）、搜索无结果/空态、取消确认弹窗、响应式布局。
- 本规范随共识/设计更新；实现与 QA 以当前原型基线 + 本规范确认为准。
