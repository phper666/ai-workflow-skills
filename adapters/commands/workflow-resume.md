---
description: 一键接手需求（按需求标识（slug）/ticket 定位，读取当前阶段/产物/record/工单/分支现场，生成接手摘要并进入下一阶段；不知道需求标识时直接不带参数运行，本命令会列出所有需求标识供选择）
---
用户通过 `/workflow-resume <需求标识>` 或自然语言「接手 <需求标识> / 继续 <需求标识> / resume」触发。参数：`$ARGUMENTS`（需求标识（slug）必填；也可给 ticket key/模块/标题让 AI 从需求列表匹配；未给时列出全部需求让用户选）

本命令负责定位现场与生成接手摘要；**未确认前不改文件/不 commit/push/不切分支**。仅当 `$ARGUMENTS` 明确含「直接继续/继续执行/立刻接手」时才进入下一阶段执行。

1. 若尚未加载 `phper666-teamflow-project-overview`，先加载它；定位文档仓与业务：
   - 当前目录或父目录含 `workflow.config.json` 或 `docs/spec/团队配置.md` → 文档仓；
   - 当前是代码仓时用 `.workflow/local-docs.json` 或 `layout_setup.py where` 找；找不到/多业务歧义用提问工具问，不猜。
2. 解析需求标识（`slug`，先看需求列表，不猜）：
   ```bash
   python3 <ai-workflow-skills>/scripts/workflow_status.py --repo <docs-repo> --json
   ```
   - 列表来自 `docs/spec/inputs/*.json` + `docs/spec/共识-*.md`；每项含业务/模块/需求标识（`slug`）/标题/阶段/阻塞/下一步；
   - 未给需求标识：把全部需求标识（`slug`）列表展示给用户选择（不替用户选）；
   - 给的是 ticket key/模块/标题：在列表或 `inputs/<slug>.json` 的 `ticket` 映射中匹配；多个候选/多业务同名需求标识时列候选问用户；找不到时列可用需求标识，提示先 `/workflow-status` 或补 `docs/spec/inputs/<slug>.json`。
   - `slug` 即**需求标识**（不是 ticket key/分支名）：来源是 `docs/spec/inputs/<slug>.json` 文件名/`slug` 字段、`docs/spec/共识-<模块>-<slug>.md` 文件名或 `/workflow-status` 输出的「需求标识」列。
3. 获取该需求详情并只读该需求产物（不扫全仓）：
   ```bash
   python3 <ai-workflow-skills>/scripts/workflow_status.py --repo <docs-repo> --business <业务> --slug <slug> --json
   ```
   结合输出读取：`docs/spec/inputs/<slug>.json`、ticket 映射或本地 ticket、`docs/records/<id>-record.md`（实现/核验记录）、Design、契约/OpenAPI、QA 矩阵、相关 Q-item、`git status`/`git log`/当前分支/worktree；仅读该需求相关文件，禁止全量扫 `docs/`。
4. 检查本机接入/代码现场（只读）：
   - 当前目录或对应代码仓：`.workflow/local-docs.json`、`git branch --show-current`、`git status --short`、`git worktree list`；必要时 `layout_setup.py status --repo <代码仓或文档仓>`；
   - 未绑定/新机器：给出 `/workflow-join <文档仓目录> <后端|前端> <代码仓目录或 remote URL>`（不重跑 workflow-setup）；平台未装时提示 `bash install.sh --platform <平台>`；未绑定时仍可读文档阶段，但不得声称能改代码。
5. 生成**接手摘要**（中文简洁，全部基于实际产物，不编造）：
   - 业务 / 模块 / 需求标识（slug）/ 标题 / ticket key / 当前分支或 worktree；
   - 当前阶段（脚本 stage + 判定依据：产物/状态）；
   - 已完成（有证据的产物、commit、测试结果）；
   - 未完成与阻塞（P0 Q-item、共识未发布、契约/Design 未 frozen、缺 QA、未提交改动、失败测试、本机未绑定等）；
   - 下一步动作（对应 skill/命令/可直接复制的触发语）；
   - 需要用户确认的决策/风险。
6. 继续执行：
   - 用户已明确要求继续且无关键阻塞 → 加载下一阶段对应 skill（`phper666-teamflow-consensus-doc` / `consensus-scan` / `story-to-contract` / `tech-design` / `implement-discipline`）按其流程继续；
   - 否则只输出接手摘要，问用户「按下一步继续吗？」；
   - 不跳过 frozen/评审门禁，不自动 commit/push/发版/关单，不自动改父状态。
7. 汇报摘要与下一步；若用户问需求标识来源，按第 2 步说明（先 `/workflow-status` 看列表的「需求标识」列 / `inputs/<slug>.json` / `共识-<模块>-<slug>.md`）。
