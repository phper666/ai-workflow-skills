# Changelog

## v1.14.1 — 2026-12-30（命令文档审计：统一「需求标识（slug）」表述 + 平台文档同步）

- 命令源/`docs/自定义命令.md` 用户面统一用「需求标识（slug）」替代裸 `slug`（对应实现仍用 `--slug` CLI 参数），明确 slug 即需求标识及来源
- `adapters/platform/README.md`/`opencode.md` 更新为当前全部 7 个 `workflow-*` 命令（而非只提 `/workflow-join`）；新增回归测试断言所有命令源均有 frontmatter `description`、命名符合 `workflow-[a-z0-9-]+`、文档有清单/用法章节

## v1.14.0 — 2026-12-30（`/workflow-resume` 一键接手命令 + slug 来源说明）

- 新增 `/workflow-resume <slug>` 命令：定位文档仓/需求列表 → 按 slug（未给则列全部 slug 供选择）读取 inputs/ticket/record/Design/契约/QA/Q-item/git 现场 → 输出接手摘要并可在明确要求“直接继续”时进入下一阶段；只读接手不改文件/不自动 commit/push；未绑定给出 `/workflow-join` 提示
- 文档同步：`docs/自定义命令.md` 补 `/workflow-resume` 用法与 `/workflow-status` 参数来源（slug 来自 `inputs/<slug>.json` / `共识-<模块>-<slug>.md` / status 表格 `需求标识` 列；不传参数列出当前文档仓所有业务/需求）；README/platform-support/快速上手/配置说明更新命令列表

## v1.13.0 — 2026-12-30（`/workflow-status` 多需求阶段查看 + join remote-only 幂等）

- **`/workflow-status` 命令**：新增 `scripts/workflow_status.py`（只读）：扫描文档仓全部 `inputs/*.json` + 共识/契约/Design/QA/records/Q-item/ticket，多业务/多需求列出当前阶段、阻塞（P0 Q-item/共识未发布/契约或 Design 未冻结/缺 QA）与下一步建议；未绑定本机时提示 `/workflow-join` 不重跑 setup；配置说明/自定义命令/README/平台支持/快速上手同步
- **join 幂等边界**：`layout_setup.py join` 的 `--remote` 默认 clone 目标已存在且是 git 仓时自动复用本机目录，不再重复 clone/报 `CLONE_FAILED`；`workflow-join` 命令补充幂等与 `CLONE_CONFIRMATION_REQUIRED`/`REMOTE_MISMATCH` 自动判断说明
- **测试**：新增 `tests/test_workflow_status.py`、扩展 `test_layout_setup` join 幂等与 `test_install` 命令安装断言

## v1.12.0 — 2026-12-30（ticket/Q-item 父 Story 关联补全）

- **命令父 Story 支持**：`/workflow-create-ticket-story` 支持 `--parent-story`（等价 `ticket_ai.py --parent`：传已有 Story 只拆子任务、不传新建 Story）；`/workflow-create-ticket-task`（Subtask 必填父 Story）、`/workflow-create-ticket-bug`、`/workflow-create-qitem` 均支持 `--parent-story <STORY-KEY|URL>`，可按 `docs/spec/inputs/<slug>.json` 的 `ticket` 映射建议并由用户确认
- **local-file 脚本**：`scripts/ticket_create.py` 支持 `--parent-story`（向后兼容 `--parent`；Subtask 缺父 Story 拒绝）并写入 `父 ticket` 字段；`qitem_local.py create` 支持 `--parent-story` 并写入 `- 关联 Story`；`core/templates/q-item.md` 升 v1.2 增 `related_story`
- **载体映射**：Jira Sub-task/q-item 子任务传 parent 挂父 Story；TAPD Story 子需求 `parent_id`；Bug 保持 Bug 类型、飞书任务清单/TAPD Bug 等不支持 parent 的载体将 `关联 Story: <key/url>` 写入描述/自定义字段/回写位置，不静默丢弃；同步 `adapters/carrier/*` 与 `docs/自定义命令.md`（含「Story 不在 workflow-setup 初始化流程创建」说明）

## v1.11.0 — 2026-12-30（文档/场景图一致性审查：模板 v36 + 通用 hotfix/命令口径同步）

- **全局模板 v36**：路由与流程行补充通用 hotfix（`references/hotfix-flow.md`、`hotfix/<base_tag>-hotfix.<X>`）及 `patch.x/hotfix.X` 口径；同步测试与文档页脚
- **场景图**：`docs/ai-workflow-scenarios.svg`/`.html` 更新安装命令、BUG 支线（项目定制/通用 hotfix/签名 tag/`ticket_create` 支持）与支持流程入口；重绘 PNG
- **文档同步**：README、配置说明、Skill 规格、角色使用手册、`BUG修复流程.md`、`需求开发流程.md`、`多版本策略.md`、`git-pr/SKILL.md`、`ai-team-workflow.html` 同步通用 hotfix 链式分支、项目定制流程/模板 seed、4 个新命令与 `ticket_create.py`/`qitem_local.py` 口径

## v1.10.0 — 2026-12-30（流程路由修正 + 通用 hotfix 流程 + 多平台命令 + 项目定制）

- **全局模板 v35**：发布环境 bug 一律走 bugfix，轻量通道仅非发布环境；硬条件命中非发布环境走全流程、发布环境走 bugfix 高风险升级；前后端开发规范模板与流程文档去掉 staging 硬编码（目标环境发布基线）
- **ticket 校验**：`commit_ticket_check.py` 对非需求分支（main 等）与无 inputs 映射的 fix/hotfix 分支跳过强校验；`docs/ci-ticket-check.example.yml` 加 `--branch` 适配 detached HEAD
- **通用 hotfix 流程**：新增 `bugfix/references/hotfix-flow.md`（团队可配置项、Ticket 输入、AI+人工流程图、通用性边界、项目内定制）；默认一 ticket 一 hotfix 链式递增 `<base_tag>-hotfix.<X>`；`patch_version.py` 新增 `--style hotfix` 与 `--signed`/`--tag-message`；AI 可在显式确认后打/推签名 tag
- **项目定制**：`workflow-setup` / `layout_setup.py apply` 自动 seed `docs/spec/flows/bugfix.md`（`core/templates/bugfix-flow.md`，已存在不覆盖；`template_sync.py` 跟踪漂移不覆盖定制）；`docs/spec/团队配置.md` 可选 `## 发布环境` / `## Hotfix 流程` 覆盖通用默认
- **多平台命令**：新增 `/workflow-create-ticket-story`、`/workflow-create-ticket-task`、`/workflow-create-ticket-bug`、`/workflow-create-qitem`（16 平台原生安装，其余自然语言触发）；新增 `scripts/ticket_create.py` 支持 local-file Task/Subtask/Bug 确定性创建（预览/确认/回读）；`install_commands.py` 纯 Markdown 标题按 description 渲染；新增 `docs/自定义命令.md`
- **场景图与文档**：`docs/ai-workflow-scenarios.svg`/`.html` 措辞与路由口径同步，PNG 预览重绘；配置说明/Skill 规格/角色手册/分享稿/快速上手同步

## v1.9.0 — 2026-12-29（ticket 身份 + commit/PR Refs 强校验 + ticket hooks 可选安装）

- **ticket 身份与 inputs 映射**：新增 `scripts/ticket_identity.py` 统一全平台 canonical ref / short_id / url；`ticket_ai apply` 将产品 ticket 映射写入 `docs/spec/inputs/<slug>.json` 的 `ticket` 字段；`workflow_config.py` 校验可选 `ticket` 字段；载体 adapter 接口同步字段契约
- **commit/PR ticket 关联强校验**：新增 `scripts/commit_ticket_check.py`、`commit-ticket-check.sh`、`install_ticket_hooks.py` 与 `docs/ci-ticket-check.example.yml`；commit/PR 必须写可点击 `Refs:` URL（local-file 用 `canonical_ref`）；产品 ticket 禁止 `Closes/Fixes/Resolves`（合并后验收才 Done）；`git-commit` / `git-pr` / `bugfix` / 全局模板同步规则
- **ticket hooks 安装可选**：`layout_setup.py apply/join` 新增 `--install-ticket-hooks`，用户明确同意才在文档仓与本地代码仓安装 commit-msg + pre-commit hooks；已有第三方 hooks 不覆盖只警告（`TICKET_HOOKS_INSTALL_FAILED`）；未装 hooks 时 CI/PR 门禁仍按示例 YAML 校验
- **实现纪律**：CQ/CR 质量文件必须全文读取（禁止 `head`/`grep` 只读片段后声称已读），记录实际读到的编号范围；多仓先按 `.workflow/local-docs.json` 的 `docs_root` 或 `layout_setup.py where` 解析 docs 仓路径
- **eval 基线**：git-commit 场景增加 Refs 断言，live 场景结果更新（37/37 场景、327/327 checks）；consistency 测试同步覆盖 CI YAML 文档资产

## v1.8.1 — 2026-12-29（workflow-setup：即便本机已有代码仓也必须逐仓确认 git 地址；共享配置禁写空 remote）

- **必须询问代码仓 git 地址**：布局 A/B 下无论本机是否已有 BE/FE 仓库目录，都必须逐仓向用户确认 git 地址（remote URL）；本机仓可只读 `git remote get-url origin` 展示后让用户确认，不得从历史/配置/目录名猜测；用户明确无远程才记 N/A 并提示多机限制
- **`layout_setup.py` 修复**：`plan` 新增 `missing_remotes` 与 `REMOTE_URL_MISSING` 警告；已给出本机路径但缺 remote 时共享 `团队配置.md` 写 `N/A（未提供 git 地址…）`，不再写空 `remote: ""`；`workflow.config.json` 仍只回填真实 remote
- **同类问题排查补齐**：① `layout_setup.py` 文档仓 remote 未传 `--docs-remote` 时读取本机 docs 仓 `origin` 回填 `docs_repo_remote`，读不到则告警 `DOCS_REMOTE_MISSING`（plan/verify 均提示）；② `verify` 对「本机仓已有但未登记 remote」给出警告；③ `join` 在共享 N/A 且本机仓无 `origin` 时不再静默：输出 `remote_missing: true` + `REMOTE_URL_MISSING` 警告，支持 `join --local <dir> --remote <url>` 只补共享 remote 不 clone，并校验给定 remote 与本机 origin 不一致（`REMOTE_MISMATCH`）；④ `workflow_config.py validate` 对团队配置 `N/A` 或空 remote 输出 `MISSING_REPO_REMOTE` warning；⑤ 配置说明 / code-conventions-SOP / SKILL 同步「已有本地仓也必须确认 remote、不得留空」；新增 `test_join_warns_missing_remote_and_backfills_from_given_remote`；`test_layout_setup` 18 tests OK、关联回归 42 tests OK

## v1.8.0 — 2026-12-28（新增 phper666-git-resolve-conflicts；模板 v34）

- 新增 `phper666-git-resolve-conflicts`：merge/rebase/cherry-pick/revert 冲突解决（识别操作与现场 → 读 base/ours/theirs 与提交意图 → 机械/语义冲突分类 → 验证 → 按操作类型完成 commit / --continue；不默认 `--abort`，不盲目选边）
- 全局模板升级 v34：常见路由与 git 工具优先级补充冲突解决 skill；`git-pr` / `git-worktree` / `bugfix` / `git-rollback` 衔接引用
- 仓库 skill 清单 14 → 15（10 teamflow + 5 git），安装器/README/规格文档同步

## v1.7.1 — 2026-12-28（模板 v33：品味规则加严 + 记录命名修正）

- 全局模板 `AGENTS.global.md` 升级 v33：「品味与设计决策」触发改为有未规定真实取舍即触发；最终回复必须在收尾三分区之前单列 `**品味/设计决策**` 小节；实现记录改为引用 `docs/records/*-record.md`（沿用既有 id/slug 命名，不硬编码 `<id>`，不另建文件）
- 真实场景 A/B 验证：v31 旧措辞 0/2 触发；加严后同场景 1/1 输出 3 条决策且机械任务 0 误报

## v1.7.0 — 2026-12-28（schema v2 破坏性升级：成员目录 + 需求级负责人 + workstreams/cross_team + 团队配置 roles id 列表）

- **BREAKING：顶层成员目录** `团队成员目录.json`（文档仓根，全业务共用）：成员 `id/name/team/capabilities/accounts{platform}/status`；多平台账号并存；`workflow.config.json` 支持 `members` 指针；`workflow_config.py validate` 校验成员引用/能力/平台账号（`MISSING_PLATFORM_ACCOUNT` warning）与全量 inputs；`impact --member <id>` 只读列出团队配置/owners/lead/workstreams/cross_team/ticket 全部引用（离职人工替换，不自动顶替）
- **BREAKING：`团队配置.md` 的 `roles` 改为成员 id 列表**（`pm: [zhangsan]` 等）；**不兼容旧 `{name,account}` 写法**（报 `LEGACY_TEAM_CONFIG`）；删除 primary/backup/责任分工旧模型
- **BREAKING：`inputs/<slug>.json` schema 2**（旧 schema 1 报 `INTAKE_SCHEMA`）：必填 `owners`（pm/be/fe/qa → 成员 id 或数组）；PM=PRD 作者/`accepted_by`；BE/FE/QA 由 AI 提议候选、用户确认；同角色多人须 `lead`（owners 内）+ `workstreams`（`{id,name,scope,owners}` 覆盖每位 owner）；`cross_team`（`business?/sub_slug/role/contact/our_contact/scope/depends_on?/ticket?`；`backup_contact` 已移除报 `LEGACY_FIELD`）；`parent{ business?, slug }`；`baseline.prd` 支持 `kind: shared` + `business` + `sections`（一份 PRD 按章节切片，不复制）；校验 `validate-intake.sh` 改为 schema 2 并复用 `workflow_config.validate_input_data` + 基线文件/哈希/重复基线（正则精确匹配 slug）
- **ticket_ai 拆票与分派**：读 `inputs` 的 owners/workstreams；产品票（PM）+ 按 `workstream × 角色 × owner` 各 1 张子任务（无 workstream 按 `角色 × owner`，无 owner 角色不建票）；本地票/远端 fields 带 `workstream/team/assigneeMemberId/负责人ID/labels member:<id>,workstream:<ws>`；平台账号按 `accounts[platform]` 解析，缺账号阻断、离职成员阻断；`apply --sync-assignees [--confirm]` 只同步未完成票负责人（Done/Closed 保留历史，多候选标 `skipped_ambiguous`）；`--title` 仅创建/预览时必填
- **BUG 归属与指派脚本**：新增 `scripts/bug_assign.py`（`bug-assign.sh`）：`propose` 按需求 owners/workstreams 或团队 roles 名册给候选（`requires_confirmation=true`，不自动指派）；`assign` 校验 active/账号（`MEMBER_LEFT`/`MISSING_PLATFORM_ACCOUNT`），local-file 预览→`--confirm` 改工单回读，外部载体预览返回含平台账号的 adapter 载荷、确认返回 `ASSIGN_ADAPTER_REQUIRED`
- **变更传播**：`ref_scan.py parse_team_roles` 适配新 roles id 列表 + 成员目录姓名解析
- **SOP/模板/文档**：`input-metadata-template.json` schema 2；`需求输入接入.md` 新增 §3.5（成员目录/owners/lead/workstreams/跨团队 A+B/共享 PRD 切片/同模块迭代规则）；`consensus-doc` Phase 0 负责人确认；`ticket-ai-sop.md` 新增 §2.5 拆票与分派/sync/离职；`design-review-template.md` §0 设计负责人/协作设计/设计分工表/协作约定；`bugfix` 新增 BUG 归属与指派（QA 提单→AI 预判候选→确认→按账号 assign）；`workflow-setup` Phase 5 成员目录与 roles id 列表；配置说明新增「团队成员目录与需求负责人」章；全局模板 `AGENTS.global.md` 升级 v32（新增 schema v2 小节）
- **测试**：更新 `test_workflow_business_ticket` / `test_intake` / `test_ref_scan` 为新 schema；新增 `tests/test_schema_v2_acceptance.py` 真实场景验收（多平台账号解析、同角色多人 workstreams 拆票、换人 sync 只改未完成、跨团队 A+B、共享 PRD 切片、离职影响清单、旧格式拒绝、Bug 归属候选、闭环 local-file 多角色/多业务）
- **开发规范模板措辞**：头部保留规范文件名 `backend/frontend-development-conventions.md` 与「不要复制到 docs 仓」约束（修正模板头部压缩后的测试漂移）；`workflow-setup` 示例账号键改为平台中立占位（不出现具体平台 token）
- 说明：`project-docs` 与业务代码仓本轮不提交（由用户回滚后按新 schema 重跑接入流程）

## v1.6.4 — 2026-12-27（workflow-setup：提问规范强制 + 禁止猜 remote / 候选仓确认 + 题干只写已验证事实）

- **首次接入必须逐项提问**：布局/载体/评审机制/合并模式/worktree/工具检查逐项问，不得用模板默认、示例或“沿用上次选择”自动填完直接跑；重跑已接入且用户说沿用才可跳过
- **提问规范**：选项用中文含义命名（不暴露 A/B/C、`full` 等内部代号为主标题）；说明写进 label（`中文选项名 —— 一句话作用/结果`）；候选全集写全，单题上限 4 项时其余候选名写进题干（写进题干不算省略）；题干只写已验证的事实，不得臆断技术栈/语言/框架
- **不猜 remote URL**：本机未检出且用户未给 remote 时直接问用户要本机目录或 remote URL；禁止从 git 历史/旧配置/目录名/账号猜测/拼接，禁止用 `git ls-remote` 反查（用户明确给出的 URL 可验证可达性）；不提供则该侧 N/A 跳过
- **候选仓必须确认**：AI 自己搜到的候选仓（`plan` 的 `detected: true` remote 匹配仓或同级目录自行发现的仓）必须展示路径与 remote 并等用户确认后 `apply`，不得静默初始化
- **不自动提交**：接入完成后只输出变更清单并询问是否提交，不自动 `git commit` / `git push`；检查是否已接入以当前工作树为准（空仓/回滚后按首次接入）
- **新电脑/新开发一键切入**：新增 `layout_setup.py join --repo <docs-repo> --role be|fe --local <dir> [--business <id>] [--force]`，并支持本机无代码仓时 `--remote <url> [--local <clone 目标目录>] [--confirm-clone]`：先返回 `CLONE_CONFIRMATION_REQUIRED`（展示 clone 目标），用户确认后再 clone；只写本机 `.workflow/local-repos.json` 与代码仓 `.workflow/local-docs.json`，不改共享文件/不重跑接入；校验给定 remote / 代码仓 `origin` 与共享登记 remote，不一致报 `REMOTE_MISMATCH` 默认拒绝（确认后 `--force`）；错误码 `NOT_ONBOARDED`/`LOCAL_OR_REMOTE_REQUIRED`/`LOCAL_NOT_FOUND`/`CLONE_FAILED`/`BUSINESS_REQUIRED`/`UNKNOWN_BUSINESS`；同步 SKILL、SOP、配置说明、快速上手；新增 4 组 join 测试
- **`.gitignore` 规范**：文档仓与代码仓统一受管段 `# team-workflow:gitignore:begin v6 … end`（`.workflow/`；本机 AI 工具/编辑器/IDE 目录 `.workbuddy/`、`.opencode/`、`.claude/`、`.cursor/`、`.codex/`、`.gemini/`、`.qwen/`、`.pi/`、`.agents/`、`.continue/`、`.aider*`、`.windsurf/`、`.factory/`、`.roo/`、`.crush/`、`.amp/`、`.cline/`、`.codebuddy/`、`.kiro/`、`.goose/`、`.openhands/`、`.zed/`、`.pochi/`、`.antigravity/`、`.command-code/`、`.vscode/`、`.idea/`；OS 杂项 `.DS_Store`、`Thumbs.db`，不覆盖原有内容；旧受管段自动升级；已有无标记 `.workflow/` 规则不重复写）；文档仓共享事实与生成索引（`docs/**`、`_index/`、`docs/lessons/INDEX.md`、`docs/spec/输入索引.md`）入库；代码仓 `docs/development/*-development-conventions.md`、`AGENTS.md` 指针入库；本机指针与原始证据 `.workflow/` 忽略（`.workflow/local-docs.json` 继续双写 `.git/info/exclude`）；配置说明新增「`.gitignore` 规范」；新增受管段测试
- **join 补 Phase 0.9 开发规范与指针**：`/workflow-join` 在绑定代码仓后自动执行 Phase 0.9（代码仓 `docs/development/{backend|frontend}-development-conventions.md` seed、已存在不覆盖）并写 `AGENTS.md` `team-workflow-docs-pointer`；若共享 `团队配置.md` / `workflow.config.json` 未登记该角色 remote（如 `N/A`）则补写 remote（仅 remote，不写本机路径，输出 `shared_config_updated`，不自动 commit/push）；新增测试 `test_join_seeds_conventions_and_backfills_missing_remote`
- **开发规范模板质量引用措辞**：`后端/前端开发规范模板`（version `2026.12.28`）明确 `代码质量标准.md` / `代码审查清单.md` / `UI规范.md` 的 `docs/...` 路径位于**文档仓内**（单项目根 `docs/...`，多业务 `<业务>/docs/...`），不在代码仓内，并补 remote URL 与本机 `where` 解析说明；头部说明压缩为 3 行
- **多人接入状态判定（`layout_setup.py status` + 共享 AGENTS 纪律）**：新增只读 `layout_setup.py status --repo <代码仓或文档仓>`（不写文件/不 clone/不 commit），分离 `remote_registered`（共享 remote 登记）、`worktree_onboarded`/`committed_onboarded`（工作区有接入产物 vs 已提交到 HEAD 全团队 pull 可见）、`local_bound`（本机已写 `.workflow/local-docs.json` 完成 join）；代码仓 `team-workflow-docs-pointer` 段补开发规范路径与 `status` 提示；SKILL / `setup.py` / SOP 明确共享 `AGENTS.md`「项目专属」禁止写「本机无代码仓」「BE/FE 暂未接入」等单机或易变状态，`join` 不回改共享 AGENTS 本机状态；新增测试 `test_status_separates_committed_worktree_and_local_binding`
- **命令命名约定**：所有自定义命令统一 `workflow-` 前缀；源文件单源 `adapters/commands/*.md`，安装器自动遍历渲染
- **WorkBuddy / CodeBuddy 命令支持**：WorkBuddy 桌面端自定义命令目录 `~/.workbuddy/commands/`（项目级 `.codebuddy/commands/`），`install_commands.py` 内置该目标、`install.sh` 检测到 `~/.workbuddy` 时自动安装/卸载；`codebuddy` manifest 增加 `commands_dir: ~/.codebuddy/commands`（原生 `/workflow-join`），原 13 个无命令平台降为 12 个
- **触发命令 `/workflow-join` 全平台适配**：命令单源 `adapters/commands/workflow-join.md`，`scripts/install_commands.py` 按 manifest `commands_dir` + `commands_format` 安装（markdown 软链 / 纯 Markdown / Continue prompt / Gemini TOML），`install.sh` 自动安装与卸载、不覆盖用户同名文件；16 个平台原生安装（opencode/claude-code/codebuddy/workbuddy/codex/qwen-code/pi/droid/roo-code/crush/amp/cursor/windsurf/cline/continue/gemini-cli，Codex 为 `/prompts:workflow-join`）；其余 12 平台通过全局 AGENTS 路由 + skill 描述用自然语言「加入团队研发流程」或 `/workflow-join` 文本触发；全局模板 `AGENTS.global.md` 升级 v30（新增 join 路由），`workflow-setup` SKILL 描述与「模式判定」补 join 子流程（不重跑接入）；缺文档仓/项目业务/角色/代码仓位置时逐项提问；同步 `adapters/platform/README.md`、`docs/platform-support.md`、`快速上手`、配置说明、README
- 同步 `docs/团队AI研发工作流-配置说明.md`（接入提问约定 + 候选仓确认/不猜 remote）；新增行为 eval 场景 `workflow-setup-ask-001`、`workflow-setup-missing-repo-001`（待 live 运行，已在 baseline waiver 登记）；README / `docs/快速上手.md` 版本 pin 暂保持 `v1.6.3`，打 tag `v1.6.4` 发布时再同步
- 全局模板 `AGENTS.global.md` 升级 v31（`通用编码纪律` 后新增「品味与设计决策」：非平凡实现当场记录提示词未规定的品味/设计决策及备选，有实现记录写 `docs/records/<id>-record.md`，最终回复列 ≤3 条；机械改动省略）

## v1.6.3 — 2026-12-27（workflow-setup：提问规范 + 多机/多产品路径可移植）

- **提问规范**：`phper666-teamflow-workflow-setup` 要求提问工具的每个选项带 ≤20 字 description（含义 + 代价/适用），完整列出全部选项，预设组合写清对应模式
- **共享文件去本机路径**：团队配置/`workflow.config.json`/代码仓指针只写 remote URL；本机路径改存 `.workflow/local-repos.json`（docs 仓，`.gitignore` 忽略）与 `.workflow/local-docs.json`（代码仓，`.git/info/exclude` 忽略）；新增 `layout_setup.py where --role be|fe|docs [--business/--project]` 统一解析（参数 > env `AIWF_<BUSINESS>_<ROLE>_REPO` > local store > 旧字段兼容）
- **自动发现**：`apply` 未传 `--be-local/--fe-local` 时按 `git remote get-url origin` 在同级目录匹配代码仓，命中则跳过 clone 流程
- **校验告警**：`workflow_config.py validate` 对共享配置中的本机路径给出非阻断 warning（`LOCAL_PATH_IN_CODE_REPOS` / `LOCAL_PATH_IN_TEAM_CONFIG`）
- **模板中立**：开发规范模板质量基线链接改用 `<docs-repo-remote-url>` 占位，不出现平台硬编码；文档同步 `docs/团队AI研发工作流-配置说明.md`
- 测试：新增两台/多机不同路径同共享文件、`where` 解析与 env 覆盖、按 remote 自动发现、validate warning 用例；`tests.test_layout_setup` + `test_development_conventions` + `test_d1_layout` 16 tests OK
- 版本 pin 同步 README / `docs/快速上手.md` → `v1.6.3`

## v1.6.2 — 2026-12-26（P2-2：扩展 live-model 行为场景 + 多轮触发复测）

- 行为 eval 新增 2 个真实 live-model 场景（夹具 `real-intake-suite` / `real-intake-refresh`）：
  - `real-intake-f-scanned-pdf-001`：真实扫描 PDF `coupon-scan.pdf`（无文本层）→ converter 自动 OCR → accepted 基线 + 共识，**8/8 PASS**
  - `real-intake-g-refresh-adapter-001`：已发布共识 + accepted 基线 + 本地导出目录更新 → `intake-source.py refresh` + `command-example.py` 只读检测变化并汇报 `change_propagation`，**4/4 PASS**
  - 行为基线更新为 **33/33 PASS、292/292 断言**
- `intake-source.py refresh` 的 command adapter 以 `--repo` 作为 cwd，修复相对 `source_url` 路径解析；增加真实 refresh fixture 单测
- 多轮触发复测：聚焦新增 5 条 intake 用例 + 历史偶发 `comment-envelope-001`，3 轮 fresh session（每轮 6 用例，workers 3/timeout 180）全部 **6/6 PASS**，累计 **18/18**；证据 `evals/trigger-eval/results/opencode-intake-multiround-20261226.json`
- 文档/记录同步：`RESULTS.md`、`evals/README.md`、README、CHANGELOG、版本 pin

## v1.6.1 — 2026-12-25（CI optional-providers 修复 + 最终触发 eval 复跑）

- 修复 `_soffice_binary()`：显式空 `SOFFICE_BIN=""` 时不再回退到系统 `soffice`/`libreoffice`，保证 antiword fallback 测试在安装 LibreOffice 的 CI 上也能验证
- GitHub Actions `optional-providers` job 已通过：Ubuntu 实装 tesseract/中文包、Poppler、antiword、LibreOffice Writer、Pillow/numpy/OpenCV/pdfplumber/pypdf/pypdfium2，真实运行文档转换/OCR/视觉/回填/adapter 测试（41 tests，无 skip）
- 真实触发 eval 最终干净复跑：全量 38/39（唯一失败 `comment-envelope-001` 为模型未加载 skill 的偶发波动），单条重跑 PASS 1/1；证据 `evals/trigger-eval/results/opencode-intake-final-20261225*.json`，已写入 `evals/trigger-eval/RESULTS.md`
- 5 个真实文档/截图/模式 A-E 场景：本轮改动后此前复跑 5/5 PASS（A 10/10、B 4/4、C 8/8、D 9/9、E 13/13）；行为基线 31/31、280/280 断言不变
- 本地全量 222 tests OK；docs consistency / acceptance gate 通过

## v1.6.0 — 2026-12-25（扫描 PDF OCR + CI 可选依赖 job + 回填/HTML 草稿/适配示例）

- `scripts/intake-convert.py`：PDF 无文本层（扫描件）自动用 `pypdfium2` 渲染 + tesseract OCR（`chi_sim+eng`）输出 Markdown；无 OCR/渲染 provider 时明确 `PDF_NO_TEXT` 错误
- 旧 `.doc` 真实样本 fixture（`sources/legacy-order.doc`）与扫描 PDF fixture（`sources/order-scan.pdf`）加入真实夹具；测试新增真实 `.doc` provider 验证、扫描 PDF OCR 回退验证
- `.github/workflows/ci.yml`：新增 `optional-providers` job（Ubuntu 安装 tesseract/中文包、Poppler、antiword、LibreOffice Writer、Pillow/numpy/OpenCV/pdfplumber/pypdf/pypdfium2），真实执行文档转换/OCR/视觉/回填/adapter 测试，不再只靠 skip
- 新增可运行 command adapter 示例 `adapters/source/command-example.py`（本地导出目录 → staging + fingerprint）
- `scripts/intake-source.py` 新增 `record-fingerprint`（默认 dry-run，`--confirm` 才写回 inputs 元数据；不改 accepted 基线文件）
- 新增 `scripts/intake-backfill.py`（旧项目 `plan`/`apply --confirm` 生成 `pending_changes` 输入草稿与 review 记录，不标 accepted、不覆盖已有 inputs）
- 新增 `scripts/ui-html-draft.py`（从视觉分析生成明确标注 LOW-FIDELITY DRAFT 的 HTML 线框草稿，不承诺像素级还原）
- 文档同步：`adapters/source/README.md`、`documents.md`、`ui-vision.md`、`scripts/validate/README.md`、README、SOP、CHANGELOG、版本 pin
- 本地全量测试 222 tests OK；真实模型 5 场景此前复跑 5/5（31/31 行为基线、280 断言）保持

## v1.5.0 — 2026-12-25（旧 .doc 跨平台 provider + 文档转换补强 + 真实场景复跑）

- `scripts/intake-convert.py`：`.doc` 旧格式增加跨平台 provider 链——优先 `soffice`/`libreoffice` 转 `.docx` 后走内置标准库解析（保留表格/嵌入图片；Linux/Windows/macOS 通用），回退 Linux `antiword`/`catdoc`、macOS `textutil`；无 provider 明确 `DOC_PROVIDER_MISSING` 提示另存 `.docx`/PDF；`.ppt` 按约定不支持
- PDF 文本解析链新增可选 `markitdown` fallback（`pdfplumber` → `pypdf` → `pdftotext` → `markitdown`）
- 文档明确旧 `.doc` 非 ZIP/XML（OLE 二进制），并明确**截图 OCR/取色/组件候选不能可靠还原生产 HTML**（不还原 DOM/间距/字体/交互状态；HTML 实现需原始设计/Figma/HTML 导出 + 视觉基线 + 人工/QA 核验）
- 测试：`test_phase3_docs_vision.py` 新增 LibreOffice 模拟 provider 与 antiword fallback 测试
- 真实模型 5 个端到端场景（模式 A-E）在当前代码上重新全量运行：**5/5 PASS**（10/10、4/4、8/8、9/9、13/13）；行为基线维持 31/31、280/280 断言

## v1.4.1 — 2026-12-25（修复 CI 验收证据门禁）

- `docs/platform-acceptance.json` 的 `trigger_total_waiver.current_total` 从 34 同步为 39，匹配 `evals/evals.json`（CI acceptance gate 失败原因）
- `tests/test_acceptance_gate.py` 增加仓库级回归测试，确保 waiver 用例总数与 `evals/evals.json` 一致

## v1.4.0 — 2026-12-25（Phase 3：内置 PDF/Word/PPT 转换 + 截图 OCR/精确取色/组件识别 + 真实全流程测试）

- 新增 `scripts/intake-convert.py` 内置文档转换器：
  - DOCX / PPTX 使用 Python 标准库 zip + XML 解析（标题/段落/列表/表格/嵌入图片）；`.doc` 旧格式走本机 `textutil`（可选）
  - PDF 文本使用本机可选 `pdfplumber`/`pypdf`/`pdftotext`（NFKC 归一、表格去重）；PDF 原型渲染使用 `pypdfium2`；缺失 provider 明确报错/降级
  - 支持 `--kind prd`（staging `prd.md` + `assets/`）与 `--kind prototype`（`prototype/README.md` + `screens/`，含图片/PPT 媒体/PDF 页面/截图复制）；只写空 staging，不改源文件/不覆盖基线
  - 文档与用法：`adapters/source/documents.md`
- 新增 `scripts/ui-vision-extract.py` 截图视觉分析：
  - Tesseract OCR（默认 `chi_sim+eng`，TSV 词/行 bbox，中文空格归一，按钮 crop OCR/反色兜底）；缺失 tesseract 明确降级
  - Pillow+numpy 精确像素取色（背景/强调色/主色板 hex+占比+角色建议）
  - OpenCV 背景差/高饱和色区域轮廓 + OCR 启发式输出组件候选（header/input/button/card/panel/banner/badge/text），采样真实填充色
  - `scripts/ui-spec-extract.py propose` 自动纳入截图 OCR/取色/组件候选，仍拒绝直接覆盖 `docs/ui/UI规范.md`；文档 `adapters/source/ui-vision.md`
- 更新 `需求输入接入.md`、`consensus-doc/SKILL.md`、README/快速上手/角色手册/Skill 规格/校验 README 说明内置转换与视觉辅助
- 新增 `tests/test_phase3_docs_vision.py`（真实 DOCX/PDF/PPTX/PNG 夹具转换、OCR 颜色/组件、UI 提案集成与降级）
- 真实模型端到端 eval（非仅单测）：新增 5 个真实文档/截图/模式 A-E 场景（见 `evals/workflow-behavior/RESULTS.md`）：
  - 真实夹具含 DOCX/PDF/PPTX 与 2 张真实截图；5 场景全部 PASS（10/10、4/4、8/8、9/9、13/13），覆盖模式 A 直接接入+转换+UI 规范、模式 B PPTX/截图冲突审查、模式 C PDF-only、模式 D 内部澄清、模式 E 多需求
  - 行为基线更新为 **31/31 PASS，280/280 断言**（`evals/workflow-behavior/results/baseline-20261225.json`）；触发 eval 有效 39/39 不变

## v1.3.0 — 2026-12-25（Phase 2：只读来源适配器 + 刷新差异 + UI 规范提取辅助）

- 新增 `adapters/source/` 可选只读平台适配器文档（`README.md` / `figma.md` / `command.md`），与核心流程解耦；无 token/无 adapter 时回退链接/导出/截图，不阻断 intake
- 新增 `scripts/intake-source.py`：
  - `providers` / `fetch --tool figma`：Figma REST 只读拉取文件元数据、frame PNG 到 staging（`FIGMA_TOKEN`/`FIGMA_ACCESS_TOKEN`，支持 `FIGMA_API_BASE`；不打印 token）
  - `fetch --tool command/--adapter-command`：通用只读 command adapter 契约（prd_file/prototype_dir/screens/source_fingerprint；路径限制在 staging 内）
  - `status`：只读查看当前输入来源、基线 hash、adapter 可用性
  - `refresh`：候选文件 hash 对比 + command/Figma fingerprint 对比；只输出 `review_and_accept` / `change_propagation`，不覆盖 accepted 基线；支持 `--fail-on-change` 退出码 2
- 新增 `scripts/ui-spec-extract.py propose`：从原型目录 CSS/HTML/JSX/Vue/SVG 与 design-tokens JSON 生成 UI 规范建议草稿；拒绝直接写 `docs/ui/UI规范.md`，必须人工评审确认后由 consensus-doc/tech-design 更新
- `input-metadata-template.json` 增可选 `source_fingerprint`；`validate_lib.py` 校验其类型（旧元数据兼容）
- 新增 `tests/test_phase2_adapters.py` 覆盖 Figma mock REST、command adapter/路径安全、refresh 差异/共识后 action、status、UI 提取与禁止覆盖 UI规范；README/校验说明/适配器文档/CHANGELOG 同步
- 真实模型 eval：触发 eval 39 条有效 **39/39**（全量首轮 38/39 + `consensus-intake-005` 修正负向提示后单条重跑 PASS；新增 5 条 intake 全通过）；行为 eval 全量 26 场景 **26/26 PASS、236/236 断言**（`evals/workflow-behavior/results/baseline-20261225.json`，含新增 2 条 intake 场景）

## v1.2.0 — 2026-12-25（需求输入接入 Intake + 基线/审查/Q-item 边界）

- 新增需求输入接入 SOP（`consensus-doc/references/需求输入接入.md`）与模板：`input-metadata-template.json`、`input-review-template.md`、`prototype-readme-template.md`
- 支持外部 PRD+原型直接接入、可选先审查（`R-xxx` 不存旧快照）、只有一侧补缺、无 PRD 内部需求澄清、多需求按 slug 批量接入；自然语言语义触发 + 固定口令兜底（`项目接入` 仍走 `workflow-setup`）
- 统一阶段边界：共识前审查 `R-xxx` → 共识草稿 §11 `U-xxx` → 共识基线发布后 `consensus-scan`/PM 反向提问创建正式 `Q-xxx`（绑定当前共识版本）；同步更新 `consensus-doc`、`consensus-scan`、`qitem-lifecycle` 与共识模板
- 当前 accepted 基线单点保存：`docs/spec/inputs/<slug>.json` + `docs/prd/<首次日期>-<slug>-prd.md` + UI 类 `docs/prototype/<首次日期>-<slug>-prototype/`；同 slug 覆盖同一路径，不建 `snapshots/`；补 `accepted_by`/`confirmed_at`/`confirmation_ref`、PRD/原型冲突优先级、格式/安全与原型平台边界
- 新增确定性校验：`scripts/validate/validate-intake.sh`（schema/状态/确认/路径/哈希/重复基线）与 `scripts/intake-index.py`（生成/校验 `docs/spec/输入索引.md`）；接入 `scripts/workflow-check.py`
- `workflow-setup` 搭建目录新增 `docs/spec/inputs`、`docs/prd`、`docs/prototype`、`docs/ui`；`tech-design` 改为消费 accepted 基线，不再独立生成第二份 PRD/原型；`change-propagation`/交付核验补共识后基线更新与 UI 视觉基线规则
- 全局模板 `AGENTS.global.md` 升级 v29；README 新增需求接入与开发主流程 ASCII 图/样例；同步快速上手、角色手册、Skill 规格、流程文档、HTML 总览、落地文档
- 测试与 eval：新增 `tests/test_intake.py`（校验/索引/workflow-check/setup/文档）；触发 eval 34 → 39 条（新增 5 条 intake/负向，待 live 重跑）；行为场景 24 → 26 个（新增 2 条 intake，基线登记 `coverage_waiver` 待 live 重跑，不伪造结果）

## v1.1.2 — 2026-12-25（清理 Matt skill 可选引用）

- 全局模板 `AGENTS.global.md` 升级 v28：术语打磨路由去掉 `domain-modeling` / `grill-with-docs`，改为内部需求澄清 SOP 兜底
- `docs/团队AI研发工作流-AI agent 配置建议.md`：移除 `tdd` / `implement` / `diagnosing-bugs` / `domain-modeling` / `grill-with-docs` / `codebase-design` / `prototype` 引用，改为团队流程 skills / 可用工具 skills
- 本机 14 个 Matt skills 已卸载归档（`agents-sync remove`，见 `.agents/skills-archive/removed/`）

## v1.1.1 — 2026-12-25（布局模式文档同步）

- 同步 A/B/C 布局模式、远程 URL 确认后 clone、文档仓指针与 Phase 0.9 到：
  - `README.md`、`docs/快速上手.md`
  - `docs/process/ai-embedded/需求开发流程.md`、`docs/ai-team-workflow.html`
  - `docs/团队AI研发工作流-Skill规格文档.md`、角色使用手册、落地启动文档
- 无代码逻辑变更（`layout_setup.py` 行为同 v1.1.0）

## v1.1.0 — 2026-12-25（布局模式 A/B/C + 远程 clone 确认接入）

- 新增 `workflow-setup/scripts/layout_setup.py`（`plan/apply/verify`）：
  - 模式 A：独立文档仓 + BE/FE 代码仓；支持 `--project/--docs-root` 多项目布局并更新 `workflow.config.json`
  - 模式 B：文档放 BE 代码仓 + FE 独立仓（FE 只放代码/开发规范 + AGENTS 文档仓指针）
  - 模式 C：单项目仓（代码 + docs 同仓）
  - 远程代码仓 URL：`plan` 报告 clone 目标；`apply --confirm --confirm-clone` 用户确认后 `git clone` 并写 `local_path` 继续 Phase 0.9；`--skip-clone` 仅记 remote metadata + 风险继续；不自动 commit/push
  - 自动写 `docs/spec/团队配置.md` 的 `## 文档仓布局` / `## 代码仓本地路径`，拆分代码仓写 `team-workflow-docs-pointer` AGENTS 指针；自动执行 Phase 0.9 开发规范 seed
  - 幂等：重复 apply 不重复 clone / 不重复写相同内容 / 不重复 seed
- `workflow-setup` Phase 0.8/0.9 与 `code-conventions-sop.md` 补布局模式、远程确认 clone、文档仓指针、不自动 push/commit 说明
- 新增 `tests/test_layout_setup.py` 真实流程测试（A 单/多项目、B、C、远程 clone 确认/跳过、幂等、workflow_config 校验）

## v1.0.5 — 2026-12-25（默认工具自动检测并安装最新版）

- 用户选择 `[1] 推荐默认` / 自定义中选“用默认”即视为授权自动安装缺失的默认工具：
  - 自动检测项目技术栈与已有工具/脚本：已有工具直接复用，**不自动升级**
  - 缺失默认工具自动安装**当前最新版**（项目本地优先，否则用户级/全局用户目录；**不 sudo、不循环重试**）
  - 安装后重新 detect 记录实际 provider/version 并写入 `docs/spec/tools.json`
  - 缺构建文件（如 Java 无 `pom.xml`/Maven 骨架）明确记“待工程基线/脚手架建立后补”，不误装 eslint/tsc
  - 安装失败/无权限/需登录：输出手动命令 + 风险后继续接入
- `tool-providers.md` 增加按栈自动安装命令（JS/TS、Java/Maven、Python、Go、Rust、ocr、semgrep）与安全边界
- 同步更新 workflow-setup / implement-discipline / Skill 规格 / 角色手册 / 配置说明 / 落地启动文档与测试

## v1.0.4 — 2026-12-25（默认工具配置流程修复）

- `workflow-setup` Phase 1.5 / `tool-config-sop.md`：
  - 选择 `[1] 推荐默认` 前必须先识别项目技术栈；无法识别栈先问用户，禁止直接套 eslint/tsc
  - 补充 Java/Maven 默认映射（lint=checkstyle/spotless，typecheck=`mvn -DskipTests compile`，优先 `./mvnw`）
  - 缺失工具/依赖必须逐项询问“现在安装/配置 或 先跳过”，不得静默省略能力或直接报 `not_configured`
  - 缺构建文件（如 Java 无 `pom.xml`/Maven 骨架）明确记录“待工程基线/脚手架建立后补”，不冒充已配置/已安装
  - 状态汇总区分：已配置可用 / 已配置未安装 blocked / 用户跳过 / 待脚手架 / 不适用 / 未配置
- `tool-providers.md` 补齐 Java/Maven 技术栈替换与安装策略，补充默认配置缺失项显式询问规则
- 新增对应文档回归测试

## v1.0.3 — 2026-12-25（AC 强制校验 + S06 fixture 迁移）

- `validate_consensus` 新增 AC 强制校验：
  - §8 必须登记验收标准编号 `ACC-<需求标识>-<两位/三位序号>`（如 `ACC-m1-01`）
  - 校验格式（`CONSENSUS_AC_FORMAT`）与重复（`CONSENSUS_AC_DUPLICATE`）
  - 缺失 AC 返回 `CONSENSUS_ACCEPTANCE`
- `conformance/fixtures/S06` 迁移到当前模板：
  - 共识文档升级为完整 15 节 + 规则/AC 子表
  - 契约文档补齐当前必需章节、共识/PRD 元信息与 library/http 字段
  - 当前 `validate-consensus` / `validate-contract` 均通过
- 新增 AC 正负例测试与 S06 fixture 校验回归测试

## v1.0.2 — 2026-12-24（模板一致性补全）

- 共识模板：
  - §8 增加 `验收标准（AC）` 子表，统一编号 `ACC-<需求标识>-<序号>`（如 `ACC-m1-01`）
  - §8 增加 `非功能与数据合规约束（按需）` 子表（性能/容量/可用性、数据保留/删除、审计/PII/合规）
  - §15 附录清单补充 `子需求清单`
- 修正 §14→§15 引用错位（consensus-doc / consensus-scan qitem-lifecycle / AGENTS.global），并补全 `<需求标识>` 路径
- 契约模板：
  - 元信息增加 共识文档@版本、PRD/原型、兼容性/废弃策略；`Jira Story` 改为中性“工作项（Story/Task）”
  - 完成记录注明上线验收（合并后）填写、交付就绪阶段不填发布结果
  - 补充 library/cli 对 HTTP 列/返回形态的适配说明，联调场景列改为“预期结果（HTTP 状态/错误码/返回值）”
- QA 模板：验收编号示例统一为 `ACC-m1-01`；ticket SOP 标注 AC 编号格式
- OpenAPI 生成规则新增最小结构（`openapi: 3.x`、info title/version、paths、responses、components.schemas/securitySchemes、方法一致）
- 校验器：补齐 OpenAPI 顶层/ info 基础检查、Markdown 与 YAML 的 HTTP 方法/path 组合一致性检查、`{ISSUE_URL}` 占位符检查
- 全局 `AGENTS.global.md` 模板升级 v27；新增模板一致性测试

## v1.0.1 — 2026-12-24（严格幂等安装）

- `install.sh` 严格幂等：
  - 仓库内使用 `--ref` 时校验当前 HEAD 与 ref 一致；不一致/不可解析直接报错，不再静默忽略。
  - `AGENTS.md` team-workflow 段内容未变化时跳过写入且不生成时间戳备份；仅在内容需要更新时才备份并写入。
  - `--uninstall` 同样仅在内容实际变化时备份/写入。
- 新增安装严格幂等与 `--ref` 校验回归测试。

## v1.0.0 — 2026-12-24（流程顺序 B）

**不兼容变更（流程顺序）**
- 交付核验拆为两阶段：
  - 合并前「交付就绪核验」：设计/契约/PRD/UI + QA 用例矩阵就绪；不执行 QA、不写发布结果，ticket 保持 Verify。
  - 合并后「上线验收」：test/staging 执行 QA 用例并写回证据；补契约完成记录/发布结果；用户/产品负责人确认后 ticket Verify→Done。
- 新增 `scripts/merge-readiness.py` 确定性合并前门禁（Design frozen、契约已冻结、QA 矩阵定稿、交付就绪核验通过）。
- `ticket_ai.py status`：`Done` 仅允许从 `Verify` 流转且必须提供 `--note`（`--confirm` 不替代人工确认）。

**流程与分支**
- 分支模型统一为 `main` + `feature/<需求标识>` + `fix/<ticket-key>` + `hotfix/<ticket-key>`（热修可选），移除冲突的 dev/release 默认口径。
- 入口分级新增「不可走轻量通道的硬条件」（鉴权/权限、支付/资金、PII/合规、DB migration、对外/跨模块契约、关键状态机/幂等/事务等）。
- `phper666-teamflow-bugfix` 补生产 hotfix 最小 runbook。

**安装与文档**
- `install.sh` 新增 `--ref <tag|branch|commit>` / `WORKFLOW_REF`，安装时打印实际 ref。
- 修复文档语义漂移（三层/五层、顺序 A/B、QA 用例文件命名、载体平台数量），并新增流程顺序语义测试。
- 全局 `AGENTS.global.md` 模板升级 v26。
