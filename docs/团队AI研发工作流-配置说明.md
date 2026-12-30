# 团队 AI 研发工作流 — 配置说明

> 本文档说明项目接入后，`docs/spec/团队配置.md` 里有哪些可配置项、哪些有模式、选不同模式什么效果、怎么改。新用户/新 AI 先读本文档再决定配置。

## 可配置项总览

| 配置段 | 用途 | 有模式? | 谁读 |
|:---|:---|:---|:---|
| 项目载体 | 项目用哪个 PM 平台 + 载体标识 | 6 平台（lark-task/jira/tapd/linear/github/openproject） | story-to-contract |
| Q-items 载体 | 待确认项存哪 | 同上 | consensus-scan |
| status_map | 抽象状态 → 载体实际状态 | 平台映射不同 | scan / story-to-contract |
| 代码质量基线（docs/quality/） | `docs/quality/代码质量标准.md`（CQ-Sxxx）与 `docs/quality/代码审查清单.md`（CR-xxx）；初始化从模板 seed（已存在不覆盖） | — | implement-discipline / tech-design / lesson-deposit |
| 代码仓本地路径 | `## 代码仓本地路径` 的 `be/fe.remote`（remote URL，可入库）；本机路径不入库，由 `layout_setup.py where` 解析（写 `.workflow/local-repos.json`，git-ignored；共享配置 `local_path` 不兼容读取）；**即使本机已有仓也必须确认 remote**，用户明确无远程才写 `N/A（未提供 git 地址…）`（`workflow_config.py validate` 报 `MISSING_REPO_REMOTE` warning） | — | workflow-setup Phase 0.9 / tech-design / implement-discipline |
| 团队成员与角色 | 文档仓根 `团队成员目录.json`（id/姓名/能力/多平台账号/在职状态）+ 各业务 `团队配置.md` 的 `roles: [成员id]`；需求级负责人写 `inputs/<slug>.json` 的 `owners/lead/workstreams`（schema 2） | 成员状态 active/left；同角色多人 | scan / change-propagation / ticket_ai / bugfix |
| 合并模式 | PR 合并怎么走 | ✅ 3 模式 | git-pr |
| 评审机制 | 技术方案怎么评审 | ✅ 4 模式 | tech-design |
| worktree 模式 | 分支开发怎么建工作区 | ✅ 3 模式 | git-worktree |
| 工具检查配置（可选） | `docs/spec/tools.json`：可只配部分能力或完全不配；不阻断流程；模板 `core/templates/tools.json` | — | implement-discipline / workflow-setup |
| `ticket_automation`（可选） | 产品 ticket/子任务自动创建确认策略：`product_ticket` / `subtasks` = `confirm`（默认）或 `auto`（显式授权）；`close_ticket` 固定 `never`（不自动关单/改父状态） | 2 值（close 固定） | ticket_ai / story-to-contract |
| 多业务文档仓（方案 A，可选） | 文档仓根 `workflow.config.json`（`businesses` → docs_root/aliases/code_repos 等路由元信息，**code_repos 只写 remote URL**）+ 各业务 `<docs_root>/docs/spec/团队配置.md` 唯一载体源；本机路径由 `layout_setup.py where` 解析（自动写 `.workflow/local-repos.json`，git-ignored；可选覆盖 `AIWF_<BUSINESS>_<ROLE>_REPO`，单项目 `AIWF_BE_REPO`/`AIWF_FE_REPO`）；校验脚本用 `--scope <business>` | — | workflow_config / 各校验脚本 |
| 发布环境（可选） | `## 发布环境`：团队自定环境标识/用途/发布引用/验证方（可只有 test/prod，也可 test/uat/preprod/staging/prod 等多环境；**不假设固定两环境**）；bugfix 按 bug ticket 的目标环境 + 发布基线执行 | 任意团队环境模型 | bugfix / 发布验收 |
| Hotfix 流程（可选） | `## Hotfix 流程`：覆盖通用 hotfix 默认（目标环境/分支命名/版本文件/构建平台/发布平台/开发主干/tag 方式/人工角色）；缺失用 `references/hotfix-flow.md` 默认；纯 AI 读取指引，无强制 schema | — | bugfix |
| 项目定制 Bug 修复流程（可选） | `<docs_root>/docs/spec/flows/bugfix.md`：`workflow-setup` / `layout_setup.py apply` 自动 seed（`core/templates/bugfix-flow.md`，已存在不覆盖；`template_sync.py` 追踪漂移且不覆盖定制）；来源模板同 `core/skills/phper666-teamflow-bugfix/references/bugfix-flow-custom-template.md`；优先级高于 `## 发布环境`/`## Hotfix 流程`/通用 skill 默认 | — | bugfix |

## 工具检查配置（docs/spec/tools.json，可选、不阻断流程）

**定位：可选质量检查，不是流程门禁。** 未配置、没安装工具、没有 node/bun/python3 都不影响工具检查环节；只在记录里如实写“未配置 / 未运行（未验证风险）”，**不得伪造 pass**。工作流确定性脚本本身统一要求 **Python 3.10+**（见 README 运行前置；Node/Bun 不是 workflow 前置）。客户若想硬拦截，可以在自己的 CI / 提交后钩子调用 `core/skills/phper666-teamflow-implement-discipline/scripts/toolchain` 的退出码；本流程不接入、不修改客户 CI（外部 CI 只需备注）。

- 配置由 `workflow-setup` Phase 1.5 **可选**生成/更新（补装/补配置重跑本阶段即可）；用户选择：
  - 使用推荐默认配置（按项目技术栈映射；先检测已有工具/脚本复用，不自动升级；缺失默认工具自动安装最新版并接入，不 sudo）
  - 自定义（逐项用默认/填项目已有命令/暂不配置；可只配 1–2 项）
  - 先不配置，继续流程
- 合约见 `core/skills/phper666-teamflow-implement-discipline/references/tool-capabilities.md`；provider/安装提示见 `references/tool-providers.md`；
- 能力槽位（四个都可选）：`lint`（规范/语法/风格/低级错误）、`typecheck`（类型/字段/空值）、`code_review`（质量/可维护性/明显逻辑缺陷）、`security_scan`（密钥/漏洞/危险依赖）；默认 provider：eslint / tsc / ocr / semgrep；任意 provider 可替换为项目已有工具（`capability`/`detect`/`run`/`output`/`parse`；SaaS 用 wrapper + 环境变量 token）；
- `fallback` 同 capability；已配置能力 detect 失败/退出码等由 helper 报 `blocked`，**流程只记录不阻断**；未配置能力输出 `not_configured`；
- `tools.json` 视为受信项目配置：`detect`/`run` 经系统 shell 在项目根执行（等价 `package.json` scripts），须像代码一样评审后再合入；同一 evidence 目录按单写者使用（固定 `<capability>` 文件名，并发跑用不同 `--evidence-dir`）；
- 若 `security_scan` 被写入配置：发现问题不得静默忽略（修复或记录处置/责任人）；完全未配置只记录“安全未本地验证风险”，不阻断流程；
- 不需要/不适用某项能力时直接从 `capabilities` 中省略（未配置=未验证风险）；
- 校验/执行（best-effort；无 runtime 记录“未运行”继续）：
  ```bash
  sh core/skills/phper666-teamflow-implement-discipline/scripts/toolchain runtime
  sh core/skills/phper666-teamflow-implement-discipline/scripts/toolchain validate --config docs/spec/tools.json
  sh core/skills/phper666-teamflow-implement-discipline/scripts/toolchain preflight --config docs/spec/tools.json --level <级别>
  sh core/skills/phper666-teamflow-implement-discipline/scripts/toolchain run --config docs/spec/tools.json --level <级别> --capability <能力>
  ```
- 运行时：分发器按 `node → bun → python3` 任一可用；都没有时记录未运行；具体实现 `toolchain.mjs` / `toolchain.py` 零第三方依赖；测试 `sh tests/run-tests.sh`（测试驱动需 Python 3）。
- 改工具/扩展：新增/修改 provider → 改 `docs/spec/tools.json` → validate/preflight（仅已配置项）；不改 skill 代码。
- 质量知识库：`docs/quality/代码质量标准.md`（CQ-Sxxx）、`docs/quality/代码审查清单.md`（CR-xxx）；经验 `docs/lessons/` 可升级为 CQ/CR/工具规则/测试（`promoted_to`）。
- QA 验收用例：`docs/qa/<id>-<slug>-test-cases.md`（TC-xxx，关联需求标识/共识版本/规则编号/验收编号/契约场景）；QA 契约复核生成、冻结时定稿；交付就绪核验（合并前）只查矩阵就绪，PR 合并后上线验收阶段执行。

## 团队成员目录与需求负责人（schema v2）

**顶层成员目录**（文档仓根 `团队成员目录.json`，全业务共用，`workflow.config.json` 可用 `members` 指向它）：

```json
{
  "schema": 1,
  "members": [
    {"id": "zhangsan", "name": "张三", "team": "产品", "capabilities": ["pm"],
     "accounts": {"jira": "zhangsan", "feishu": "ou_xxx"}, "status": "active"},
    {"id": "lisi", "name": "李四", "team": "后端", "capabilities": ["be"],
     "accounts": {"jira": "lisi"}, "status": "active"}
  ]
}
```

- `id` 全局唯一（小写字母/数字/连字符）；`capabilities`: pm/be/fe/qa；`accounts` 按平台存账号（`local-file` 用姓名）；`status`: active|left。
- 业务 `团队配置.md` 的 `roles` 只写 id 列表（**不兼容旧 `{name,account}` 写法**，旧格式校验报 `LEGACY_TEAM_CONFIG`）：

```yaml
roles:
  pm: [zhangsan]
  be: [lisi, wangwu]
  fe: [zhaowei]
  qa: [zhaoliu]
```

**需求负责人**（`docs/spec/inputs/<slug>.json`，schema 2 必填 `owners`）：

- PM = PRD 作者 / `acceptance.accepted_by`；BE/FE/QA = AI 读需求 + 角色候选名册**提议**，用户确认后写入 `owners`（AI 不自动拍板）。
- 同角色多人：优先拆成两个 slug；确需同 slug → `lead`（owners 内，Design 主笔/评审召集/工单协调）+ `workstreams: [{id,name,scope,owners}]`（覆盖该角色每位 owner）；一份 Design/契约/QA、一个 `feature/<slug>` 分支。
- 跨团队：同项目跨组=同需求多 owner/workstreams；跨项目/跨服务=主需求 A + 对方业务子需求 B（B `parent` 回链 A，A `cross_team` 引用 B；边界契约归提供方一份；A Done 含 B 验收）。
- 共享 PRD：`baseline.prd.kind: shared` + `business` + `sections`（按章节切片，不复制 PRD），`path` 相对文档仓根。
- 校验：`python3 scripts/workflow_config.py validate --repo <docs-repo>`（成员引用/能力/平台账号/inputs 全量）；`python3 scripts/workflow_config.py impact --repo <docs-repo> --member <id>`（离职前只读列引用清单，人工替换，不自动顶替）。
- 换人：改 `inputs` 的 `owners`/`workstreams` 后 `python3 scripts/ticket_ai.py apply --sync-assignees [--confirm]` 只更新未完成 ticket（已完成保留历史）。

## 工单自动创建策略（ticket_automation，可选）

在业务 `docs/spec/团队配置.md` 的「工单自动创建」段写：

```yaml
## 工单自动创建
- product_ticket: confirm   # confirm（默认） | auto（显式授权）
- subtasks: confirm         # confirm（默认） | auto（显式授权）
- close_ticket: never       # 固定 never：禁止自动关闭 ticket / 改父状态
```

- 缺省/读取失败回退 `confirm/confirm/never`；`auto` 仅在项目级显式配置且用户授权后生效；任何策略都不自动关单、不猜负责人/优先级；
- `ticket_ai.py plan|apply` 按该策略执行；预览输出 `business / site / project_key / ticket / q_item`；local-file 直接落盘，外部载体需 `--adapter-command`（`listItems` 去重复用、`createItem`、`readItem` 回读校验）；
- 载体附加字段可写在 `ticket 载体` / `q-item 载体`（如 `{ idType: project_key, id: "CXG", site: "cxg.atlassian.net" }`）；q-item local-file 由 `qitem_local.py --business <id|alias>` 解析。

## 发布环境（可选，不绑定环境数量）

不同团队环境拓扑不同：可以只有 test + 生产，也可以有 dev/test/uat/preprod/staging/prod 或多套并行环境。工作流**不假设固定两/三环境**；`bugfix` 以 bug ticket 记录的**目标环境 + 该环境发布基线**（优先 git tag；无 tag 用部署 commit/构建号）拉 `fix/<ticket-key>`，`patch_version.py --base` 传该环境的发布版本号/tag（脚本只接受版本格式如 `v1.2.3`；commit/构建号仅用于拉分支）；验证后按团队发布流程晋级后续环境/生产。Hotfix（通用流程）按 `core/skills/phper666-teamflow-bugfix/references/hotfix-flow.md`：默认分支 `hotfix/<base_tag>-hotfix.<X>`（带 `hotfix/` 前缀）+ 版本/tag `<base_tag>-hotfix.<X>`，默认一 ticket 一 hotfix（后续从上一 hotfix 分支/tag 拉出递增 X）；配置好 GPG/remote 凭证时 AI 可在显式确认后打本地签名 tag 并 push（失败先排查配置/权限），构建/发布/验证由人执行，验证后按团队约定合回开发主干；不绑定语言/构建平台/云平台，团队差异可在 `docs/spec/团队配置.md` 增加可选 `## Hotfix 流程` 段覆盖通用默认（目标环境/分支命名/版本文件/构建平台/发布平台/开发主干/tag 方式/人工角色）。

可选在 `docs/spec/团队配置.md` 写：

```yaml
## 发布环境
- env: test      # 团队自定义名字，不限数量
  purpose: 集成测试
  ref: tag | commit | pipeline   # 该环境当前部署版本的基线来源
  verifier: QA
```

未配置时按 bug ticket/用户确认的目标环境与基线执行，不猜、不默认只有 staging。

## ticket 映射与 commit/PR 强关联

**GitHub 单仓方案（推荐，当前阶段）**：Q-item、产品 ticket、开发子任务都挂文档仓，label 区分类型：
```yaml
platform: github
ticket 载体: { idType: repo, id: "phper666/project-docs" }
q-item 载体: { idType: repo, id: "phper666/project-docs" }
```
GitHub Issues 无原生父子层级，子任务当前渲染为父 issue 内 task list；跨仓独立 dev issue 不在本阶段支持范围。

**ticket 映射（方案 A：`inputs/<slug>.json` 可选 `ticket` 字段）**：`ticket_ai.py apply` 创建/复用产品 ticket 成功后自动写入（不新建文件，约 200 字节/需求；同 slug 覆盖）：
```json
"ticket": {
  "platform": "github",
  "canonical_ref": "phper666/project-docs#42",
  "short_id": "issue-42",
  "url": "https://github.com/phper666/project-docs/issues/42"
}
```
- `canonical_ref`：平台真实引用（GitHub `owner/repo#N`、Jira `PROJ-N`、Linear `TEAM-N`、OpenProject `wp-N`、TAPD `tapd:<ws>/<id>`、飞书 `lark:<guid>`、local-file `T-001`）；
- `short_id`：分支/文件名/产物 ID，安全字符 `[A-Za-z0-9][A-Za-z0-9._-]*`，同文档仓冲突自动加平台/repo 前缀；
  - GitHub `issue-<N>`（多仓冲突 `gh-<repo>-<N>`）；Jira/Linear 原生键；OpenProject `wp-<id>`；TAPD `tapd-<id>`；飞书 `lark-<task_id>`（无 task_id 用 `lark-<guid前8位>`）；local-file `T-NNN`。
- `short_id` 只用于 branch/文件名，**不用于 commit 的 ticket 引用**（GitHub 不识别 `issue-42` 自动跳转）；commit/PR 用 `url`（或 local-file canonical_ref）。

**commit / PR 强制 `Refs`**：
```text
feat(m1): add order cancel handler

Refs: https://github.com/phper666/project-docs/issues/42
```
- 接入 workflow 的需求分支（feature/fix/hotfix；存在 inputs 的 `ticket` 映射时）**所有 commit**（含 docs/chore）必须带当前 ticket 的 `Refs: <url>`；local-file 用 `Refs: <canonical_ref>`；merge/release 自动提交继承源 PR 的 Refs。非需求分支（如 main 共享文档）与无 inputs 映射的独立 bugfix 分支由校验器跳过。
- **产品 ticket 禁止 `Closes`/`Fixes`/`Resolves`**：顺序 B 要求合并后 QA/上线验收通过才人工 Done；只用 `Refs:` 保留追踪链。
- 校验/防呆：
  - `scripts/commit_ticket_check.py`：`--commit-msg-file`（单条）、`--base <base>` + `--pr-body-file`（CI/PR）、`--check-mapping`（分支映射）；
  - 安装 hooks：`python3 scripts/install_ticket_hooks.py --repo <code-repo> [--docs-repo <docs-repo>]`（生成 `commit-msg` + `pre-commit`）；或在 `workflow-setup` 的 `layout_setup.py apply/join` 加 `--install-ticket-hooks`（用户选择；文档仓+本地代码仓一起装，不覆盖已有第三方 hooks，冲突只警告）；
  - CI（GitHub Actions 示例见 [`docs/ci-ticket-check.example.yml`](ci-ticket-check.example.yml)）：
    ```bash
    python3 <ai-workflow-skills>/scripts/commit_ticket_check.py \
      --repo . --docs-repo docs-repo --branch "$GITHUB_HEAD_REF" \
      --base origin/main --head HEAD --pr-body-file pr-body.md --json
    ```
    CI checkout 为 detached HEAD 时必须传 `--branch <PR 源分支名>`（如 `$GITHUB_HEAD_REF`），否则无法推导需求标识。
- 映射读取：`feature/<slug>` 按 slug 查找；`fix/<short_id>` / `hotfix/<short_id>` 按 short_id 匹配 inputs；跨仓代码仓可用 `.workflow/local-docs.json` 或 `--docs-repo`/`AIWF_DOCS_REPO` 定位文档仓。

## 接入提问约定（workflow-setup）

- 首次接入必须逐项提问布局/载体/评审机制/合并模式/worktree/工具检查，不得用模板默认、示例或“沿用上次选择”自动填完直接跑；只有重跑已接入项目且用户说沿用才可跳过；
- 提问选项用中文含义命名，说明写进 label（如「独立文档仓 + 前后端各一仓 —— 文档单独一仓，BE/FE 各自代码仓」），A/B/C、`full` 等内部代号只作括号对照，不当主标题；候选选项写全（超 4 项时其余候选名写进题干）；
- 题干只写已验证的事实（工作区已确认的目录/文件/本机搜到的仓）；本地无代码仓时不得臆断技术栈/语言/框架，写「技术栈待确认」或先问用户；

## 多业务文档仓（方案 A，可选）

- 文档仓根 `workflow.config.json` 登记 `businesses`（`display_name / docs_root / aliases / owners / code_repos`）；只做路由元信息，不复制载体配置；
- 每个业务 `<docs_root>/docs/spec/团队配置.md` 是唯一载体事实源（平台/载体标识/角色/状态映射/模式/`ticket_automation` 均在此）；
- 解析与校验：`scripts/workflow_config.py resolve --repo <docs-repo> --business <id|alias>`（或 `--ticket-key CXG-123`）、`validate`；校验脚本加 `--scope <business>`；未知/歧义/跨业务前缀不一致直接拒绝，禁止全局默认项目；
- 目录结构与示例见 [多项目共享文档仓目录建议](process/ai-embedded/多项目文档仓目录建议.md)。

## 代码仓本地路径（`docs/spec/团队配置.md`）

用于 Phase 0.9 定位本机 BE/FE 代码仓并落开发规范；前后端可由不同人负责、各自电脑路径不同，**不要求同一台机器同时检出两边**。共享文件只写 remote URL，本机路径不入库：

```yaml
## 代码仓本地路径
> 本机路径不入库：`layout_setup.py where` 自动解析（顺序：环境变量 AIWF_<BUSINESS>_<ROLE>_REPO > `.workflow/local-repos.json`）。
- be: { remote: "https://github.com/org/be-repo.git" }
- fe: { remote: "https://github.com/org/fe-repo.git" }   # 无前端仓写 N/A（未提供前端代码仓）
```

- 本机路径落 `<docs 仓>/.workflow/local-repos.json`（`layout_setup.py apply` 自动写；`.workflow/` 已 git-ignore）；代码仓侧 `<代码仓>/.workflow/local-docs.json`（`.git/info/exclude` 忽略）供 AI 定位文档仓；
- **自定义命令（多 Agent 平台）**：安装后 16 个平台提供 `/workflow-join`、`/workflow-create-ticket-story`、`/workflow-create-ticket-task`、`/workflow-create-ticket-bug`、`/workflow-create-qitem`、`/workflow-status`、`/workflow-resume`（其余平台自然语言/文本触发）；描述与用法见 [自定义命令](自定义命令.md)；
- **新电脑/新开发切入**：支持斜杠命令的 16 个平台安装后可直接用 `/workflow-join`（如 OpenCode / Claude Code / CodeBuddy / WorkBuddy / Codex `/prompts:workflow-join` / Gemini CLI / Qwen / Pi / Cursor / Windsurf / Cline / Continue 等，见 `adapters/platform/README.md`），其他平台说「加入团队研发流程」或输入 `/workflow-join` 同样触发；也可 clone 文档仓后（代码仓本机已有直接给目录；没有就给 remote 由 join 确认后 clone），跑 `python3 <skill>/scripts/layout_setup.py join --repo <docs-repo> --role be|fe --local <代码仓目录> [--business <id>]` 或 `join --repo <docs-repo> --role be|fe --remote <url> [--local <clone 目标目录>] [--confirm-clone] [--business <id>]`；写本机 `.workflow/local-repos.json` 与代码仓 `.workflow/local-docs.json`，并在代码仓补 Phase 0.9 开发规范（`docs/development/`）与 `AGENTS.md` 文档仓指针；仅当共享 `团队配置.md` / `workflow.config.json` 未登记该角色 remote（如 `N/A`）时补写 remote（只写 remote，不写本机路径，结果 `shared_config_updated` 提示确认后提交）；已登记时不改共享文件、不重跑接入；remote 与本机仓 `origin` 与登记不一致默认拒绝（`REMOTE_MISMATCH`），确认无误加 `--force`；clone 未确认返回 `CLONE_CONFIRMATION_REQUIRED`（展示目标路径），确认后才加 `--confirm-clone`；
- 解析：`python3 <skill>/scripts/layout_setup.py where --repo <docs-repo> --role be|fe|docs [--business <id>]`；优先级：参数 > 环境变量 `AIWF_<BUSINESS>_<ROLE>_REPO`（单项目 `AIWF_BE_REPO`/`AIWF_FE_REPO`）> `.workflow/local-repos.json`；变量只是可选覆盖，**用户无需理解**（注意 `where` 只解析路径、不写 `.workflow/local-docs.json`）；
- **多人开发怎么判断“有没有接入”（三层分离，只读命令 `status`）**：`python3 <skill>/scripts/layout_setup.py status --repo <代码仓或文档仓> [--role be|fe] [--business <id>]`（只读，不写文件、不 clone、不 commit）：
  - `remote_registered`：文档仓 `团队配置.md` 是否已登记该角色 remote（共享事实，所有人 pull 后一致）；
  - `worktree_onboarded` / `committed_onboarded`：代码仓 `AGENTS.md` 指针 + `docs/development/` 规范是否在工作区存在 / **已 commit 到 HEAD**。若仅 `worktree_onboarded=true`，说明只有接入者本机有产物、还没提交推送，其他开发 pull 后依然看不到，需先提交；
  - `local_bound`：本机是否有 `.workflow/local-docs.json` 且可解析（代表**这台电脑**跑过 join）。新电脑 clone 已接入代码仓后常见 `committed_onboarded=true`、`local_bound=false` → 只需本机跑 `/workflow-join`；
  - 共享 `AGENTS.md`（文档仓业务目录 `AGENTS.md` / 根 `AGENTS.md`）的「项目专属」**只写稳定布局（mode/docs_root）与业务红线**，禁止写「本机无代码仓」「BE/FE 暂未接入」等单机或易变状态，实时状态一律用 `status` 查；
- 自动发现：`apply` 未传 `--be-local/--fe-local` 时按 `git remote get-url origin` 在同级目录匹配代码仓；匹配不到才问「代码仓在哪个目录？」；
- 候选仓确认：AI 自己搜到的候选仓（`plan` 的 `detected: true` remote 匹配标记或同级目录自行发现的仓）必须先让用户确认路径与 remote，不得静默采用；
- 不猜 remote：**无论本机是否已有代码仓都必须问 git 地址（remote URL）**（本机仓可读 `origin` 展示让用户确认）；不得从 git 历史/旧配置/目录名/账号猜测或拼凑，也不得用 `git ls-remote` 反查（用户明确给出的 URL 可用它验证可达性）；用户明确无远程才该侧 N/A（共享配置写 `N/A（未提供 git 地址…）`，不写空 `remote: ""`，`layout_setup.py plan` 告警 `REMOTE_URL_MISSING`、`workflow_config.py validate` 告警 `MISSING_REPO_REMOTE`）；文档仓 remote 未传 `--docs-remote` 时 `layout_setup.py` 读取本机 docs 仓 `origin` 回填，读不到则告警 `DOCS_REMOTE_MISSING`；
- 只有远程 URL 时由 `layout_setup.py` 展示 clone 目标，**用户确认后** `--confirm-clone` clone 并写入 local store；拒绝/未 clone/无路径则记“开发规范未建（缺本地路径/未 clone）”风险继续，不自动 push/commit；该侧本机未检出 = N/A，不报错不阻断（前端可只初始化 FE，后端可只初始化 BE）；
- 旧格式 `be: { local_path: ... }` 不再兼容读取；共享配置只写 remote，本机路径存 `.workflow/local-repos.json`；提交到共享配置的本机路径会被 `workflow_config.py validate` 记 warning（提示清理，不参与解析）。

## `.gitignore` 规范（文档仓 / 代码仓）

接入/`join` 时 `layout_setup.py` 只在仓库 `.gitignore` 追加/维护**受管段**（不覆盖原有内容；已有受管段则升级到最新版；已有无标记 `.workflow/` 规则时不重复写；重复执行幂等）：

```gitignore
# team-workflow:gitignore:begin v6
# 本机指针 / 临时证据
.workflow/
# 本机 AI 工具目录 / 编辑器 / IDE（含平台本地配置，不入库）
.workbuddy/
.opencode/
.claude/
.cursor/
.codex/
.gemini/
.qwen/
.pi/
.agents/
.continue/
.aider*
.aider-desk/
.windsurf/
.factory/
.droid/
.roo/
.clinerules/
.crush/
.amp/
.cline/
.codebuddy/
.kiro/
.goose/
.openhands/
.openclaw/
.kimi/
.copilot/
.dsh/
.zed/
.pochi/
.antigravity/
.command-code/
.vscode/
.idea/
# OS 杂项
.DS_Store
Thumbs.db
# team-workflow:gitignore:end v6
```

**文档仓（docs repo）**

| 路径 | 是否入库 | 说明 |
|:--|:--|:--|
| `.workflow/` | 忽略（受管段） | 本机路径 `.workflow/local-repos.json`、`.workflow/evidence/` 原始日志与临时文件，每机/临时数据不入库 |
| `AI 工具/编辑器/IDE 本地目录`（`.workbuddy/`、`.opencode/`、`.claude/`、`.cursor/`、`.codex/`、`.gemini/`、`.qwen/`、`.pi/`、`.agents/`、`.continue/`、`.aider*`、`.windsurf/`、`.factory/`、`.roo/`、`.crush/`、`.amp/`、`.cline/`、`.codebuddy/`、`.kiro/`、`.goose/`、`.openhands/`、`.zed/`、`.pochi/`、`.antigravity/`、`.command-code/`、`.droid/`、`.kimi/`、`.openclaw/`、`.aider-desk/`、`.clinerules/`、`.copilot/`、`.dsh/`、`.vscode/`、`.idea/`） | 忽略（受管段） | 每机平台配置/状态目录、编辑器设置不入库 |
| `docs/**`（spec / api / design / qa / prd / prototype / ui / quality / records / lessons） | 入库 | 共识、契约、Design、QA、记录、经验等团队唯一事实源 |
| `_index/`（`requirements.json` + `README.md`） | 入库（生成物） | 由 `workflow-index.py build` 生成，提交后供 AI 检索并用 `check` 校验漂移；改动文档后重新生成 |
| `docs/lessons/INDEX.md`、`docs/spec/输入索引.md` | 入库（生成物） | 由 `lessons_tool.py index` / `intake-index.py` 生成并校验漂移 |
| `workflow.config.json`、`AGENTS.md` | 入库 | 路由/导航元信息 |
| `.DS_Store`、`Thumbs.db` | 忽略（受管段） | OS 杂项，由受管段统一忽略（项目如需保留可自行覆盖） |

**代码仓（BE/FE，含模式 B 的 BE 仓与模式 C 单仓）**

| 路径 | 是否入库 | 说明 |
|:--|:--|:--|
| `.workflow/` | 忽略（受管段） | `.workflow/local-docs.json` 本机文档仓指针、`.workflow/evidence/` 工具原始日志，均本机/临时数据；`.workflow/local-docs.json` 同时写 `.git/info/exclude` 双保险 |
| `AI 工具/编辑器/IDE 本地目录`（同上） | 忽略（受管段） | 每机平台配置/状态目录、编辑器设置不入库 |
| `docs/development/backend-development-conventions.md` / `frontend-development-conventions.md` | 入库 | Phase 0.9 seed 的开发规范（共享约定） |
| `AGENTS.md` 的 `team-workflow-docs-pointer` 段 | 入库 | 让 AI 定位文档仓（只写 remote/占位，不写本机路径） |
| 代码、测试、构建配置 | 入库 | 不属于工作流生成物 |

> 原则：**团队共享的协作事实必须入库**（含生成但需版本化/漂移校验的索引）；**本机路径、原始运行日志、临时证据不入库**。不自动修改与工作流无关的忽略规则。

## 有模式的配置

### 合并模式（git-pr）
| 模式 | 含义 | merge 按钮谁按 |
|:---|:---|:---|
| full | AI 提 PR + AI 自己 merge + 清理 | AI |
| semi | AI 提 PR + 等人工 approve + merge | AI 或人工 |
| manual | AI 提 PR + 人工全权 merge | 人工 |

查找顺序：需求级覆盖 > 项目级默认 > 问用户

### 评审机制（tech-design，技术方案评审）
| 模式 | 含义 | 交互 |
|:---|:---|:---|
| self-check | AI 自查通过即 frozen | 不打扰用户（默认） |
| review | 先给用户 review 再 frozen | 用户不表态则阻塞 |
| review-auto | 先给用户 review（给选项 A/B/C），用户跳过则 AI 自查 | 不阻塞也不黑盒（推荐） |
| gate | 正式 Gate 评审，留痕 | 多人团队 |

review-auto 交互：方案 draft → AI 问用户 [A]通过 [B]要改 [C]跳过 → A 冻结 / B 修订再确认 / C AI 自查冻结

### worktree 模式（git-worktree）
| 模式 | 含义 | 适合场景 |
|:---|:---|:---|
| auto | AI 判断——多需求并行/持续开发 → worktree（一需求一目录，目录即分支）；单文件单 commit 小修 → 主目录直切，完成后必须回 main | 大多数项目（默认） |
| always | 所有分支开发一律 worktree，无例外 | 多会话/多人并行频繁的项目 |
| manual | 不用 worktree，主目录切分支，收尾必须回 main | 不想多目录、需求串行的项目 |

查找顺序：需求级覆盖 > 项目级默认 > 默认 auto

配套纪律（不管什么模式都适用，详见 phper666-git-worktree「收尾纪律」）：
- **收尾回 main**：开发完成/暂停 → 主目录切回 main（分支提交不丢，回来 checkout 接上）——防止新会话加载错分支
- **worktree 清理**：交付就绪核验通过（ticket 保持 Verify）→ `merge-readiness` + 提 PR → 合并 → `git-pr` 合并后清理（删分支 + worktree + 主目录归位 main）；绕过流程手动 merge 时用三重门兜底（分支已合并 + 无未提交改动 + 有交付就绪核验依据）→ 满足则清理，不满足不清理 + 报告原因——worktree 存活期 = 代码分支生命周期，防目录爆炸

## 模式切换交互（合并模式 / 评审机制 / worktree 模式通用）

用户提到切换/修改某个模式时，AI 按用户意图分流，不一刀切弹选项：

1. **了解型**（问「X 模式是什么」「有哪些模式」「auto 和 always 区别」）
   → 只讲解（引用本文档对应模式表格），**不弹选项、不改配置**

2. **行动型 + 目标明确**（「切换成 always」「改成 manual」）
   → 复述目标（「确认将 worktree 模式改为 always？」）→ 用户确认 → 改团队配置.md 对应行 → 回读确认生效

3. **行动型 + 目标模糊**（「帮我切换 worktree 模式」，没说切哪个）
   → 列该配置项的全部模式选项（含一句话差异）→ 用户选 → 确认后改 → 回读确认

判定标准：用户话语里有没有「改成/切换成 X」的行动意图 + 有没有明确目标。
只是了解 → 讲解即止，不弹框不打扰。

## 怎么改配置

直接编辑 `docs/spec/团队配置.md` 对应段一行即可，改后生效，无需重跑 workflow-setup。
示例：改评审机制 → 编辑「评审机制」段的模式值（self-check → review-auto）。
存量项目没配某段 → 默认值兜底（评审 self-check、合并 full、worktree auto）。

## 评审指南

（从 tech-design 的「评审指南」节引用，见 core/skills/phper666-teamflow-tech-design/SKILL.md）

---

*文档更新：2026-12-22 · 补 `ticket_automation`、方案 A 多业务文档仓；与 `workflow-setup` Phase 0.9（代码仓开发规范落地）衔接输入说明：代码仓规范放各自 BE/FE 仓 `docs/development/`，不放共享 docs 仓。*
