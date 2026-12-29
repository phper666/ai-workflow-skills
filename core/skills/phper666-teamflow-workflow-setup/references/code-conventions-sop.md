# Phase 0.9：代码仓开发规范落地 SOP

> 由 `phper666-teamflow-workflow-setup` Phase 0.9 按需加载；接入/初始化时对每个 BE/FE 代码仓执行一次，**不是每个需求重复**。

## 本地仓路径确认（本地优先；远程 URL 需确认后 clone）

布局模式（Phase 0.8）：A 独立文档仓 + BE/FE 代码仓；B 文档放 BE 代码仓 + FE 独立仓；C 单项目仓（同仓）；用 `layout_setup.py` 统一执行（含 clone/路径写入/seed/AGENTS 指针）。

解析顺序（`layout_setup.py where --repo <docs-repo> --role be|fe|docs [--business <id>]`）：命令行参数 > 环境变量 `AIWF_<BUSINESS>_<ROLE>_REPO`（单项目 `AIWF_BE_REPO`/`AIWF_FE_REPO`）> docs 仓 `.workflow/local-repos.json`（git-ignored）；不读取共享配置旧 `local_path`。变量只是可选覆盖，**用户无需理解**：AI 自动识别本地路径写入本地文件，检测不到才问「代码仓在哪个目录？」。**AI 搜到的候选仓（`plan` 的 `detected: true` 或 AI 在同级目录自行发现的仓）必须先让用户确认路径与 remote**，确认后才 `apply`；否认则问正确目录并 `--be-local/--fe-local` 指定，不得静默用搜到的仓。

```yaml
## 代码仓本地路径

> 本机路径不入库：`layout_setup.py where` 自动解析（顺序：环境变量 AIWF_<BUSINESS>_<ROLE>_REPO > `.workflow/local-repos.json`）。
- be: { remote: "<remote URL>" }
- fe: { remote: "<remote URL>" }
```

- 共享文件（`workflow.config.json` 的 `code_repos`、`团队配置.md`、`AGENTS.md`、开发规范）只写 remote URL 或文档仓内路径，**禁止写本机/跨仓相对路径**（`../../xxx`、`../project-docs/...`）。
- 本地路径写 `<docs-repo>/.workflow/local-repos.json`（`layout_setup.py apply` 自动；`.workflow/` git-ignore）；代码仓写 `.workflow/local-docs.json`（本机生成，`.git/info/exclude` 忽略）供 AI 定位文档仓。
- `.gitignore` 受管段：`layout_setup.py` 在文档仓与代码仓 `.gitignore` 维护 `# team-workflow:gitignore:begin v6 … end`（`.workflow/` 本机指针与证据；本机 AI 工具/编辑器/IDE 目录 `.workbuddy/`/`.opencode/`/`.claude/`/`.cursor/`/`.codex/`/`.gemini/`/`.qwen/`/`.pi/`/`.agents/`/`.continue/`/`.aider*`/`.windsurf/`/`.factory/`/`.roo/`/`.crush/`/`.amp/`/`.cline/`/`.codebuddy/`/`.kiro/`/`.goose/`/`.openhands/`/`.zed/`/`.pochi/`/`.antigravity/`/`.command-code/`/`.droid/`/`.kimi/`/`.openclaw/`/`.aider-desk/`/`.clinerules/`/`.copilot/`/`.dsh/`/`.vscode/`/`.idea/`；OS 杂项 `.DS_Store`/`Thumbs.db`；不覆盖原有内容；旧受管段自动升级；已有无标记 `.workflow/` 规则不重复写）；共享产物（`docs/**`、`_index/`、`docs/development/*-development-conventions.md`、`AGENTS.md`）必须入库；完整规范见 `docs/团队AI研发工作流-配置说明.md`「`.gitignore` 规范」。
- **新电脑/新开发切入（不重跑接入）**：clone 文档仓后（代码仓本机已有给 `--local`；没有给 `--remote` 由脚本确认后 clone），跑 `layout_setup.py join --repo <docs-repo> --role be|fe --local <代码仓目录> [--business <id>]` 或 `join --repo <docs-repo> --role be|fe --remote <url> [--local <clone 目标目录>] [--confirm-clone]`；写 `.workflow/local-repos.json` 与代码仓 `.workflow/local-docs.json`，并在代码仓补 Phase 0.9 开发规范（`docs/development/`，已有不覆盖）与 `AGENTS.md` 文档仓指针；若共享 `团队配置.md` / `workflow.config.json` 未登记该角色 remote 则补写 remote（只 remote、不写本机路径，提示确认后提交）；不重新提问；脚本比对 remote / 代码仓 `origin` 与登记 remote，不一致报 `REMOTE_MISMATCH` 拒绝，确认后加 `--force`；未确认 clone 返回 `CLONE_CONFIRMATION_REQUIRED`（展示目标路径），确认后加 `--confirm-clone`；`NOT_ONBOARDED` 表示文档仓未接入，走正常接入。
- 只有远程 URL → `layout_setup.py plan` 展示 clone 目标并**询问用户确认**；确认后 `apply --confirm --confirm-clone` clone（默认同级目录或 `--be-local/--fe-local` 指定）并写入本地文件继续 Phase 0.9；拒绝用 `--skip-clone` 登记 remote metadata + 风险继续。
- **git 地址（remote URL）必须问**：无论本机是否已有代码仓目录，都要逐仓向用户确认 git 地址（本机仓可只读 `git remote get-url origin` 展示后让用户确认）；禁止从 git 历史/旧提交（如 `workflow.config.json`、旧 `团队配置.md`）、目录名、账号拼 URL，也禁止用 `git ls-remote` 猜测/拼凑未提供的 remote（用户明确给出的 URL 可用它验证可达性）；用户明确该侧无远程（纯本地仓）才记 N/A（共享配置写 `N/A（未提供 git 地址…）`，不写空 `remote: ""`），并提示多机无法 clone/remote 校验。
- 无该侧/未检出留空或省略（N/A）；同仓两侧填同一路径；不覆盖已有非空/用户自定义值。
- 布局脚本额外写 `## 文档仓布局`（mode/project/docs_root/docs_repo_remote）；代码仓（A 的 BE/FE、B 的 FE）`AGENTS.md` 写 `team-workflow-docs-pointer` 段（remote URL + 本仓开发规范路径 + `.workflow/local-docs.json` 本机路径说明 + 接入状态判定提示）。
- **多人状态查询与共享 AGENTS 纪律**：只读 `python3 <skill>/scripts/layout_setup.py status --repo <代码仓或文档仓>` 一次看清 `remote_registered`（共享登记）、`committed_onboarded`（HEAD 已提交、别人 pull 可见）/`worktree_onboarded`（仅当前工作区）、`local_bound`（本机已写 `.workflow/local-docs.json`）。共享 `AGENTS.md` 禁止写「本机无代码仓/某角色暂未接入」等单机状态；本机 join 不回改共享 `AGENTS.md` 的本机描述。

## 按当前机器实际可用性处理

- 只检出/存在一侧仓（如前端机器无后端仓）时，另一侧缺失或目录不存在直接标 N/A 跳过，不报错、不阻断、不要求同机双仓。
- **同仓**（BE+FE 或代码+docs 同一仓）：同一个本地目录 → 在 `docs/development/` 同时/分别落适用侧的 `backend-development-conventions.md`、`frontend-development-conventions.md`，仓根 `AGENTS.md` 同时链接适用的一份或两份；只存在一侧则只落该侧，另一侧标 N/A。
- **分仓**：分别确认 BE、FE 本地目录 → 各仓只落对应规范并只建对应链接；不存在的一侧标 N/A。
- **仅远程 URL 且用户拒绝 clone/未 clone/无法提供本地路径**：记录“开发规范未建（缺本地路径/未 clone）”风险并继续，不阻断；保留 remote URL metadata，后续可 `layout_setup.py` 重新确认 clone 或手填本地路径重跑 Phase 0.9；不凭空写远程仓。

## 每仓落地

1. 从 `core/templates/后端开发规范模板.md` / `core/templates/前端开发规范模板.md` 用 `python3 <skill>/scripts/template_sync.py seed --template backend-development-conventions|frontend-development-conventions --dest <仓>/docs/development/<backend|frontend>-development-conventions.md --confirm` 复制到 `docs/development/`（写 provenance；已有不覆盖），按实际填技术栈/构建测试 lint/PR CI review 命令/目录边界/安全 DoD/已知坑；“代码质量/审查清单”链接用 **docs 仓 remote URL**（如 `https://github.com/<org>/<docs-repo>/blob/main/<docs_root>/docs/quality/代码质量标准.md`），禁止写跨仓相对路径；已有增量更新不覆盖定制。后续用 `template_sync.py check --repo <仓>` 检查源模板漂移（`update --confirm` 只更新未改动副本，不覆盖定制；旧无 provenance 文件先 `adopt --repo <仓>` 预览、`--confirm` 迁入受管，保留定制正文）。
2. 仓根 `AGENTS.md` 增/改链接指向已落地的开发规范文件（不覆盖已有其它链接/约定），无则建最小导航；模式 A/B 拆分代码仓同时写 `team-workflow-docs-pointer` 文档仓指针（`layout_setup.py apply` 自动完成）。
3. 规范留代码仓，**不复制进共享 docs 仓**，通用质量规范仍放 `docs/quality/`。
4. 后续由 `phper666-teamflow-tech-design` §3.8 引用核对、`phper666-teamflow-implement-discipline` 读取执行；变化回 Phase 0.9 更新。
5. 可选：方案 A 将确认后的**仓库标识/相对信息**回填 `workflow.config.json` 的 `code_repos`（不要提交机器相关本地绝对路径）。
