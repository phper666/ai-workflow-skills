---
description: 创建需求产品 ticket（Story）并拆 BE/FE/QA 子任务（按 Ticket AI SOP 预览→确认→创建→回读；支持 local-file 与外部 PM 载体）
---
用户通过 `/workflow-create-ticket-story` 或自然语言「创建需求 ticket / 拆单 / 创建子任务」触发。参数：`$ARGUMENTS`

按 `phper666-teamflow-story-to-contract` 的 Ticket AI SOP（`references/ticket-ai-sop.md`）执行。本命令只做需求产品 ticket + 子任务创建，不自动 commit/push/关单/改父状态。

1. 若尚未加载 `phper666-teamflow-story-to-contract`，先加载它并读取其 `references/ticket-ai-sop.md` 与当前团队载体适配说明。
2. 定位文档仓与业务：
   - 当前目录或父目录含 `workflow.config.json` 或 `docs/spec/团队配置.md` → 作为文档仓；
   - 当前是代码仓时，用 `.workflow/local-docs.json` 或 `layout_setup.py where` 找文档仓；找不到或匹配多业务时用提问工具问用户，不猜。
3. 读 `docs/spec/团队配置.md` 的项目载体（platform、ticket 载体、`ticket_automation` 策略）和 `docs/spec/inputs/<slug>.json`；从 `$ARGUMENTS` 解析 `module`、`slug`、`title`、`priority`、PRD/共识/Design/契约/QA 链接；缺失关键项（`module`、`slug`）逐项用提问工具问，不猜。
   - 若 Design 未 frozen、契约未冻结、存在未关闭 P0：按 SOP 提示门禁状态/标注受阻，不静默绕过；用户明确要求创建时按 SOP 创建受阻任务并列出未决项。
4. 先预览（不创建）：
   ```bash
   python3 <ai-workflow-skills>/scripts/ticket_ai.py plan --repo <docs-repo> \
     --business <id|alias> --module <module> --slug <slug> \
     [--title ...] [--prd ...] [--consensus ...] [--design ...] [--contract ...] [--qa ...] \
     [--priority ...] [--parent-story <已有父 Story key>] [--adapter-command <command>]
   ```
   `--parent-story`（等价 `--parent`）：省略 → 创建新的产品 Story；传入已有产品 Story key → 不新建 Story，只在该 Story 下拆 BE/FE/QA 子任务。
   展示：将创建/复用的产品 ticket（Story）、BE/FE/QA 子任务、负责人候选、`requires_confirmation`、`ticket_automation` 策略、外部载体是否已接 adapter。
5. 等用户明确确认（如回复 `y`/确认）后再执行 `apply`：
   ```bash
   python3 <ai-workflow-skills>/scripts/ticket_ai.py apply --repo <docs-repo> \
     --business <id|alias> --module <module> --slug <slug> [同上参数] --confirm
   ```
   - 策略为 `confirm` 时必须带 `--confirm`；外部载体按需要加 `--adapter-command`；local-file 直接落盘并回读；创建后应写入/更新 `inputs/<slug>.json` 的 `ticket` 映射。
   - 失败输出原因，不换标题盲重试；禁止自动关单/改父状态。
6. 中文汇报创建/复用的 ticket key/URL/路径、子任务列表、未决项/风险；不自动 commit/push。
