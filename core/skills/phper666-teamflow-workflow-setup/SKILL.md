---
name: phper666-teamflow-workflow-setup
metadata.source: https://github.com/phper666/ai-workflow-skills
description: 把任意项目（新项目或已有项目）接入"团队 AI 研发工作流"。当用户说"给这个项目接入研发工作流"、"初始化项目流程"、"搭建共识/契约文档结构"、"登记团队角色"、"配置待确认项载体（Q-items）"、"接入 workflow"、"这个项目要跑共识到契约的流程"时使用。接入完成后项目可立即开始跑共识文档→扫描→待确认闭环→契约→技术方案→实现纪律→交付核验→变更传播→沉淀的全流程。项目已接入过时，重跑本 skill 只会更新配置（幂等），不会破坏已有文档。边界：只做工作流层接入（模板/规则编号/Q-items/角色登记）；工程基线（git/脚手架/测试框架）检查与初始化归 phper666-teamflow-tech-design 工程基线三问，不在此重复。
---

# 项目接入 AI 研发工作流

把任意项目接入 15 环节研发工作流；本 skill 只做一次性接入（模板、规则索引、载体、角色、导航），日常动作由其它 skill 承担。

## 执行前

1. 检查是否已接入：`AGENTS.md` 有工作流导航段，或存在 `docs/spec/团队配置.md`。已接入走重跑模式更新配置，不重复建模板。
2. 问清两个问题（已指定则跳过）：**Q-items 载体平台**（按团队现有 PM 载体选，见 `adapters/setup.md`）；**团队角色账号**（PM/BE/FE/QA，可用于自动挂载）。

## Phases

### Phase 0.5：全局就位检查（安装时自动）

缺失时先询问再写入（**写入全局配置前必须询问用户；加载前必须按 `AGENTS.global.md` 版本校验**）：
1. **全局 AGENTS.md**（canonical `~/.agents/AGENTS.md`，无则建；各平台入口由安装器/同步工具维护 symlink）：
   - 无 `<!-- team-workflow` 段 → 询问后追加 `ai-workflow-skills/core/templates/AGENTS.global.md` 全文；
   - 版本 < `core/templates/AGENTS.global.md` begin 版本 → 提示并询问是否替换；
   - 有平台同步工具：改 canonical 后同步入口（缺失自动建链/修链）。
2. **平台专属调度层（可选增强）**：按 `../../adapters/platform/<平台>.md` 检查/安装；有幂等同步脚本按其执行；通用平台跳过。
3. **通用平台**：仅步骤 1 生效（路由/守卫已在全局 AGENTS.md）。

> 模板单一源 = `core/templates/`（git 版本化）；只加载/替换不改模板本体。仓库未 clone → 先 `git clone git@github.com:phper666/ai-workflow-skills.git`（或按 README 安装）。

### Phase 0.8：多业务文档仓 / 多仓布局检查（可选）

- 单项目/单业务仓：保持 `<repo>/docs/spec/团队配置.md` 单载体配置。
- 多业务共享文档仓（方案 A）：根 `workflow.config.json` 只放路由元信息（示例 `{"businesses":{"cxg":{"display_name":"CXG","docs_root":"cxg","aliases":["CXG"],"code_repos":{"be":"...","fe":"..."}}}}`）；每业务 `<docs_root>/docs/spec/团队配置.md` 独立配 `platform/ticket 载体/q-item 载体/roles/status_map`（唯一载体事实源）。
- 工单策略可选 `product_ticket/subtasks/close_ticket`（缺省 confirm/confirm/never，close 固定 never）；解析/白名单 `scripts/workflow_config.py`，拆解 `scripts/ticket_ai.py`；校验加 `--scope <business>`。
- 根 `workflow-index.py build` 生成 `_index/`；BE/FE 规范按 **Phase 0.9**；staging BUG 走 `phper666-teamflow-bugfix`（不强制四件套）。

### Phase 0.9：代码仓开发规范落地（项目接入时一次；BE/FE 通用）

- **触发**：`phper666-teamflow-workflow-setup` 接入时对每个 BE/FE 仓执行一次（非每需求重复）；完整流程见 `references/code-conventions-sop.md`。
- **本地路径（不猜、不自动 clone，必须按以下优先级）**：优先 `docs/spec/团队配置.md` 的 `## 代码仓本地路径`（`be/fe.local_path`，支持 `~`、`${ENV_VAR}`/`$ENV_VAR` 与相对 docs 根路径）；其次 `workflow.config.json` 的 `code_repos`；否则问本地 checkout 路径（已有非空/自定义值不覆盖）：
  ```yaml
  ## 代码仓本地路径
  - be: { local_path: "${BE_REPO_PATH}" }
  - fe: { local_path: "${FE_REPO_PATH}" }
  ```
- **落点（必须按以下执行）**：
  - 只存在一侧仓 → 另一侧标 N/A 跳过，不报错不阻断。
  - **同仓**（BE+FE 或代码+docs）：同一目录落 `backend-development-conventions.md` / `frontend-development-conventions.md`，仓根 `AGENTS.md` **同时链接**；**分仓**各仓只落对应规范并只建对应链接。
  - **每仓**：从 `core/templates/` 的 `后端开发规范模板.md` / `前端开发规范模板.md` 复制到 `docs/development/`；填技术栈/构建测试 lint/PR CI review/目录边界/安全 DoD/已知坑，附“代码质量/审查清单”链接（不写死个人绝对路径）；规范留代码仓，**不复制进共享 docs 仓**。
  - 后续由 `phper666-teamflow-tech-design` §3.8 核对、`phper666-teamflow-implement-discipline` 执行；remote/未 clone/无路径记“开发规范未建”风险继续，不阻断；方案 A 可回填 `code_repos`（不提交机器绝对路径）。

### Phase 1：环境检测

按当前会话工具与团队现有 PM 载体决定载体（**Q-items 载体 = 团队现有 PM 平台，推广阻力最小**；检测/能力/初始化见 `adapters/setup.md`、`adapters/README.md`）：
- 用户明确指定 → 优先于检测；
- 载体地址与角色映射写入 `docs/spec/团队配置.md`（不存在则创建）。

**项目载体段写入格式**（`docs/spec/团队配置.md` 必须含结构化「项目载体」段）：

```markdown
## 项目载体
- platform: <平台枚举值，见 adapters/carrier/README.md>
- ticket 载体: { idType: <平台载体标识类型>, id: "<标识>" }
- q-item 载体: { idType: <同上>, id: "<标识>" }
```

- `platform` 用统一枚举值；`idType` 表示载体标识类型（枚举见 `adapters/setup.md`）。
- 存量旧格式（平台+清单 guid）无需强迁，新接入按新格式写。

### Phase 1.5：可选自动检查配置（可跳过，不影响接入/流程）

> 可选质量检查，非流程门禁；不配置/无 runtime 只记未验证风险，不阻断接入。细则见 `references/tool-config-sop.md`；合约 `phper666-teamflow-implement-discipline/references/tool-capabilities.md`，provider 见 `phper666-teamflow-implement-discipline/references/tool-providers.md`；客户硬门禁可调 `phper666-teamflow-implement-discipline/scripts/toolchain` 退出码（不接 CI）。
1. 选 `[1] 推荐默认`（eslint/tsc/ocr/semgrep，非 JS/TS 换等价；已有 `npm run lint` 等复用；缺工具再问安装/跳过）/ `[2] 自定义`（可只配部分；0 通过/非 0 有问题）/ `[3] 先不配置`（默认；不改 `tools.json`，记风险可补）。安装仅用户确认后；**不得自动安装/sudo/循环重试**，装后 detect 记 provider/version。
2. 写 `docs/spec/tools.json`：模板 `core/templates/tools.json`；保留用户自定义，只写已配置能力；`security_scan` 须绑定可用 provider；密钥走环境变量；外部 CI 仅在 `团队配置.md`/记录备注，不接 CI API。
3. 校验（有配置时 best-effort）：`sh <skill>/scripts/toolchain runtime`、`sh <skill>/scripts/toolchain validate --config docs/spec/tools.json`、`sh <skill>/scripts/toolchain preflight --config docs/spec/tools.json --level security_sensitive`（输出 `resolved / blocked / not_required / not_configured`）；exit2/3/缺工具/runtime/未配置记风险，**不阻断接入、不得清零/伪造 pass**；`security_scan` 发现不得静默忽略；补配/补装只重跑本 Phase，产出 `tools.json`（若配置）+ 状态摘要。

### Phase 2：目录与模板来源

**除下方 seed 与 Phase 0.9 开发规范外，其余模板不复制**（单一源 = skill 仓库）；只建目录，生成时读对应 references：

| 生成什么 | 模板来源（只读，不复制） |
|:---|:---|
| 共识文档 | `phper666-teamflow-consensus-doc/references/模板-共识文档.md` |
| 变更摘要 | `phper666-teamflow-change-propagation/references/模板-变更摘要.md` |
| 契约文档 | `phper666-teamflow-story-to-contract/references/api-contract-template.md` |
| QA 用例矩阵 | `phper666-teamflow-story-to-contract/references/qa-test-cases-template.md` |
| 代码质量/审查清单 | `core/templates/代码质量标准模板.md`、`core/templates/代码审查清单模板.md` |
| 代码仓 BE/FE 规范（放代码仓，不在 docs 仓） | `core/templates/后端开发规范模板.md`、`core/templates/前端开发规范模板.md` |

```
mkdir -p docs/spec docs/api docs/qa docs/quality
```

- **代码质量基线 seed**：各业务/项目 docs_root 下 `docs/quality/代码质量标准.md`、`docs/quality/代码审查清单.md` 缺失时从 `core/templates/` 对应模板复制生成（**已存在不覆盖**；多业务各业务 `<docs_root>/docs/quality/` 各自维护）；供 implement-discipline / tech-design / lesson-deposit 引用。
- 其余模板按需读 references；自定义模板改对应 skill references；存量旧复制可删；已有 docs/wiki 约定遵循已有，只补缺失。

### Phase 3：规则索引

创建 `docs/spec/规则索引.md`：登记表（编号/规则摘要/所属模块/共识文档版本/状态），编号从 `CON-R-{需求标识}-{序号}` 起（如 `CON-R-m1-001`、`CON-R-login-001`；存量 `CON-R001` 历史编号不重排）。已接入跳过；存量项目从可识别规则开始登记并标来源。

### Phase 4：Q-items 载体配置

按 Phase 1 载体初始化（字段映射见 `phper666-teamflow-consensus-scan/references/载体适配.md` 与 `adapters/setup.md`；通用字段：编号/问题/优先级/待确认角色/创建人/共识版本/章节/规则编号/状态/回答/回写位置/复核人/创建时间）：
- 建表/建清单/自定义字段/状态选项/工具映射与降级按 `adapters/setup.md` 和对应 carrier adapter 执行；
- 载体地址写入 `docs/spec/团队配置.md` 的「项目载体」段（`platform` + `ticket 载体` / `q-item 载体` 各 `{idType, id}`）。

### Phase 4.5：状态就绪检查

载体建好后必检（清单见 `phper666-teamflow-consensus-scan/references/载体适配.md`；初始化命令见 `adapters/setup.md`）：
- **统一 6 态模板**：`Backlog → Todo → In Progress → Verify → Done` + `Blocked`；**ticket** 走 6 态；**Q-items 映射** open=Todo、answered=Verify、closed=Done（Blocked 同样有效；复核不通过 Verify→Todo 打回）。
- 按 `adapters/setup.md` 执行检查与补齐（无法自动补时告知用户配置后重跑本阶段）；结果写入 `docs/spec/团队配置.md` 的 status_map（抽象状态 → 载体状态名/guid），供 `phper666-teamflow-consensus-scan` 闭环。

### Phase 5：角色账号登记

在 `docs/spec/团队配置.md` 建角色映射段：

```yaml
roles:
  pm:   { name: 赵六, account: <可选，用于自动挂载> }
  be:   { name: 张三, account: ... }
  fe:   { name: 李四, account: ... }
  qa:   { name: 王五, account: ... }
```

- 不知道账号 → 只记名字，挂载退化“指定人名”；角色变化直接编辑文件增改一行，不重跑 skill。
- **角色管归属，需求标识管唯一性**：角色 `name`=归属（挂载/影响清单责任人）；需求标识=唯一性（文档名/规则编号）；新角色加入只配角色不改已有文档名；只登记“角色 | name | 负责需求”。
- 供 `phper666-teamflow-consensus-scan`（问题挂载）与 `phper666-teamflow-change-propagation`（影响清单指派）使用。

### Phase 5.5–5.7：合并 / 评审 / worktree 模式配置（两级表）

在 `docs/spec/团队配置.md` 写三张两级表（项目级默认 + 可选需求级覆盖）；查找顺序：**需求级覆盖 > 项目级默认 > 默认/问用户**；完整表格/语义/切换交互见 `references/mode-tables.md` 与 `docs/团队AI研发工作流-配置说明.md`：
- **合并模式**（`phper666-git-pr` 读取）：默认 `full`；`full` / `semi` / `manual` 语义见参考；semi/manual 必须检测合并，full 不需要。
- **评审机制**（`phper666-teamflow-tech-design` 读取）：默认 `self-check`；`review` / `review-auto` / `gate` 见参考；`review-auto` 仅用户明确选 C 才自查冻结，**不得默认跳过**。
- **worktree 模式**（`phper666-git-worktree` 读取）：默认 `auto`；`auto` / `always` / `manual` 见参考；所有模式**必须**收尾回 main，ticket Done 三重门清理 worktree。

### Phase 6：导航与实现管道落地

在项目 `AGENTS.md`（无则创建）写工作流段，**必须用 `<!-- team-workflow:begin/end -->` 标记包裹**；项目段只写接入标记+项目专属信息，**不得复制管道全文**（单一源=`core/templates/AGENTS.global.md`，安装时加载到全局 AGENTS.md）：

```markdown
<!-- team-workflow:begin -->
## AI 研发工作流（已接入）

- 流程定义见全局 AGENTS.md `team-workflow` 段；未加载 → 跑 phper666-teamflow-workflow-setup 或按 README 加载
- 文档地图：docs/spec/（共识/规则索引/团队配置/tools.json/变更摘要）、docs/api/（契约）、docs/qa/、docs/quality/、docs/design/、docs/prd/、docs/prototype/、docs/ui/、docs/lessons/
- 载体：Q-items 见 docs/spec/团队配置.md；工具配置见 docs/spec/tools.json（未配置/未验证风险会记录）
- 设计与评审（Design-first）：所有产品需求必产共识/契约/QA/Design Review 四件套；新需求使用 `phper666-teamflow-tech-design/references/design-review-template.md`（含流程图/数据库表字段设计/API 接口与数据结构/依赖服务与上下游）；评审通过/frozen 后再冻结契约；开发前 Design Review 文档与契约均须 frozen；外部接口固定可 Contract-first
- 项目专属：<红线/约定，按项目补充>
<!-- team-workflow:end -->
```

写入规则（幂等+可回滚）：已有 `team-workflow` 标记 → 只替换标记内内容；无标记 → 末尾追加不动已有内容；旧版未标记导航段/完整管道段 → 替换为新项目段；删除标记段即完整移除；全局模板写入前必须向用户确认。

### Phase 7：存量模式（--existing 或项目已有存量文档）

不重写存量文档（索引标注“未纳入流程”），从下一个新需求开始走流程；已有规则从可识别处登记编号并标来源；明确告知用户按“增量接入”处理，历史欠账不回流。

## 产出确认

完成后向用户汇报：文档目录（`docs/spec/`、`docs/api/` 已建；模板不复制）；规则索引起始编号；Q-items 载体（平台+地址）；**可选自动检查状态**（`docs/spec/tools.json` 及 runtime/validate/preflight 摘要，或“未配置（未验证风险，可后续补配）”；外部 CI 仅备注）；角色映射（缺账号标注）；AGENTS.md 导航位置；下一步建议（通常从第一个共识文档开始）。

**接入完成提示（收尾必说）**：告知用户——「接入完成。现在你可以说：'给 XX 模块建立 XX 需求的共识文档' 开始第一个需求；想跟着教程跑，说'带我跑一遍快速上手'（见 docs/快速上手.md）。」

## 纪律

- **幂等**：重跑只更新配置，不重建模板、不覆盖已有文档、不产生 -v2 副本；AGENTS.md 段靠 `team-workflow` 标记去重（有标记替换、无标记追加）；`docs/spec/tools.json` 重跑保留自定义 provider/命令，只补变化项。
- 接入只写接入配置/文档（含 `docs/spec/tools.json`，若选择配置），**不碰**业务代码和已有业务文档。
- 工具缺失/缺 runtime/未配置/preflight exit 2/3/外部 CI 未确认 → 记录未验证风险后继续；不得阻断、不得伪造 pass、不得自动安装（安装需用户确认）。
- 载体选定尽量不变；确需更换只迁移 Q-items 数据（共识/契约不受影响），流程逻辑不变。
