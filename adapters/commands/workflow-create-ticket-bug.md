---
description: 创建 Bug ticket（读取团队载体配置，收集发现环境/基线/复现/期望实际/证据，预览→确认→在 PM 载体或 local-file 创建）
---
用户通过 `/workflow-create-ticket-bug` 或自然语言「提个 bug / 创建 bug ticket」触发。参数：`$ARGUMENTS`

本命令只创建 Bug ticket，不自动修复/指派/发版/关单；创建后由 `phper666-teamflow-bugfix` 流程修复。

1. 加载 `phper666-teamflow-bugfix`（读取其目标环境/发布基线约定）与 `phper666-teamflow-story-to-contract` 的载体适配说明（`adapters/carrier/README.md`、目标平台 adapter）。
2. 定位文档仓与业务：
   - 当前目录或父目录含 `workflow.config.json`/`docs/spec/团队配置.md` → 文档仓；当前是代码仓时用 `.workflow/local-docs.json` 或 `layout_setup.py where` 找；找不到/多业务歧义时用提问工具问，不猜。
   - 读 `docs/spec/团队配置.md` 的 `platform`、`ticket 载体`、可选 `## 发布环境`（目标环境列表/发布引用/验证方）；读成员目录/roles 仅用于负责人候选，不自动指派。
3. 从 `$ARGUMENTS` 解析以下字段；缺失关键项逐项用提问工具问（一次只问缺的，不猜）：
   - 标题（一句话，≤50 字）
   - 模块、需求标识（slug；独立线上 bug 可无；有则填）、父/关联 Story（`--parent-story <STORY-KEY 或 URL>`，可选；有需求标识时可先读 `docs/spec/inputs/<slug>.json` 的 `ticket` 映射向用户展示建议并确认，不猜）
   - **发现/目标环境**（从配置或用户输入；未给必须问）
   - **该环境发布基线 tag/commit**（或构建号；未给必须问/按环境查）
   - 复现步骤（最小复现命令/操作）
   - 期望结果 / 实际结果
   - 证据（日志/截图/请求 ID 的路径或链接；至少一项）
   - 影响范围、优先级（可选；未给写「待确认」）
   - 负责人/角色（可选；未指定保持未指派）
4. 整理 Bug ticket 草稿（类型 Bug、状态默认载体初始待办、上述全部字段、父/关联、`Refs` 关联说明），展示目标载体与将执行操作，要求用户明确确认（如回复 `y`）后才创建。
5. 创建：
   - **local-file**：使用确定性脚本（先不带 `--confirm` 预览，用户确认后加 `--confirm`）：
     ```bash
     python3 <ai-workflow-skills>/scripts/ticket_create.py create --repo <docs-repo> \
       [--business <id|alias>] --type Bug --module <模块> [--slug <需求标识|—>] \
       --title "<标题>" --environment "<发现/目标环境>" --baseline "<发布基线tag/commit>" \
       --repro "<复现步骤>" --expected "<期望结果>" --actual "<实际结果>" \
       --evidence "<日志/截图路径或链接>" [--impact "<影响范围>"] \
       [--parent-story <STORY-KEY 或 URL>] [--priority <优先级>] [--assignee <成员id>] [--confirm]
     ```
     脚本强制校验 Bug 必填字段（environment/baseline/repro/expected/actual/evidence）、自动生成不重复编号（`T-<business>-NNN`）、写 `<docs_root>/<ticket 载体 id>/<KEY>.md`（含发现环境/基线/复现/期望实际/证据/影响范围/父 ticket）并回读；不覆盖已有文件。不要在命令里手工拼文件。
   - **外部 PM 载体**：按目标平台 carrier adapter 的 `createItem` 语义创建（type=Bug 映射平台类型，title/description 含环境/基线/复现/期望实际/证据/影响范围/关联 Story）；**Bug 保持 Bug 类型**：Jira 不因 parent 改 Sub-task，TAPD `tapd_create_bug` 无 parent，飞书任务清单无 Story 层级 → 将 `关联 Story: <key/url>` 写入 description/自定义字段并在汇报说明；如 adapter 支持 Bug 关联父 Story 则传 parent；不得静默丢弃。创建前用 `listItems`/搜索防重复；创建后回读 key/URL；失败输出载荷/错误，不盲重试。
6. 若用户要求指派：创建后用 `scripts/bug_assign.py propose`（有需求标识（slug）用 slug；独立 bug 用团队 roles 候选）给候选，**等待 QA/负责人确认** 后再按 `bug_assign.py assign --confirm` 指派（local-file 改文件；外部载体输出 adapter 载荷由平台 adapter 执行）。不要自动拍板/改父状态/关单。
7. 汇报 ticket key/URL/路径、已填/待确认字段、指派状态（如已确认）；不自动 commit/push/发版。
