# 需求来源只读适配器（Phase 2 可选）

> 本目录只定义**可选只读接入**；核心 intake 流程不依赖这些适配器。没有 token/适配器时，产品给链接、导出文件或截图即可，流程不阻断。

## 能力矩阵

| 来源类型 | 路径 | 能力 | 需要 |
|:--|:--|:--|:--|
| Figma 文件/设计稿 | 内建 `scripts/intake-source.py fetch --tool figma` | 读取文件元数据、frame 列表、导出所选 frame PNG 到 staging | `FIGMA_TOKEN` 或 `FIGMA_ACCESS_TOKEN`（只读 scope） |
| 飞书/Confluence/Notion/墨刀/即时设计/蓝湖/Axure/其他 | `scripts/intake-source.py fetch --tool command --adapter-command "<cmd>"` | 由外部只读 adapter 拉取并写 staging（PRD 规范化文件 / 原型目录） | 外部 adapter 命令（见 `command.md`） |
| 手工导出/截图/本地文件 | 无需 adapter（intake SOP） | 产品提供 PNG/PDF/HTML/ZIP/文档/链接 | 无 |
| 本地 PDF/Word/PPT/图片 | `scripts/intake-convert.py convert` | 转 staging 的 `prd.md`/`assets/` 或 `prototype/`（不覆盖基线）；扫描 PDF 自动 OCR | DOCX/PPTX 内置；PDF/OCR 需本机 provider（见 `documents.md`） |
| 本地导出 command adapter 示例 | `adapters/source/command-example.py` | 演示 command 契约（复制 `prd.md` + `prototype/` 并返回 manifest/fingerprint） | Python 标准库；真实平台替换为只读 API/CLI |
| UI 截图 OCR/取色/组件 | `scripts/ui-spec-extract.py propose` + `scripts/ui-vision-extract.py` | OCR 文本、精确像素色板、组件候选（仅建议） | tesseract + Pillow/numpy/opencv-python（可选 provider，见 `ui-vision.md`） |

## 统一流程

```text
来源链接/导出物
  -> [可选] intake-source.py fetch（只读适配器）
  -> staging 目录（草稿，不进入 docs/）
  -> AI/产品/PM 审查（可选 R-xxx）
  -> 产品/PM 确认接受
  -> consensus-doc 保存唯一 accepted 当前基线
```

硬边界：

- 适配器只读，不写回 Figma/飞书/其他平台。
- token 只从环境变量读取，不写入仓库、不打印；staging 目录只是候选，未经确认不得覆盖 `docs/prd/`、`docs/prototype/` 或 `docs/spec/inputs/<slug>.json`。
- 适配器输出不替代共识；仍然走 `R-xxx → U-xxx → 正式 Q-item` 和 Gate A。
- 拉取失败/无权限/无 token/无 adapter 时直接回退：产品导出关键页面或截图，或只记录链接 + 当前基线哈希与来源。

## 链接刷新 / 差异检测

`scripts/intake-source.py` 只检测差异，不覆盖基线：

```bash
# 查看当前输入基线、来源与 adapter 可用性（只读，不联网）
python3 scripts/intake-source.py status --repo .

# 用产品新导出的 PRD/原型比较当前 accepted 基线
python3 scripts/intake-source.py refresh --repo . --slug m1 \
  --prd-file /tmp/new-prd.md --prototype-dir /tmp/new-prototype

# Figma 来源且配置 token 时自动只读刷新并比较 fingerprint
python3 scripts/intake-source.py refresh --repo . --slug m1 --fetch-source
# 飞书/墨刀/其他平台通过 command adapter 只读刷新并比较 fingerprint
python3 scripts/intake-source.py refresh --repo . --slug m1 \
  --adapter-command "python3 /path/to/adapter.py"

# 把 fetch manifest 的 source_fingerprint 记录回已有 accepted inputs 元数据（默认 dry-run；不改基线文件内容）
python3 scripts/intake-source.py record-fingerprint --repo . --slug m1 \
  --manifest /tmp/order-prd-staging/manifest.json --confirm

# CI/自动化可用退出码 2 表示检测到变化（默认 exit 0 + JSON，不写文件）
python3 scripts/intake-source.py refresh --repo . --slug m1 --prd-file /tmp/new-prd.md --fail-on-change
```

输出 `action`：

- `none`：候选/来源与当前 accepted 基线一致；
- `review_and_accept`：有变化且尚无共识基线，需审查/确认后更新当前基线；
- `change_propagation`：有变化且已有共识基线，禁止静默覆盖，按 `phper666-teamflow-change-propagation` 走变更摘要、影响清单、共识升版和下游同步；
- `provide_candidate_or_adapter`：未提供候选文件或 adapter，无法判断变化。

说明：如果输入元数据没有 `source_fingerprint`，自动来源刷新只能报告未知（不会猜测变化）；接受基线时记录 adapter 返回的 `source_fingerprint` 后，后续 `--fetch-source`/command adapter 刷新可比较。

## UI 规范提取辅助

```bash
# 从已接受原型基线或指定原型目录生成 UI 规范建议（只输出建议，不覆盖 UI规范.md）
python3 scripts/ui-spec-extract.py propose --repo . --slug m1 --out /tmp/m1-ui-spec-proposal.md
python3 scripts/ui-spec-extract.py propose --prototype-dir docs/prototype/2026-12-25-m1-prototype
```

- 只会从 CSS/HTML/JSX/Vue/SVG 和 design-tokens JSON 提取配色/字体/字号/圆角/间距/组件线索；纯图片或截图只给人工核对提示。
- 明确拒绝把建议直接写入 `docs/ui/UI规范.md`；必须由产品/设计/技术评审确认后，再由 `consensus-doc`/`tech-design` 更新 UI 规范并写版本记录（绑定共识版本）。

## 相关文件

- Figma 只读适配器：[figma.md](figma.md)
- 通用 command adapter 契约：[command.md](command.md)
- 内置文档转换器（PDF/Word/PPT）：[documents.md](documents.md)
- UI 截图 OCR/精确取色/组件识别：[ui-vision.md](ui-vision.md)
- 通用 command adapter 可运行示例：`command-example.py`
- 旧项目输入元数据回填草稿：`scripts/intake-backfill.py plan/apply --confirm`
- Intake SOP：`core/skills/phper666-teamflow-consensus-doc/references/需求输入接入.md`
