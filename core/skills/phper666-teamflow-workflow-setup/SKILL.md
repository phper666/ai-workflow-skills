---
name: phper666-teamflow-workflow-setup
metadata.source: https://github.com/phper666/ai-workflow-skills
description: 把任意项目（新项目或已有项目）接入"团队 AI 研发工作流"。当用户说"给这个项目接入研发工作流"、"初始化项目流程"、"搭建共识/契约文档结构"、"登记团队角色"、"配置待确认项载体（Q-items）"、"接入 workflow"、"这个项目要跑共识到契约的流程"时使用。接入完成后项目可立即开始跑共识文档→扫描→待确认闭环→契约→技术方案→实现纪律→交付核验→变更传播→沉淀的全流程。项目已接入过时，重跑本 skill 只会更新配置（幂等），不会破坏已有文档。边界：只做工作流层接入（模板/规则编号/Q-items/角色登记）；工程基线（git/脚手架/测试框架）检查与初始化归 phper666-teamflow-tech-design 工程基线三问，不在此重复。
---

# 项目接入 AI 研发工作流

把任意项目接入 15 环节研发工作流：需求探索 → 共识 → 发布基线 → 扫描 → 待确认闭环 → 评审 → 拆解 → 契约 → 复核 → 澄清 → 技术方案（判级+工程基线三问）→ 实现纪律 → 交付核验 → 变更传播 → 沉淀。本 skill 只做一次性接入（模板、规则索引、载体、角色、导航）；日常动作由其它 skill 承担。

## 执行前

1. 检查是否已接入：`AGENTS.md` 含工作流导航段，或存在 `docs/spec/团队配置.md`。
2. 已接入 → 按重跑模式更新配置（见下），不重复创建模板。
3. 问清两个问题（用户已指定则跳过）：
   - **Q-items 载体平台**：按团队现有 PM 载体选择（检测与候选清单见 `adapters/setup.md`；用户指定优先）
   - **团队角色账号**：谁是什么角色（PM/BE/FE/QA），有账号信息用于自动挂载问题

## Phases

### Phase 0.5：全局就位检查（安装时自动，用户零手动复制）

缺失则询问后加载（**写入全局配置前必须询问用户**）：

1. **全局 AGENTS.md**（canonical `~/.agents/AGENTS.md`，无则创建；各平台入口由平台同步工具/安装器维护为 symlink）：
   - 无 `<!-- team-workflow` 段 → 询问"加载团队流程全局模板？（Y/n）" → 将 `ai-workflow-skills/templates/AGENTS.global.md` 全文追加（或写入空文件）
   - 有段但版本号 < 模板版本（`templates/AGENTS.global.md` 的 begin 标记内版本）→ 提示"模板已更新"，询问是否替换段内容
   - 若本机有平台同步工具：改完 canonical 后按平台适配说明同步各平台入口（缺失入口自动建链/修链）
2. **平台专属调度层（可选增强）**：按当前 agent 平台的适配说明（`../../adapters/platform/<平台>.md`）检查/安装；平台专属模板见平台适配目录，通用平台跳过本步
3. **通用平台**：仅 1 生效——通用路由/守卫已在全局 AGENTS.md，平台专属调度层不进入通用流程

> 模板单一源 = `ai-workflow-skills/templates/`（git 版本化）；只做加载/替换，不改模板本体。仓库未 clone → 先 `git clone git@github.com:phper666/ai-workflow-skills.git`（或按 README 安装）。

### Phase 0.8：多业务文档仓 / 多仓布局检查（可选）

- 单项目/单业务仓库保持 `<repo>/docs/spec/团队配置.md` 单载体配置。
- 多业务共享文档仓（方案 A）：
  1. 文档仓根建 `workflow.config.json`（**只做路由元信息**，不复制载体）：
     ```json
     {"businesses":{"cxg":{"display_name":"CXG","docs_root":"cxg","aliases":["CXG"],"code_repos":{"be":"...","fe":"..."}}}}
     ```
  2. 每个业务目录 `<docs_root>/docs/spec/团队配置.md` 独立配置 `platform/ticket 载体/q-item 载体/roles/status_map`（唯一载体事实源）；
  3. 工单策略可选写 `product_ticket/subtasks/close_ticket`（缺省 confirm/confirm/never，close 固定 never）；业务解析/白名单用 `scripts/workflow_config.py`，工单拆解用 `scripts/ticket_ai.py`；脚本校验加 `--scope <business>`；
  4. 根 `workflow-index.py build` 生成 `_index/`；代码仓（BE/FE）开发规范按 **Phase 0.9** 落地；
  5. staging BUG 修复走 `phper666-teamflow-bugfix`，不强制四件套。

### Phase 0.9：代码仓开发规范落地（项目接入时一次；BE/FE 代码仓通用）

- **触发时机**：`phper666-teamflow-workflow-setup` 接入/初始化时，对每个 BE/FE 代码仓执行一次；**不是每个需求重复**。方案 A 从 `workflow.config.json` 的 `code_repos` 获取仓库列表；单项目/未登记时向用户询问 BE/FE 代码仓路径。
- **每个代码仓执行**：
  1. 仓根 `AGENTS.md` 增加/更新链接，指向 `docs/development/backend-development-conventions.md`（BE）或 `docs/development/frontend-development-conventions.md`（FE）；无 `AGENTS.md` 则创建最小导航；
  2. 从 `core/templates/后端开发规范模板.md` / `前端开发规范模板.md` 复制到该代码仓 `docs/development/`，按仓库实际填写技术栈、构建/测试/lint/PR CI review 命令、目录边界、安全/DoD、已知坑；已有规范增量更新，不覆盖项目定制；
  3. 规范留在各自代码仓，**不复制进共享 docs 仓**；跨项目通用质量规范仍放 docs 仓 `docs/quality/`。
- **后续只读取/引用**：`phper666-teamflow-tech-design` 在 Design Review §3.8 引用并核对命令；`phper666-teamflow-implement-discipline` 读取并执行；代码仓技术栈/命令变化时回 Phase 0.9 更新规范。

### Phase 1：环境检测

按当前会话工具与团队现有 PM 载体决定载体（**Q-items 载体 = 团队现有 PM 平台，推广阻力最小**；各载体检测规则、支持能力与初始化方式见 `adapters/setup.md` 与 `adapters/README.md`）：
- 用户明确指定 → 指定优先于检测；
- 载体地址与角色映射写入 `docs/spec/团队配置.md`（不存在则创建）。

**项目载体段写入格式**（`docs/spec/团队配置.md` 必须含结构化「项目载体」段）：

```markdown
## 项目载体
- platform: <平台枚举值，见 adapters/carrier/README.md>
- ticket 载体: { idType: <平台载体标识类型>, id: "<标识>" }
- q-item 载体: { idType: <同上>, id: "<标识>" }
```

- `platform` 用统一枚举值；`idType` 表示载体标识类型（各平台枚举见 `adapters/setup.md`）。
- 存量旧格式（直接写平台+清单 guid）无需强迁，新接入按新格式写。

### Phase 1.5：可选自动检查配置（可跳过，不影响接入/流程）

> 工具检查是可选质量检查，不是流程门禁；不配置/不安装/无 runtime 不影响接入完成，只记录“未配置/未验证风险”。客户要硬门禁可自行在 CI/提交后钩子调用 `phper666-teamflow-implement-discipline/scripts/toolchain` 退出码（本流程不接 CI）。合约见 `phper666-teamflow-implement-discipline/references/tool-capabilities.md`，provider/安装建议见 `phper666-teamflow-implement-discipline/references/tool-providers.md`。

1. **问用户怎么选**（人话+例子：每项给一句“它防什么”，不出现 strict/advisory/manual 内部词）：
   - `[1] 使用推荐默认配置`：`lint=eslint`、`typecheck=tsc`、`code_review=ocr`、`security_scan=semgrep`（非 JS/TS 按项目栈替换等价默认）；先检测项目已有工具/依赖/脚本（如 eslint/tsc devDeps、`npm run lint`）→ **已有就复用**；写默认配置到 `docs/spec/tools.json`（不自动安装）；缺失工具再单独问 `[安装缺失工具] / [先跳过缺失项]`，可只装部分/跳过全部。
   - `[2] 自定义`：逐项选 `[用默认] / [填项目已有命令] / [暂不配置]`（可只配 1–2 项）；只问“跑什么命令 + 结果默认看退出码（0 通过/非 0 有问题）”，JSON 解析放高级选项。
   - `[3] 先不配置，继续流程`（默认）：不写/不改 `tools.json`，记录“工具检查未配置（未验证风险）”；后续可补。
2. **仅用户选择安装时**：展示命令、安装位置（项目本地优先）、网络/权限/登录要求，用户确认后执行（AI 可代跑或用户自行）；**不自动安装、不自动 sudo、不循环重试**；失败给错误+手动命令/替代工具；装后重新 detect 记录实际 provider/version（装过≠可用）。
3. **写 `docs/spec/tools.json`**：模板 `templates/tools.json`；已有先读只更新变化项，**保留用户自定义 provider/命令**；只写已配置能力（可缺省）；`security_scan` 若配置须绑定可用 provider/等价工具；密钥/Token 走环境变量不写入；外部 CI 只在 `团队配置.md` 或记录备注，不接 CI API、不改 CI。
4. **校验/冒烟（仅当有配置时 best-effort）**：`sh <skill>/scripts/toolchain runtime`；`sh <skill>/scripts/toolchain validate --config docs/spec/tools.json`；`sh <skill>/scripts/toolchain preflight --config docs/spec/tools.json --level security_sensitive`（输出 `resolved / blocked / not_required / not_configured`）。exit 2/3、缺工具/runtime/能力未配置 → 如实记录原因/未验证风险，不阻断接入、不要求清零、不可伪造 pass；配置了 `security_scan` 运行发现问题不得静默忽略（记录处置或风险责任人）。
5. **后续补装/补配置（只重跑本 Phase）**：读已有 `tools.json` → 检测工具/脚本/provider 状态（可用（复用）/ 已配置未安装 / 未配置）→ 用户选补哪项（可只补 1 个）或补配命令 → 安装确认 → detect → 更新对应 provider/版本/状态，不覆盖已有自定义、不改旧记录；用户手动装了工具则 detect 识别并询问是否绑定；下次实现自动生效。
6. **产出**：`docs/spec/tools.json`（若配置）+ 工具状态摘要（已配置/未安装/未配置/外部 CI 备注）；即使什么都没配也可完成接入，收尾提示仍正常给出。

### Phase 2：目录与模板来源

**不复制模板到项目**（模板单一源 = skill 仓库）。只建目录，生成文档时从对应 skill references 读取：

| 生成什么 | 模板来源（只读，不复制） |
|:---|:---|
| 共识文档 | `phper666-teamflow-consensus-doc/references/模板-共识文档.md` |
| 变更摘要 | `phper666-teamflow-change-propagation/references/模板-变更摘要.md` |
| 契约文档 | `phper666-teamflow-story-to-contract/references/api-contract-template.md` |
| QA 验收用例矩阵 | `phper666-teamflow-story-to-contract/references/qa-test-cases-template.md` |
| 代码质量标准/审查清单 | `templates/代码质量标准模板.md`、`templates/代码审查清单模板.md` |
| 代码仓 BE/FE 开发规范（放各自代码仓，不在 docs 仓） | `core/templates/后端开发规范模板.md`、`core/templates/前端开发规范模板.md` |

```
mkdir -p docs/spec docs/api docs/qa docs/quality
```

团队自定义模板 → 改对应 skill 的 references（git 推送即同步），项目内不维护副本；存量旧复制模板可删除。项目已有文档约定（`docs/`/wiki）→ 遵循已有约定，只补缺失文件，不重构已有结构。

### Phase 3：规则索引

创建 `docs/spec/规则索引.md`：登记表（编号/规则摘要/所属模块/共识文档版本/状态），编号从 `CON-R-{需求标识}-{序号}` 起（如 `CON-R-m1-001`、`CON-R-login-001`；存量 `CON-R001` 历史编号不重排）。已接入跳过；存量项目从可识别规则开始登记并标来源。

### Phase 4：Q-items 载体配置

按 Phase 1 载体初始化（字段映射/细节见 `phper666-teamflow-consensus-scan/references/载体适配.md` 与 `adapters/setup.md`；通用字段：编号/问题/优先级/待确认角色/创建人/共识版本/章节/规则编号/状态/回答/回写位置/复核人/创建时间）：
- 各 PM 载体的建表/建清单/自定义字段/状态选项/工具映射与降级方式按 `adapters/setup.md` 和对应 carrier adapter 执行；
- 载体地址写入 `docs/spec/团队配置.md` 的「项目载体」段（`platform` + `ticket 载体` / `q-item 载体` 各 `{idType, id}`；新接入按结构化段写）。

### Phase 4.5：状态就绪检查

载体建好后必检（清单见 `phper666-teamflow-consensus-scan/references/载体适配.md` 状态就绪检查章节；各载体状态初始化命令见 `adapters/setup.md`）：
- **统一 6 态模板**：`Backlog → Todo → In Progress → Verify → Done` + `Blocked`；**ticket**：完整走 6 态；**Q-items 映射**：open=Todo、answered=Verify、closed=Done，Blocked 对 q-item 同样有效，复核不通过 Verify→Todo 打回
- 按 `adapters/setup.md` 执行当前载体的状态就绪检查与补齐（无法自动补时明确告知用户配置后重跑本阶段）；
- 结果写入 `docs/spec/团队配置.md` 的 status_map（抽象状态 → 载体实际状态名/guid），供 `phper666-teamflow-consensus-scan` 闭环使用。

### Phase 5：角色账号登记

在 `docs/spec/团队配置.md` 建角色映射段：

```yaml
roles:
  pm:   { name: 赵六, account: <可选，用于自动挂载> }
  be:   { name: 张三, account: ... }
  fe:   { name: 李四, account: ... }
  qa:   { name: 王五, account: ... }
```

- 不知道账号 → 只记名字，挂载退化为“指定人名”；中途加入/换角色 → 直接编辑文件增改一行，不重跑 skill
- **角色管归属，需求标识管唯一性（分离）**：角色 `name`=归属（问题挂载/影响清单责任人），需求标识=唯一性（文档名/规则编号）；新角色加入只配角色，不改已有需求文档名；团队配置只登记“角色 | name | 负责需求”，唯一性由需求标识保证
- 供 `phper666-teamflow-consensus-scan`（问题自动挂载）与 `phper666-teamflow-change-propagation`（影响清单指派）使用

### Phase 5.5：合并模式配置（PR 合并模式两级表）

在 `docs/spec/团队配置.md` 加「合并模式」两级表，供 `phper666-git-pr` 读取：

```
合并模式（项目级默认）：
| 项目 | 默认模式 | 说明 |
|:-----|:---------|:-----|
| <项目名> | full/semi/manual | 不配则默认 full |

合并模式（需求级覆盖，可选）：
| 项目 | 需求标识 | 模式 | 说明 |
|:-----|:---------|:-----|:-----|
| <项目名> | <m1/login> | full/manual | 覆盖项目默认 |
```

查找顺序：**需求级覆盖 > 项目级默认 > 问用户**。三模式语义：full（AI 提 PR + AI 自己 merge）/ semi（AI 提 PR + 等人工 approve + AI 检测合并）/ manual（AI 提 PR + 人工全权 merge + AI 检测合并）；检测合并在 semi/manual 都要（merge 非 AI 自做时无法自知），full 不需要。切换模式 = 改这里一行，不改 skill 代码。

### Phase 5.6：评审机制配置（技术方案评审两级表）

在 `docs/spec/团队配置.md` 加「评审机制」两级表，供 `phper666-teamflow-tech-design` 读取（决定 gate/self-check/review/review-auto）：

初始化时列模式让用户选（不选默认 self-check）：`self-check`（AI 自查通过即 frozen，不打扰；solo/小团队）/ `review`（先给用户/指定人 review 再 frozen，不表态阻塞）/ `review-auto`（先给用户 review 给选项 A/B/C，跳过则 AI 自查冻结；不阻塞也不黑盒，推荐）/ `gate`（正式 Gate 评审，评审记录留痕；多人团队）。review-auto 交互：draft → AI 问 `[A]通过（冻结）/[B]要改（用户列问题→AI 修订→再看→确认才冻结）/[C]跳过（AI 自查通过则冻结）`；只有用户明确选 C 才降级 AI 自查，不默认跳过。

```
评审机制（项目级默认）：
| 项目 | 默认模式 | 说明 |
|:-----|:---------|:-----|
| <项目名> | gate/self-check/review/review-auto | 不配则默认 self-check |

评审机制（需求级覆盖，可选）：
| 项目 | 需求标识 | 模式 | 说明 |
|:-----|:---------|:-----|:-----|
| <项目名> | <m1/login> | gate/review/review-auto | 覆盖项目默认 |
```

查找顺序：**需求级覆盖 > 项目级默认 > 默认 self-check**。语义详见 `docs/团队AI研发工作流-配置说明.md`；切换模式 = 改一行。

### Phase 5.7：worktree 模式配置（分支开发工作区两级表）

在 `docs/spec/团队配置.md` 加「worktree 模式」两级表，供 `phper666-git-worktree` 读取：

初始化列模式让用户选（不选默认 auto）：`auto`（多需求并行/持续开发→worktree；单文件单 commit 小修→主目录直切，完事回 main，默认）/ `always`（所有分支开发一律 worktree）/ `manual`（不用 worktree，主目录切分支，收尾必须回 main）。

```
worktree 模式（项目级默认）：
| 项目 | 默认模式 | 说明 |
|:-----|:---------|:-----|
| <项目名> | auto/always/manual | 不配则默认 auto |

worktree 模式（需求级覆盖，可选）：
| 项目 | 需求标识 | 模式 | 说明 |
|:-----|:---------|:-----|:-----|
| <项目名> | <m1/login> | always/auto | 覆盖项目默认 |
```

查找顺序：**需求级覆盖 > 项目级默认 > 默认 auto**。配套纪律（所有模式）：收尾回 main（防新会话加载错分支）+ ticket Done 三重门清理 worktree（防目录爆炸），见 `phper666-git-worktree`「收尾纪律」。模式切换交互按配置说明「模式切换交互」三分流（了解→讲解；目标明确→确认后改；目标模糊→列选项）。

### Phase 6：导航与实现管道落地

在项目 `AGENTS.md`（无则创建）写工作流段，**用 `<!-- team-workflow:begin/end -->` 标记包裹**。项目段只写接入标记+项目专属信息，**不复制管道全文**（管道单一源 = 全局模板 `templates/AGENTS.global.md`，安装时加载到全局 AGENTS.md）：

```markdown
<!-- team-workflow:begin -->
## AI 研发工作流（已接入）

- 流程定义见全局 AGENTS.md `team-workflow` 段（ai-workflow-skills 模板 v24+）；未加载全局模板 → 跑 phper666-teamflow-workflow-setup 或按 README 加载
- 文档地图：docs/spec/（共识、规则索引、团队配置、可选工具配置 tools.json、变更摘要）、docs/api/（契约）、docs/qa/（QA 测试用例/验收矩阵）、docs/quality/（代码质量标准/审查清单）、docs/design/（Design Review 文档）、docs/prd/（需求）、docs/prototype/（原型）、docs/ui/（UI 规范）、docs/lessons/（经验，检索/沉淀见 phper666-teamflow-lesson-deposit）
- 载体：Q-items 见 docs/spec/团队配置.md；可选工具检查配置见 docs/spec/tools.json（未配置/未验证风险会记录）
- 设计与评审（Design-first，v24+）：所有产品需求必产共识/契约/QA/Design Review 四件套；新需求统一使用 `phper666-teamflow-tech-design/references/design-review-template.md`（含流程图/数据库表字段设计/API 接口与数据结构/依赖服务与上下游）；技术评审通过/文档 frozen 后再冻结契约；开发前 Design Review 文档与契约均须 frozen；外部接口已固定可 Contract-first
- 项目专属：<红线/约定，按项目补充>
<!-- team-workflow:end -->
```

写入规则（幂等+可回滚）：已有 `team-workflow` 标记 → 只替换标记内内容（更新不追加）；无标记 → 末尾追加标记段，不动已有内容；若发现旧版未标记导航段（标题「AI 研发工作流（已接入）」）或旧版含完整管道段的标记段 → 替换为新项目段；可回滚：删除标记段即完整移除。存量项目若含完整管道段（v1 早期格式）→ 替换为项目段；全局加载 `AGENTS.global.md` 模板（写入前向用户确认）。

### Phase 7：存量模式（--existing 或项目已有存量文档）

不重写存量文档（索引标注“未纳入流程”），从下一个新需求开始走流程；已有规则从可识别处登记编号并标来源；明确告知用户存量按“增量接入”处理，历史欠账不回流。

## 产出确认

完成后向用户汇报：文档目录（`docs/spec/`、`docs/api/` 已建；模板不复制，生成时读 references）；规则索引起始编号；Q-items 载体（平台+地址）；**可选自动检查状态**（`docs/spec/tools.json` 配置项及 runtime/validate/preflight 摘要，或“未配置（未验证风险，可后续补配）”；外部 CI 仅备注；未配置不影响接入完成）；角色映射（缺账号标注）；AGENTS.md 导航位置；下一步建议（通常从第一个共识文档开始）。

**接入完成提示（收尾必说）**：告知用户——「接入完成。现在你可以说：'给 XX 模块建立 XX 需求的共识文档' 开始第一个需求；想跟着教程跑，说'带我跑一遍快速上手'（见 docs/快速上手.md）。」

## 纪律

- **幂等**：重跑只更新配置，不重建模板、不覆盖已有文档、不产生 -v2 副本；AGENTS.md 段靠 `team-workflow` 标记去重（有标记替换、无标记追加）；`docs/spec/tools.json` 重跑保留用户自定义 provider/命令，只补变化项
- 接入只写接入配置文件（含 `docs/spec/tools.json`，若选择配置），**不碰**项目业务代码和已有业务文档
- 工具缺失/缺 runtime/未配置/preflight exit 2/3/外部 CI 未确认 → 如实记录未验证风险后继续接入，不得阻断、不得伪造 pass、不得自动安装（安装必须用户确认）
- 载体选定尽量不变；确需更换只迁移 Q-items 数据（共识/契约在 git/wiki 不受影响），流程逻辑不变
