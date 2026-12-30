---
description: 查看工作流当前阶段与需求标识（slug）：不传参数列出所有业务/在制需求的需求标识列、状态/阻塞/下一步（供 /workflow-resume 复制）；只读，并给出未绑定时的 join 接入方式
---
用户通过 `/workflow-status` 或自然语言「当前流程到哪个阶段了 / 我现在做到哪 / 接手继续 / 查看所有需求进度」触发。参数：`$ARGUMENTS`（可选：业务标识 / 需求标识（slug）；不传则列出全部在制需求）

本命令**只读**：不修改文件、不执行 join/setup、不 commit/push；只汇报阶段与下一步动作。

1. 若尚未加载 `phper666-teamflow-project-overview`，先加载它（按「先概览后详情」读文档）；定位文档仓：
   - 当前目录或父目录含 `workflow.config.json` 或 `docs/spec/团队配置.md` → 文档仓；
   - 当前是代码仓时用 `.workflow/local-docs.json` 或 `layout_setup.py where` 找文档仓；
   - 找不到文档仓或存在多个候选时用提问工具问用户，不猜。
2. 运行确定性阶段汇总脚本（只读）：
   ```bash
   python3 <ai-workflow-skills>/scripts/workflow_status.py --repo <docs-repo> \
     [--business <业务标识/别名>] [--slug <需求标识>] [--json]
   ```
   - 不传 `--business` → 多业务文档仓列出全部业务；不传 `--slug`（需求标识）→ 列出全部在制需求（来自 `docs/spec/inputs/*.json` + `共识-*.md`）；
   - 脚本输出每个需求的 `stage`（阶段）、`blockers`（阻塞：P0 Q-item/共识未发布/契约/Design 未冻结/缺 QA 等）、`next`（下一步建议）与证据路径；按需求标识排序。
3. 查看本机接入/代码现场（只读）：
   - 若当前目录或用户给的是代码仓：读 `.workflow/local-docs.json` 是否存在、`git branch --show-current`、`git status --short`、`git worktree list`；必要时跑 `layout_setup.py status --repo <代码仓或文档仓>`；
   - 若文档仓有 `.workflow/local-repos.json`，确认本机各角色绑定；
   - **未绑定/新机器**：不要重跑 `workflow-setup`；给出可直接执行的 `/workflow-join <文档仓目录> <后端|前端> <代码仓目录或 remote URL>`（或 `layout_setup.py join ...`）以及 B 平台未装时 `bash install.sh --platform <平台>` 的提示。
4. 汇报（中文简洁）：
   - **本机接入状态**：文档仓/业务、代码仓绑定是否存在、当前分支/worktree/未提交改动；未绑定给出下一步 join 命令；
   - **全部在制需求表**（不传需求标识时全部列出，不改写/不漏需求）：业务 | 模块 | 需求标识（slug） | 标题 | 当前阶段 | 阻塞 | 下一步；业务列写 `business_id`（单项目为 `default`，并标注仓库名 `display_name`；多业务按 `workflow.config.json` 各业务分节）；无在制需求时直说「无在制需求」并列出文档仓/业务，不要用占位行把业务写成 `—`；
   - **怎么直接继续**：对每个需求（或用户指定的需求标识）给出可复制的下一步触发语（如「继续 <需求标识> 的实现：先读 docs/records/...、Design、契约、QA」）；若用户明确说现在执行某需求的下一阶段，再按对应 skill（consensus-doc/consensus-scan/story-to-contract/tech-design/implement-discipline）继续，不要在本命令里自动改文件；
   - 若某需求只有 inputs/无共识，标明「需求输入/待建共识」；不要因为无法确定而编造阶段或文档。
5. 脚本报错（如 `BUSINESS_REQUIRED`/配置缺失）按错误提示向用户要文档仓/业务标识，不猜。
