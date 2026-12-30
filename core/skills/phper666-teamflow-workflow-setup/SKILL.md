---
name: phper666-teamflow-workflow-setup
metadata.source: https://github.com/phper666/ai-workflow-skills
description: 把任意项目（新项目或已有项目）接入"团队 AI 研发工作流"，也处理新电脑/新成员加入已有团队流程（/workflow-join、「加入团队研发流程」「加入 xxx 项目」→ 只走 join 子流程：绑定本机代码仓、写本机路径指针，缺信息逐项问，不重跑接入）。当用户说"给这个项目接入研发工作流"、"初始化项目流程"、"搭建共识/契约文档结构"、"登记团队角色"、"配置待确认项载体（Q-items）"、"接入 workflow"、"这个项目要跑共识到契约的流程"时使用。接入完成后项目可立即开始跑共识文档→扫描→待确认闭环→契约→技术方案→实现纪律→交付就绪核验→上线验收→变更传播→沉淀的全流程。项目已接入过时，重跑本 skill 只会更新配置（幂等），不会破坏已有文档。边界：只做工作流层接入（模板/规则编号/Q-items/角色登记）；工程基线（git/脚手架/测试框架）检查与初始化归 phper666-teamflow-tech-design 工程基线三问，不在此重复。
---

# 项目接入 AI 研发工作流

把任意项目接入 15 环节研发工作流；本 skill 只做一次性接入（模板、规则索引、载体、角色、导航），日常动作由其它 skill 承担。

## 模式判定（先做）

- **加入已有团队流程**（用户说 `/workflow-join`、「加入团队研发流程」「加入 xxx 项目」，或当前目录已是已接入文档仓、用户只要绑定本机代码仓）：**只执行 join 子流程**（`layout_setup.py join`，见 Phase 0.8/0.9）；缺文档仓/业务/角色/代码仓位置/remote 才逐项询问，**不重跑接入、不问接入配置项、不自动提交**；join 会写本机路径指针并在代码仓补 Phase 0.9 开发规范与 AGENTS 文档仓指针，若共享配置中该角色未登记 remote（如 N/A）会补写 remote（只 remote 不写本机路径，完成后提示确认提交）。
- **项目接入/更新**：走下面完整流程。

## 执行前

1. 检查是否已接入（以当前工作树文件为准）：`AGENTS.md` 有工作流导航段，或存在 `docs/spec/团队配置.md`，或根 `workflow.config.json` 有该业务条目。**空仓/回滚后按首次接入**，不得凭记忆或上次接入记录判为“已接入”。
2. 逐项问清（“已指定”仅指用户在**本次消息**明确给出）：**Q-items 载体平台**（按团队现有 PM 载体选，见 `phper666-teamflow-consensus-scan/references/载体适配.md`）；**团队角色账号**（PM/BE/FE/QA，可用于自动挂载）；以及第 3 条候选全集里的**布局、评审机制、合并模式、worktree、工具检查**。**首次接入必须逐项提问，不得用模板默认、示例或“沿用上次选择”自动填完直接跑**；只有重跑已接入项目且用户说沿用才可跳过。
3. **提问规范（强制，每次用提问工具都适用）**：
   - **说人话，不暴露内部代号**：选项用中文含义命名（如「独立文档仓 + 前后端各一仓」而不是「A + BE/FE 双仓」）；`A/B/C`、`review-auto`、`full` 等代号只在括号里或题干里作对照，**不得当主标题**（新用户看不懂）。脚本参数 `--mode` 由 AI 自行映射，不让用户选代号。
   - **说明必须写在 label 里（提问框只显示 label，看不到 description）**：label 格式固定 `中文选项名 —— 一句话作用/结果（≤20 字）`，如 `独立文档仓 + 前后端各一仓（推荐）—— 文档单独一仓，BE/FE 各自代码仓`、`先给你选、可跳过（推荐）—— 出方案列选项，跳过则 AI 自查`、`本地文件 —— 用 md 文件管待确认项，零依赖`；`description` 可写同样的话或补充。**禁止 label 只写选项名、把说明只放 description 字段**（用户看不到；违反即不合规）。
   - **选项写全**：按候选全集给，不得只给推荐项、不得合并、不得漏掉候选名；单题上限 4 项（部分客户端限制）时放最常用 4 个，其余候选名写进题干（`其余：xxx / yyy`；候选名写进题干即视为已列出，不算省略）。
   - **候选全集（中文名必用；括号内代号仅供对照，可省）**：
     - 布局：`独立文档仓 + 前后端各一仓（A）`、`独立文档仓 + 仅后端仓`、`独立文档仓 + 仅前端仓`、`文档放后端仓 + 前端独立仓（B）`、`单项目仓（C）`（超 4 项按上条把后 1–2 项放题干或分区问）
     - 载体：`phper666-teamflow-consensus-scan/references/载体适配.md` 列出的**全部平台候选**，每个写成「平台名 —— 一句作用」；一个不少（不得只给推荐项和本地文件两项）
     - 评审机制：`先给你选、可跳过（review-auto）`、`AI 自查后冻结（self-check）`、`必须人工 review 后冻结（review）`、`正式评审并留痕（gate）`
     - 合并模式：`AI 提 PR 并自己合并（full）`、`AI 提 PR 等你批准后合并（semi）`、`AI 提 PR，人工全权合并（manual）`
     - worktree：`自动判断（auto）`、`一律 worktree（always）`、`不用 worktree（manual）`
     - 工具检查：`使用推荐默认配置 —— 自动检测并接入`、`先不配置 —— 流程照跑只记风险`、`自定义 —— 逐项指定命令`
   - 题干写清预设条件与推荐理由（如「当前 docs 在 <docs-repo> 仓内，<client> 为独立仓」，须为已从工作区或用户回复确认的事实），推荐项标「（推荐）」。
   - **题干只写已验证的事实**：当前工作区可确认的（目录、已存在文件、本机搜到的仓）可直接写；**本地没有代码仓时不得凭记忆、旧提交/旧配置或示例臆断技术栈/语言/框架**（如「xxx 是 Java 后端项目」），写「本机未找到代码仓，技术栈待 clone 后检测/待确认」或先问用户；引用记忆或历史记录须标明来源并让用户确认。
4. 接入完成后只输出变更清单并询问是否提交，**不自动 `git commit` / `git push`**（工作流产物须经用户确认后才提交；上次接入推过也不代表本次可推）。

## Phases

### Phase 0.5：全局就位检查（安装时自动，用户零手动复制）

缺失则询问后加载（**写入全局配置前必须询问用户**）：
1. **全局 AGENTS.md**（canonical `~/.agents/AGENTS.md`，无则建；各平台入口由安装器/同步工具维护 symlink）：
   - 无 `<!-- team-workflow` 段 → 询问「加载团队流程全局模板？（Y/n）」→ 追加 `ai-workflow-skills/core/templates/AGENTS.global.md` 全文（或写空文件）；
   - 有段但版本号 < `core/templates/AGENTS.global.md` begin 版本 → 提示模板已更新并询问是否替换段内容；
   - 有平台同步工具：改 canonical 后按平台适配说明同步入口（缺失自动建链/修链）。
2. **平台专属调度层（可选增强）**：按 `../../adapters/platform/<平台>.md` 检查/安装；适配器文档声明了幂等同步脚本时按其执行（缺失复制/无模板内容追加/已有忽略，细节以适配器为准）；通用平台跳过本步。
3. **通用平台**：仅步骤 1 生效（通用路由/守卫已在全局 AGENTS.md，平台专属调度层不进通用流程）。

> 模板单一源 = `core/templates/`（git 版本化）；只加载/替换不改模板本体。仓库未 clone → 先 `git clone git@github.com:phper666/ai-workflow-skills.git`（或按 README 安装）。

### Phase 0.8：仓布局模式与文档仓（A/B/C + 远程 URL 确认 clone）

先判定布局（已接入重跑时读 `docs/spec/团队配置.md` 的 `## 文档仓布局`，除非用户要求不改变布局）：

- **A 独立文档仓**：当前目录必须是 docs repo 本地 checkout；BE/FE 代码仓独立（可选同仓）。单项目 docs 直接根 `docs/`；多项目共享 docs 用 `--project <id> --docs-root <rel>` 生成/更新根 `workflow.config.json`。共享文件（`workflow.config.json`/`团队配置.md`/`AGENTS.md`/开发规范）只写 remote URL，**不写本机路径或跨仓相对路径**。
- **B 文档放 BE 代码仓**：当前目录是 BE 代码仓（docs 在 BE 仓内）；FE 为独立代码仓，只放代码/开发规范 + AGENTS 文档仓指针。PM/QA 需访问 BE 仓文档。
- **C 单项目仓**：当前目录即唯一项目仓，代码与 `docs/` 同仓；BE/FE 若独立则不适用 C，改 A/B。
- **远程 URL 规则（每个 BE/FE 代码仓都必须问 git 地址）**：文档仓必须本地 clone（不能只给 URL）；**无论是否已有本机代码仓目录，都必须逐仓请用户填写 git 地址（remote URL）**——不能因本机找到目录就跳过。可只读执行 `git -C <本机仓> remote get-url origin` 把检测值展示给用户确认（「检测到 BE 仓库 remote 为 <url>，用它吗？」），用户确认后才传 `--be-remote/--fe-remote`；不得从 git 历史/旧提交的 `workflow.config.json`/旧 `团队配置.md`、目录名、账号或代码宿主猜测/拼接 remote URL，也不得用 `git ls-remote` 反查凑数。用户明确无远程（纯本地仓）→ 不传 `--be-remote/--fe-remote`，该侧记 N/A 并告知多机无法 clone/remote 校验；`layout_setup.py plan` 会输出 `missing_remotes` 警告（`REMOTE_URL_MISSING`），共享 `团队配置.md` 写 `N/A（未提供 git 地址…）`，**不写空 `remote: ""`**。**文档仓 remote**：`--docs-remote` 未传时 `layout_setup.py` 读取本机 docs 仓 `origin` 回填 `docs_repo_remote`；无 origin 必须问用户，仍无则记 `DOCS_REMOTE_MISSING` 风险（不得留空）。本机已有目录直接用；只有 remote 无本地目录时，先用 `layout_setup.py plan` 展示将 clone 的目标路径并**询问用户确认**：确认后 `apply --confirm --confirm-clone`（自动 `git clone` 到默认同级目录或 `--be-local/--fe-local` 指定目标，然后把本机路径写入 docs 仓 `.workflow/local-repos.json`（git-ignored，不写共享文件）继续 Phase 0.9）；用户不确认用 `--skip-clone`（登记 remote metadata + 风险继续，不阻断）；不自动 push/commit。
- **确定性布局命令**（推荐，幂等）：
  ```bash
  python3 <skill>/scripts/layout_setup.py plan --mode A|B|C --repo . [--project <id> --docs-root <rel>] \
    [--be-local <path>|--be-remote <url>] [--fe-local <path>|--fe-remote <url>] [--docs-remote <url>]
  python3 <skill>/scripts/layout_setup.py apply ... --confirm [--confirm-clone|--skip-clone] [--install-ticket-hooks]
  python3 <skill>/scripts/layout_setup.py verify ...
  python3 <skill>/scripts/layout_setup.py where --repo . --role be|fe|docs [--business <id>]
  python3 <skill>/scripts/layout_setup.py status --repo <代码仓或文档仓目录> [--role be|fe|docs] [--business <id>]
  python3 <skill>/scripts/layout_setup.py join --repo . --role be|fe --local <本机代码仓目录> [--business <id>] [--force] [--install-ticket-hooks]
  python3 <skill>/scripts/layout_setup.py join --repo . --role be|fe --remote <remote URL> [--local <clone 目标目录>] [--confirm-clone] [--business <id>] [--force] [--install-ticket-hooks]
  ```
  脚本会幂等建 docs/AGENTS/质量模板、写 `## 文档仓布局`/`## 代码仓本地路径`、Mode A 多项目更新 `workflow.config.json`、Phase 0.9 seed 开发规范、给拆分代码仓写 `team-workflow-docs-pointer` AGENTS 指针；输出变更清单，**不自动 commit/push**。 同时给文档仓与代码仓 `.gitignore` 维护受管段 `# team-workflow:gitignore:begin v6 … end`（忽略 `.workflow/`、本机 AI 工具/编辑器/IDE 本地配置目录、OS 杂项目录，完整列表见配置说明「`.gitignore` 规范」，不覆盖原有内容；旧受管段自动升级；已有无标记 `.workflow/` 规则不重复写）。
- **可选 ticket hooks（用户选择）**：用户明确同意时，`apply` / `join` 加 `--install-ticket-hooks`，在文档仓与本地代码仓安装 commit-msg + pre-commit hooks（强制 ticket `Refs:` 校验）；不覆盖已有第三方 hooks，冲突只警告并在 `warnings` 报 `TICKET_HOOKS_INSTALL_FAILED`（用户可后续 `--force` 重装）。未选择不安装；后续可手动 `python3 <ai-workflow-skills>/scripts/install_ticket_hooks.py --repo <代码仓> [--docs-repo <文档仓>]`。无论是否装 hooks，CI/PR 门禁仍应按 `docs/ci-ticket-check.example.yml` 校验。
- **新电脑/新开发切入（不重跑接入）**：文档仓已接入并提交后，其他人只需 clone 文档仓 +（本机已有代码仓就直接用；没有则跑 join 给 `--remote` 并**等用户确认后**加 `--confirm-clone` clone），跑 `layout_setup.py join --repo <docs-repo> --role be|fe --local <代码仓目录> [--business <id>]`（或 `--remote <url> [--local <目标目录>] --confirm-clone`）：写入本机 `.workflow/local-repos.json` 与代码仓 `.workflow/local-docs.json`；同时执行 Phase 0.9（在代码仓 `docs/development/` seed 对应开发规范（已存在不覆盖），并按布局模式写代码仓 `AGENTS.md` 的 `team-workflow-docs-pointer` 指针段）；若共享 `团队配置.md` / `workflow.config.json` 中该角色尚未登记 remote（如 `N/A`），用登记 remote / 本机 `origin` 补写（**只写 remote 不写本机路径**，结果 `shared_config_updated` 列出改动，提示用户确认后 commit，不自动提交）；已登记 remote 时不改共享文件、不重新提问/初始化；脚本校验 remote 与本机仓 `origin` 与共享配置登记的一致性，不一致默认拒绝（`REMOTE_MISMATCH`），确认无误才加 `--force`。join 失败按错误码处理：`NOT_ONBOARDED`（文档仓未接入 → 走正常接入）、`LOCAL_OR_REMOTE_REQUIRED`（要本机目录或 remote URL）、`LOCAL_NOT_FOUND`（目录不对 → 问用户或给 `--remote` clone）、`CLONE_CONFIRMATION_REQUIRED`（展示 clone 目标并确认后加 `--confirm-clone`）、`CLONE_FAILED`（remote 不可达/无权限）、`BUSINESS_REQUIRED`/`UNKNOWN_BUSINESS`（多业务文档仓需 `--business`）、`REMOTE_MISMATCH`（展示两侧 remote 让用户确认）；join 后直接按团队流程开发，不需要重跑 `workflow-setup`。
- **多人接入状态判定（三层分开，先跑只读 `status` 不猜）**：`layout_setup.py status --repo <代码仓或文档仓>`（只读、不写文件/不 clone/不 commit）区分：① `remote_registered`（文档仓 `团队配置.md` 是否已登记该角色 remote，共享事实）；② `committed_onboarded` vs `worktree_onboarded`（代码仓 `AGENTS.md` 指针 + `docs/development/` 规范是已提交到 HEAD、全团队 pull 可见，还是仅某人工作区未提交）；③ `local_bound`（本机 `.workflow/local-docs.json` 已写且可解析，即本机已 join）。A 开发本机 join 了 ≠ 仓库已提交接入 ≠ B 电脑已绑定；代码仓/文档仓各自用 `status` 看结论与 `next_actions`，不把别人本机状态当成全团队状态。
- 多业务共享文档仓（方案 A）：根 `workflow.config.json` 只做路由元信息（不复制载体；`businesses`/`docs_root`/`code_repos`/`aliases`）；每业务 `<docs_root>/docs/spec/团队配置.md` 独立配 `platform/ticket 载体/q-item 载体/roles/status_map`（唯一载体事实源）。
- 工单策略可选 `product_ticket/subtasks/close_ticket`（缺省 confirm/confirm/never，close 固定 never）；业务解析/白名单 `scripts/workflow_config.py`，工单拆解 `scripts/ticket_ai.py`；校验加 `--scope <business>`。
- 根 `workflow-index.py build` 生成 `_index/`；BE/FE 规范按 **Phase 0.9**；发布环境 BUG（如 staging/预发）走 `phper666-teamflow-bugfix`（不强制四件套）。

### Phase 0.9：代码仓开发规范落地（项目接入时一次；BE/FE 代码仓通用）

- **触发**：`phper666-teamflow-workflow-setup` 接入/初始化时对每个 BE/FE 代码仓执行一次，**不是每个需求重复**；完整流程见 `references/code-conventions-sop.md`。
- **本地路径（搜索到必须确认，不入库）**：AI 自动识别（`--be-local/--fe-local`、同级目录、git remote 匹配）并写入 docs 仓 `.workflow/local-repos.json`（git-ignored）。**AI 自己搜到的候选仓（`plan` 输出 `detected: true` 的 remote 匹配仓，或 AI 在同级目录自行发现的仓）必须先向用户确认**：展示路径与 remote（如「找到 BE 仓：`/path/to/repo`（remote: `<url>`），是否就是它？」），用户确认后才 `apply`；否认则问正确目录并用 `--be-local/--fe-local` 指定，**不得静默用搜到的仓初始化**。用户明确给出的本机路径直接用；**同时仍必须逐仓确认 git 地址（remote URL）**（本机仓可读 `origin` 展示确认，见 Phase 0.8 远程 URL 规则）；检测不到目录才问「代码仓在哪个目录？」，**不要求用户理解变量名**。解析用 `python3 <skill>/scripts/layout_setup.py where --repo . --role be|fe|docs [--business <id>]`；可选覆盖统一模板 `AIWF_<BUSINESS>_<ROLE>_REPO`（单项目 `AIWF_BE_REPO`/`AIWF_FE_REPO`），优先级：参数 > 环境变量 > 本地文件。只有远程 URL 时按 Phase 0.8 `--confirm-clone` clone；拒绝/未 clone/无路径记“开发规范未建（缺本地路径/未 clone）”风险继续。共享团队配置只写 remote：
  ```yaml
  ## 代码仓本地路径

  > 本机路径不入库：`layout_setup.py where` 自动解析（顺序：环境变量 AIWF_<BUSINESS>_<ROLE>_REPO > `.workflow/local-repos.json`）。
  - be: { remote: "<remote URL>" }
  - fe: { remote: "<remote URL>" }
  ```
  旧 `local_path` 字段不兼容读取，新接入不再写入。
- **落点（必须按以下执行）**：
  - 只存在一侧仓 → 另一侧标 N/A 跳过，不报错不阻断。
  - **同仓**（BE+FE 或代码+docs）：同一目录落 `backend-development-conventions.md` / `frontend-development-conventions.md`，仓根 `AGENTS.md` **同时链接**；**分仓**各仓只落对应规范并只建对应链接。
  - **`.gitignore`**：本机动数据与原始日志（`.workflow/`）及本机工具/编辑器/IDE/OS 杂项目录由 `layout_setup.py` 在文档仓和代码仓 `.gitignore` 受管段忽略；共享事实（`docs/**`、`_index/`、`docs/development/*-development-conventions.md`、`AGENTS.md`）必须入库，完整规范见 `docs/团队AI研发工作流-配置说明.md`「`.gitignore` 规范」；不改与工作流无关的忽略规则。
  - **每仓**：用 `python3 <skill>/scripts/template_sync.py seed --template backend-development-conventions|frontend-development-conventions --dest <仓>/docs/development/<backend|frontend>-development-conventions.md --confirm`（或 `layout_setup.py apply` 自动执行）从 `core/templates/` 的 `后端开发规范模板.md` / `前端开发规范模板.md` 复制到 `docs/development/`（写 provenance；已有不覆盖）；等价手工复制时也需保留 provenance；按实际填技术栈/构建测试 lint/PR CI review 命令/目录边界/安全 DoD/已知坑；引用代码质量/审查清单用 **docs 仓 remote URL**（不写跨仓相对路径如 `../project-docs/...`；本机路径用 `layout_setup.py where` 解析）；规范留代码仓，**不复制进共享 docs 仓**。
  - 后续由 `phper666-teamflow-tech-design` §3.8 核对、`phper666-teamflow-implement-discipline` 执行；方案 A 可回填 `code_repos`（不提交机器绝对路径）。

### Phase 1：环境检测

按当前会话工具与团队现有 PM 载体决定载体（**Q-items 载体 = 团队现有 PM 平台，推广阻力最小**；各载体检测规则、支持能力与初始化方式见 `phper666-teamflow-consensus-scan/references/载体适配.md`、`adapters/README.md`）：
- 用户明确指定 → 指定优先于检测；
- 载体地址与角色映射写入 `docs/spec/团队配置.md`（不存在则创建）。

**项目载体段写入格式**（`docs/spec/团队配置.md` 必须含结构化「项目载体」段）：

```markdown
## 项目载体
- platform: <平台枚举值，见 adapters/carrier/README.md>
- ticket 载体: { idType: <平台载体标识类型>, id: "<标识>" }
- q-item 载体: { idType: <同上>, id: "<标识>" }
```

- `platform` 用统一枚举值（见 `adapters/carrier/README.md`）；`idType` 表示载体标识类型。
- **无外部 PM 平台时必须使用本地文件载体**（与 `scripts/ticket_ai.py`、`qitem_local.py` 一致）：`platform: local-file`，`ticket 载体: { idType: local-file, id: "docs/spec/tickets" }`，`q-item 载体: { idType: local-file, id: "docs/spec/q-items" }`；禁止自造 `local-git` / `local-markdown` 等枚举，否则 `ticket_ai.py apply/status` 会拒绝执行。
- 仅支持新格式 `ticket/q-item 载体: { idType, id }`，不兼容无 idType 的旧格式。

### Phase 1.5：可选自动检查配置（可跳过，不影响接入/流程）

> 可选质量检查，不是流程门禁；不配置/不安装/无 runtime 不影响接入，只记“未配置/未验证风险”。完整选项、自动安装策略、补配/补装细节见 `references/tool-config-sop.md`；合约 `phper666-teamflow-implement-discipline/references/tool-capabilities.md`，provider 见 `phper666-teamflow-implement-discipline/references/tool-providers.md`；客户硬门禁可调 `phper666-teamflow-implement-discipline/scripts/toolchain` 退出码（不接 CI）。
1. 选 `[1] 推荐默认`（先识别项目栈：JS/TS=eslint/tsc，Java/Maven=checkstyle或spotless/`mvn -DskipTests compile`，Python=ruff/mypy，Go=golangci-lint/go vet，Rust=clippy/cargo check，另 ocr/semgrep；无法识别栈先问用户，禁止直接套 eslint/tsc）：**选择 `[1]` 即视为授权自动安装缺失的默认工具（当前最新版）**：已有工具/脚本直接复用（不自动升级）；缺失工具按项目本地优先、无本地环境时用户级安装（不 sudo、不循环重试），安装后重新 detect 并记录实际版本；逐项 detect 并输出状态（已复用/已自动安装/安装失败/待脚手架/跳过），**不得静默省略能力或只报 not_configured 就结束**；缺构建文件（如 Java 无 pom.xml）明确记“待工程基线/脚手架建立后补”，不误装 eslint/tsc；安装失败/无权限给手动命令+风险继续。 / `[2] 自定义`（逐项默认/已有命令/暂不配置，可只配部分；只问命令，0 通过/非 0 有问题；缺失项安装需确认）/ `[3] 先不配置`（默认；不写/不改 `tools.json`，记风险可补）。自动安装仅用于 `[1]` 的缺失默认项；不自动 sudo；失败给手动命令/替代工具。
2. 写 `docs/spec/tools.json`：模板 `core/templates/tools.json`；已有只更新变化项，**保留用户自定义**；只写已配置能力；`security_scan` 若配置须绑定可用 provider；密钥走环境变量；外部 CI 仅在 `团队配置.md`/记录备注，不接 CI API。
3. 校验/冒烟（有配置时 best-effort）：`sh <skill>/scripts/toolchain runtime`、`sh <skill>/scripts/toolchain validate --config docs/spec/tools.json`、`sh <skill>/scripts/toolchain preflight --config docs/spec/tools.json --level security_sensitive`（输出 `resolved / blocked / not_required / not_configured`）；exit2/3/缺工具/runtime/未配置 → 如实记原因/风险，**不阻断接入、不要求清零、不得伪造 pass**；配置 `security_scan` 发现不得静默忽略；补配/补装只重跑本 Phase（保留自定义/旧记录）；产出 `tools.json`（若配置）+ 状态摘要；未配置也可完成接入。

### Phase 2：目录与模板来源

**除下方代码质量基线 seed 与 Phase 0.9 代码仓开发规范外，其余模板不复制到项目**（单一源 = skill 仓库）；只建目录，生成时读对应 references：

| 生成什么 | 模板来源（只读，不复制） |
|:---|:---|
| 共识文档 | `phper666-teamflow-consensus-doc/references/模板-共识文档.md` |
| 变更摘要 | `phper666-teamflow-change-propagation/references/模板-变更摘要.md` |
| 契约文档 | `phper666-teamflow-story-to-contract/references/api-contract-template.md` |
| QA 验收用例矩阵 | `phper666-teamflow-story-to-contract/references/qa-test-cases-template.md` |
| 代码质量标准/审查清单 | `core/templates/代码质量标准模板.md`、`core/templates/代码审查清单模板.md` |
| 代码仓 BE/FE 开发规范（放各自代码仓，不在 docs 仓） | `core/templates/后端开发规范模板.md`、`core/templates/前端开发规范模板.md` |

```
mkdir -p docs/spec docs/spec/inputs docs/api docs/qa docs/quality docs/prd docs/prototype docs/ui
```

- **确定性脚手架（推荐）**：`python3 <skill>/scripts/setup.py plan --repo .` 只读检查 → `apply --repo . --confirm`（幂等建目录、seed 质量基线与 `docs/spec/flows/bugfix.md` 项目定制流程模板并写 provenance、缺失时写入 AGENTS 标记段；不覆盖已有文件/定制）→ `verify --repo .`（`--strict` 将模板 outdated 漂移视为错误）。旧无 provenance 副本用 `python3 <skill>/scripts/template_sync.py adopt --repo .` 预览、`--confirm` 迁入受管（只补 provenance；与当前模板一致→up_to_date，有定制保留正文→customized，不覆盖）。团队配置/规则索引等仍需用户回答的内容由主流程补。
- **代码质量基线 seed**：各业务/项目 docs_root 下 `docs/quality/代码质量标准.md`、`docs/quality/代码审查清单.md` 缺失时从 `core/templates/` 对应模板复制生成（**已存在不覆盖**；多业务各业务 `<docs_root>/docs/quality/` 各自维护）；供 `implement-discipline` 质量基线、`tech-design` 质量约束、`lesson-deposit` 升级引用。
- 其余模板按需从 references 读取，不复制；团队自定义模板改对应 skill references（git 推送即同步）；存量旧复制模板可删除。项目已有文档约定（`docs/`/wiki）→ 遵循已有约定，只补缺失文件，不重构已有结构。

### Phase 3：规则索引

创建 `docs/spec/规则索引.md`：登记表（编号/规则摘要/所属模块/共识文档版本/状态），编号从 `CON-R-{需求标识}-{序号}` 起（如 `CON-R-m1-001`、`CON-R-login-001`；存量 `CON-R001` 历史编号不重排）。已接入跳过；存量项目从可识别规则开始登记并标来源。

### Phase 4：Q-items 载体配置

按 Phase 1 载体初始化（字段映射/细节见 `phper666-teamflow-consensus-scan/references/载体适配.md` 与 `phper666-teamflow-consensus-scan/references/载体适配.md`；通用字段：编号/问题/优先级/待确认角色/创建人/共识版本/章节/规则编号/状态/回答/回写位置/复核人/创建时间）：
- 各 PM 载体的建表/建清单/自定义字段/状态选项/工具映射与降级方式按 `phper666-teamflow-consensus-scan/references/载体适配.md` 和对应 carrier adapter 执行；
- 载体地址写入 `docs/spec/团队配置.md` 的「项目载体」段（`platform` + `ticket 载体` / `q-item 载体` 各 `{idType, id}`；新接入按结构化段写）。

### Phase 4.5：状态就绪检查

载体建好后必检（清单见 `phper666-teamflow-consensus-scan/references/载体适配.md` 状态就绪检查章节；初始化命令见 `phper666-teamflow-consensus-scan/references/载体适配.md`）：
- **统一 6 态模板**：`Backlog → Todo → In Progress → Verify → Done` + `Blocked`；**ticket**：完整走 6 态；**Q-items 映射** open=Todo、answered=Verify、closed=Done（Blocked 同样有效；复核不通过 Verify→Todo 打回）。
- 按 `phper666-teamflow-consensus-scan/references/载体适配.md` 执行检查与补齐（无法自动补时告知用户配置后重跑本阶段）；结果写入 `docs/spec/团队配置.md` 的 status_map（抽象状态 → 载体实际状态名/guid），供 `phper666-teamflow-consensus-scan` 闭环。

### Phase 5：团队成员目录与角色登记（schema v2）

1. **顶层成员目录**：文档仓根建 `团队成员目录.json`（一份，所有业务共用）：

```json
{
  "schema": 1,
  "members": [
    {
      "id": "zhangsan",
      "name": "张三",
      "team": "产品",
      "capabilities": ["pm"],
      "accounts": {"carrier-a": "zhangsan", "carrier-b": "acct-123"},
      "status": "active"
    }
  ]
}
```

- `id` 唯一（小写字母/数字/连字符）；`capabilities`：pm/be/fe/qa；`accounts` 按平台存账号（多平台并存，新增平台只加 key）；`status`: active|left（离职置 left 即拦截新分配，不删记录）。
- `workflow.config.json` 可用 `"members": "团队成员目录.json"` 指定路径（默认即此文件名）。
2. 各业务 `docs/spec/团队配置.md` 的 `roles` 只写成员 id 列表（**不再兼容 `{name,account}` 旧写法**，旧写法校验报 `LEGACY_TEAM_CONFIG`）：

```yaml
roles:
  pm: [zhangsan]
  be: [lisi, wangwu]
  fe: [zhaowei]
  qa: [zhaoliu]
```

- 角色名册只是「该角色候选池 + 影响清单责任人取首位」；**具体需求谁负责由 `inputs/<slug>.json` 的 `owners`/`lead`/`workstreams` 按需求确认**，拆票与平台指派按 members 的 `accounts[platform]` 解析。
- 不知道某平台账号 → `accounts` 缺该 key，校验给出 `MISSING_PLATFORM_ACCOUNT` warning，拆票时阻断；`local-file` 载体用姓名显示。
- 中途加入/换人/离职：直接编辑成员目录与角色 id 列表（离职改 `status: left` 并替换 roles/owners 引用），不重跑 skill；用 `python3 scripts/workflow_config.py validate --repo <docs-repo>` 校验成员引用、能力、平台账号与 inputs 全量校验；`python3 scripts/workflow_config.py impact --repo <docs-repo> --member <id>` 只读列出该成员全部引用（团队配置/owners/lead/workstreams/cross_team/ticket），人工替换。

### Phase 5.5–5.7：合并 / 评审 / worktree 模式配置（两级表）

在 `docs/spec/团队配置.md` 写三张两级表（项目级默认 + 可选需求级覆盖）；查找顺序均为**需求级覆盖 > 项目级默认 > 默认/问用户**；完整表格、语义与切换交互见 `references/mode-tables.md` 与 `docs/团队AI研发工作流-配置说明.md`：

- **合并模式**（`phper666-git-pr` 读取）：默认 `full`；`full`（AI 提 PR+AI merge）/ `semi`（AI 提 PR+人工 approve+AI 检测合并）/ `manual`（AI 提 PR+人工 merge+AI 检测合并）；semi/manual 必须检测合并，full 不需要；切模式只改表一行。
- **评审机制**（`phper666-teamflow-tech-design` 读取）：默认 `self-check`；`review` / `review-auto` / `gate` 语义见参考；初始化让用户选；review-auto 按 A/B/C 交互，只有用户明确选 C 才自查冻结，**不得默认跳过**。
- **worktree 模式**（`phper666-git-worktree` 读取）：默认 `auto`；`auto` / `always` / `manual` 语义见参考；所有模式**必须**收尾回 main，ticket Done 三重门清理 worktree；切换交互三分流见 `docs/团队AI研发工作流-配置说明.md`。

### Phase 6：导航与实现管道落地

在项目 `AGENTS.md`（无则创建）写工作流段，**必须用 `<!-- team-workflow:begin/end -->` 标记包裹**；项目段只写接入标记+项目专属信息，**不得复制管道全文**（单一源=`core/templates/AGENTS.global.md` / 全局 `AGENTS.global.md`，安装时加载到全局 AGENTS.md）：

```markdown
<!-- team-workflow:begin -->
## AI 研发工作流（已接入）

- 流程定义见全局 AGENTS.md `team-workflow` 段；未加载 → 跑 phper666-teamflow-workflow-setup 或按 README 加载
- 文档地图：docs/spec/（共识/规则索引/团队配置/tools.json/变更摘要）、docs/spec/inputs/<slug>.json（输入元数据）、docs/spec/输入索引.md（由 inputs 生成）、docs/api/（契约）、docs/qa/、docs/quality/、docs/design/、docs/prd/、docs/prototype/、docs/ui/、docs/lessons/
- 载体：Q-items 见 docs/spec/团队配置.md；工具配置见 docs/spec/tools.json（未配置/未验证风险会记录）
- 设计与评审（Design-first）：所有产品需求必产共识/契约/QA/Design Review 四件套；新需求使用 `phper666-teamflow-tech-design/references/design-review-template.md`（含流程图/数据库表字段设计/API 接口与数据结构/依赖服务与上下游）；评审通过/frozen 后再冻结契约；开发前 Design Review 文档与契约均须 frozen；外部接口固定可 Contract-first
- 项目专属：<只写跨人一致的稳定约定/红线与布局（mode/docs_root）；禁止写本机路径或「本机无代码仓/某角色暂未接入」等单机或易变状态，接入状态用 layout_setup.py status 查>
<!-- team-workflow:end -->
```

写入规则（幂等+可回滚）：已有 `team-workflow` 标记 → 只替换标记内内容（不追加）；无标记 → 末尾追加不动已有内容；旧版未标记导航段/完整管道段 → 替换为新项目段；删除标记段即完整移除；全局模板写入前必须向用户确认。
- **`AGENTS.md`「项目专属」纪律（共享文件不写单机状态）**：只写布局事实（如 `mode=A`、`docs_root=<业务目录>`）与稳定业务约定/红线，并指向 `<docs_root>/docs/spec/团队配置.md` 查角色 remote 登记、用 `layout_setup.py status --repo <目录>` 查实时接入状态；**禁止**写「本机无代码仓」「BE/FE 暂未接入/已接入（仅按当前机器判断）」「本机绝对路径」。后续 `join` 只改各机 gitignored `.workflow/`，不回改共享 `AGENTS.md` 造成互相覆盖或状态失真。

### Phase 7：存量模式（--existing 或项目已有存量文档）

不重写存量文档（索引标注“未纳入流程”），从下一个新需求开始走流程；已有规则从可识别处登记编号并标来源；明确告知用户存量按“增量接入”处理，历史欠账不回流。

## 产出确认

完成后向用户汇报：文档目录（`docs/spec/`、`docs/api/` 已建；模板不复制，生成时读 references）；确定性脚手架 `setup.py verify` 结果与模板漂移状态（`template_sync.py check --repo .`；`update --confirm` 仅更新未改动副本，不覆盖定制）；规则索引起始编号；Q-items 载体（平台+地址）；**可选自动检查状态**（`docs/spec/tools.json` 配置项及 runtime/validate/preflight 摘要，或“未配置（未验证风险，可后续补配）”；外部 CI 仅备注；未配置不影响接入完成）；角色映射（缺账号标注）；AGENTS.md 导航位置；下一步建议（通常从第一个共识文档开始）。

**接入完成提示（收尾必说）**：告知用户——「接入完成。现在你可以说：'给 XX 模块建立 XX 需求的共识文档' 开始第一个需求；想跟着教程跑，说'带我跑一遍快速上手'（见 docs/快速上手.md）。」

## 纪律

- **幂等**：重跑只更新配置，不重建模板、不覆盖已有文档、不产生 -v2 副本；AGENTS.md 段靠 `team-workflow` 标记去重（有标记替换、无标记追加）；`docs/spec/tools.json` 重跑保留自定义 provider/命令，只补变化项。
- 接入只写接入配置文件（含 `docs/spec/tools.json`，若选择配置），**不碰**项目业务代码和已有业务文档。
- 工具缺失/缺 runtime/未配置/preflight exit 2/3/外部 CI 未确认 → 如实记录未验证风险后继续接入，不得阻断、不得伪造 pass；自动安装仅限用户选择 `[1] 推荐默认` 时的缺失默认工具（不升级已有、不 sudo、不循环重试），失败/待脚手架记录手动命令与风险。
- 载体选定尽量不变；确需更换只迁移 Q-items 数据（共识/契约在 git/wiki 不受影响），流程逻辑不变。
