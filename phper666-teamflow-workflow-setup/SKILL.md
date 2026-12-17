---
name: phper666-teamflow-workflow-setup
metadata.source: https://github.com/phper666/ai-workflow-skills
description: 把任意项目（新项目或已有项目）接入"团队 AI 研发工作流"。当用户说"给这个项目接入研发工作流"、"初始化项目流程"、"搭建共识/契约文档结构"、"登记团队角色"、"配置待确认项载体（Q-items）"、"接入 workflow"、"这个项目要跑共识到契约的流程"时使用。接入完成后项目可立即开始跑共识文档→扫描→待确认闭环→契约→技术方案→实现纪律→交付核验→变更传播→沉淀的全流程。项目已接入过时，重跑本 skill 只会更新配置（幂等），不会破坏已有文档。边界：只做工作流层接入（模板/规则编号/Q-items/角色登记）；工程基线（git/脚手架/测试框架）检查与初始化归 phper666-teamflow-tech-design 工程基线三问，不在此重复。
---

# 项目接入 AI 研发工作流

把任意项目接入 15 环节研发工作流：需求探索（复杂必产 PRD+原型）→ 共识文档（业务事实源）→ 发布基线 → 跨角色扫描 → 待确认闭环 → 评审 → 拆解 → 契约 → 复核 → 澄清 → **技术方案（判级 + 工程基线三问，复杂必出）** → **实现纪律（分级执行）** → 交付核验（三层）→ 变更传播 → 沉淀。

本 skill 只做**一次性接入**：落地模板、建规则索引、配置载体、登记角色、写导航。接入后的日常动作由其他 skill 承担（`phper666-teamflow-consensus-doc` / `phper666-teamflow-consensus-scan` / `phper666-teamflow-story-to-contract` / `phper666-teamflow-tech-design` / `phper666-teamflow-implement-discipline` / `phper666-teamflow-change-propagation` / `phper666-teamflow-lesson-deposit`）。

## 执行前

1. 检查项目是否已接入：找 `AGENTS.md` 中的工作流导航段，或 `docs/spec/团队配置.md`。
2. 已接入 → 按"重跑模式"更新配置（见下），不重复创建模板。
3. 问清两个问题（用户已指定则跳过）：
   - **Q-items 载体平台**：飞书多维表格 / Jira q-item 子任务（检测环境里可用的 MCP；都可用时默认飞书，可指定）
   - **团队角色账号**：谁是什么角色（PM/BE/FE/QA），有账号信息更好（用于自动挂载问题）

## Phases

### Phase 0.5：全局就位检查（安装时自动，用户零手动复制）

检查环境级工作流文件是否就位，缺失则询问后自动加载（**写入全局配置前必须询问用户**）：

1. **全局 AGENTS.md**（canonical `~/.agents/AGENTS.md`，无则创建；各平台入口由 `agents-sync` 维护为 symlink）：
   - 无 `<!-- team-workflow` 段 → 询问"加载团队流程全局模板？（Y/n）" → 将 `ai-workflow-skills/templates/AGENTS.global.md` 全文追加（或写入空文件）
   - 有段但版本号 < 模板版本（`templates/AGENTS.global.md` 的 begin 标记内版本）→ 提示"模板已更新"，询问是否替换段内容
   - 若本机有 `agents-sync`：改完 canonical 后运行 `agents-sync --fix` 对账各平台入口（缺失入口自动建链/修链）
2. **opencode + slim 调度层（可选增强）**（检测 `~/.config/opencode/oh-my-opencode-slim/` 存在）：
   - `orchestrator_append.md` 不存在 → 询问"安装 slim 专属调度层（task 并行 / role 切换 / 工具层 skills）？" → 从 `templates/orchestrator-append.md` 复制
   - 已存在 → 提示差异（模板版本落后时可询问替换，原文件先备份 `.bak.<timestamp>`）
3. **通用平台（无 slim）**：跳过 2，仅 1 生效——通用路由/守卫已在全局 AGENTS.md，调度层仅 opencode+slim 需要

> 模板单一源 = `ai-workflow-skills/templates/`（git 版本化）；本阶段只做"加载/替换"，不修改模板本体。仓库尚未 clone 到本地时 → 提示先 `git clone git@github.com:phper666/ai-workflow-skills.git`（或按 README 安装）。

### Phase 1：环境检测

检测当前会话可用工具，决定载体（**原则：Q-items 载体 = 团队现有 PM 平台，同平台管理，推广阻力最小**）：
- Jira MCP 可用 → Jira（q-item 子任务）
- TAPD 可用 → TAPD（缺陷类型 + 自定义字段）
- Linear 可用 → Linear（Issue + label）
- GitHub Issues 可用 → GitHub（Issue + labels + Projects v2）
- `OPENPROJECT_URL` + `OPENPROJECT_API_KEY` 环境变量存在 → OpenProject（自定义类型"待确认项"，用户可在 UI 添加）
- **飞书任务模块可用（feishu MCP 有 create_task/get_task 或 lark-cli 可用）→ 飞书任务清单（双清单方案，推荐轻量团队）**
- 飞书 MCP 可用 → 飞书多维表格（**无 PM 平台团队的默认**）
- 用户明确指定 → 指定优先于检测
- 载体地址与角色映射写入 `docs/spec/团队配置.md`（不存在则创建）

**项目载体段写入格式**（团队配置.md 必须含结构化「项目载体」段）：

```markdown
## 项目载体
- platform: <lark-task | jira | tapd | linear | github | openproject>
- ticket 载体: { idType: <tasklist_guid | projectKey | repo | workspaceId | teamId>, id: "<标识>" }
- q-item 载体: { idType: <同上>, id: "<标识>" }
```

- `platform` 用统一枚举值（各 adapter 的 platform 标识，见 `phper666-teamflow-story-to-contract/adapters/`）。
- `idType` 表示「载体标识的类型」（平台不同：飞书是 `tasklist_guid`、Jira 是 `projectKey`、GitHub 是 `repo` 等）。
- 存量团队配置.md（旧格式：直接写「平台 + 清单 guid」）无需强制迁移，新 skill 读旧格式也能工作（platform 已有）；但新接入的项目按新格式写。

### Phase 1.5：可选自动检查配置（可跳过，不影响接入/流程）

> **工具检查是可选质量检查，不是流程门禁。** 四个能力都可跳过；不配置、不安装、无 runtime 也**不影响接入完成**，只记录“未配置/未验证风险”。客户要硬门禁可在自己的 CI/提交后钩子调用 `scripts/toolchain` 退出码；本流程不接入、不修改客户 CI。

配置合约见 `phper666-teamflow-implement-discipline/references/tool-capabilities.md`，provider/安装建议见 `references/tool-providers.md`。

1. **问用户怎么选**（人话 + 例子；不要出现 strict/advisory/manual 等内部模式词）：
   - `[1] 使用推荐默认配置`：`lint=eslint`（防语法/风格/低级错误）、`typecheck=tsc`（防类型/字段/空值风险）、`code_review=ocr`（找可维护性/明显逻辑问题）、`security_scan=semgrep`（防密钥/漏洞/危险依赖）；非 JS/TS 按项目栈替换等价默认。
     - 先检测项目已有工具/依赖/脚本（如 `eslint`/`tsc` devDeps、`npm run lint`）→ **已有就复用**；
     - 写默认配置到 `docs/spec/tools.json`（**不自动安装**）；缺失工具再单独询问 `[安装缺失工具] / [先跳过缺失项]`；可只装部分/跳过全部。
   - `[2] 自定义`：逐项选择 `[用默认] / [填项目已有命令] / [暂不配置]`；**可只配 1~2 项**，不要求四个都配置；自定义只问“跑什么命令 + 结果默认看退出码（0 通过/非 0 有问题）”，JSON 解析放高级选项。
   - `[3] 先不配置，继续流程`（默认）：不写/不改 `tools.json`；记录“工具检查未配置（未验证风险）”；后续可随时补配。
   - 每项都展示一句“它防什么”（人话）和常见例子，避免用户不明白为何装。
2. **仅当用户选择安装缺失工具时**：
   - 逐项展示命令、安装位置（项目本地优先，其次用户级/全局）、是否需要网络/权限/登录（如 ocr 需 auth）；用户确认后才执行（AI 可代跑或用户自行）；
   - **不自动安装、不自动 sudo、不循环重试**；失败给出错误 + 手动安装命令/替代工具；
   - 安装后重新 `detect` 并记录实际 provider/version；**装过 ≠ 可用**，以 detect 为准。
3. **写入 `docs/spec/tools.json`（可选子集、幂等）**：
   - 模板 `templates/tools.json`；已有配置先读，只更新变化项，**保留用户自定义 provider/命令**；
   - 只写已配置的能力（未配置就缺省，不强制四项齐全）；`security_scan` 若写入配置则必须绑定可用 provider/等价工具（发现问题不得静默忽略；整个能力没配置只是未验证风险）；
   - 密钥/Token 走环境变量，禁止写入本文件；
   - 客户已有 CI/提交后校验：只在 `docs/spec/团队配置.md` 或记录里备注“外部校验：<CI/钩子名称>（可选）”；**不接 CI API、不改 CI**。
4. **校验/冒烟（仅当有配置时，best-effort）**：
   - `sh <skill>/scripts/toolchain runtime` → 无 node/bun/python3 时记录“未运行（无 runtime）”，流程继续；要自动检查则安装任一运行时；
   - `sh <skill>/scripts/toolchain validate --config docs/spec/tools.json`（只校验已配置项）；
   - `sh <skill>/scripts/toolchain preflight --config docs/spec/tools.json --level security_sensitive`（输出 `resolved / blocked / not_required / not_configured`）；
   - exit 2/3、缺工具、缺 runtime、能力未配置 → **如实记录原因/未验证风险，不阻断接入，不要求清零**；不可伪造 pass；配置了 `security_scan` 且运行发现问题不得静默忽略（记录处置或风险责任人）。
5. **后续补装 / 补配置（重跑本 Phase 即可，不重走其他阶段）**：
   - 读已有 `tools.json`（不存在视为空）→ 检测已有工具/脚本与已配置 provider 状态：`可用（复用）/ 已配置未安装 / 未配置`；
   - 展示状态，让用户选要补的能力（可只补 1 个）或补配命令；安装仍需确认；
   - 安装后重新 detect → 更新对应 provider/版本/状态；**不覆盖已有自定义**；记录追加新状态，不改旧记录；
   - 用户手动装了工具：detect 自动识别可用；若未配置可提示“检测到已安装 X，是否绑定为 <能力>？”（用户确认后才写）；下次实现自动生效。
6. **产出**：`docs/spec/tools.json`（若配置）+ 工具状态摘要（已配置/未安装/未配置/外部 CI 备注）；**即使什么都没配也可完成接入**；收尾提示仍正常给出。

### Phase 2：目录与模板来源

**不复制模板到项目**（模板单一源 = skill 仓库，与 phper666-teamflow-story-to-contract 一致）。只需建目录，生成实际文档时从对应 skill 的 references 读取模板：

| 生成什么时 | 模板来源（只读，不复制） |
|:-----------|:-------------------------|
| 共识文档（phper666-teamflow-consensus-doc 生成） | `phper666-teamflow-consensus-doc/references/模板-共识文档.md` |
| 变更摘要（phper666-teamflow-change-propagation 生成） | `phper666-teamflow-change-propagation/references/模板-变更摘要.md` |
| 契约文档（phper666-teamflow-story-to-contract 生成） | `phper666-teamflow-story-to-contract/references/api-contract-template.md` |
| QA 验收用例矩阵（QA 复核/契约冻结后定稿） | `phper666-teamflow-story-to-contract/references/qa-test-cases-template.md` |
| 代码质量标准 / 审查清单（项目按需初始化） | `templates/代码质量标准模板.md`、`templates/代码审查清单模板.md` |

```
mkdir -p docs/spec docs/api docs/qa docs/quality
```

团队要自定义模板 → 改对应 skill 的 references（git 推送即团队同步），项目内不维护模板副本。存量项目已有复制模板（旧版接入）→ 可删除，不影响已有文档。若项目已有自己的文档约定（已有 `docs/` 或 wiki），遵循已有约定，只补缺失文件，不重构已有结构。

### Phase 3：规则索引

创建 `docs/spec/规则索引.md`：登记表（编号 / 规则摘要 / 所属模块 / 共识文档版本 / 状态），编号从 `CON-R-{需求标识}-{序号}` 起（如 `CON-R-m1-001`、`CON-R-login-001`；存量 `CON-R001` 历史编号不重排）。已接入过则跳过。存量项目：从已有文档中能识别的规则开始登记，标注来源。

### Phase 4：Q-items 载体配置

按 Phase 1 的载体选择初始化（字段映射细节见 `phper666-teamflow-consensus-scan/references/载体适配.md`，五平台通用字段：编号/问题/优先级/待确认角色/创建人/共识版本/章节/规则编号/状态/回答/回写位置/复核人/创建时间）：
- **飞书多维表格**：建"待确认项"表（类型参考：编号/问题/回答/回写位置=文本，优先级/待确认角色/状态/共识版本=单选，创建人/复核人=人员或文本，章节/规则编号=文本，创建时间=日期）
- **Jira**：约定 q-item 子任务类型，字段映射到 Jira 自定义字段
- **TAPD**：约定缺陷类型"待确认项"，自定义字段承载
- **Linear**：约定 Issue + label `q-item`，自定义字段承载
- **GitHub**：约定 Issue + labels，结构化信息用 Projects v2 字段
- **OpenProject**：约定自定义工作项类型"待确认项"（UI 添加：管理 → 工作包类型 → 新建），优先级改 P0/P1/P2（可选）
- **飞书任务清单（双清单方案）**：全自动初始化（lark-cli）——
  - 建清单：`task tasklists create --data '{"name":"{项目名}"}'` 和 `--data '{"name":"{项目名}-q-item"}'`，记录 guid
  - 配字段：`task custom_fields create`（resource_type=tasklist + resource_id=清单guid）：
    - ticket 清单：优先级（单选 P0/P1/P2）、类型（单选 Story/Bug/Task）、规则编号（文本）
    - q-item 清单：优先级（单选 P0/P1/P2）、状态（单选 open/answered/closed，或用看板列）、编号（文本）、共识版本（文本）、规则编号（文本）、回写位置（文本）
  - 选项 guid 在创建时返回，保存 字段名→guid、选项名→guid 映射到团队配置
  - 若 custom_fields API 不可用（缺授权）→ 降级 extra JSON 承载（见载体适配.md）
  - 建清单/字段/任务的工具映射见 `phper666-teamflow-story-to-contract/adapters/feishu-task.md`
- 载体地址写入 `docs/spec/团队配置.md`，按「项目载体段写入格式」组织（见 Phase 1）：`platform` 用统一枚举值，`ticket 载体` 与 `q-item 载体` 各记 `{idType, id}`——新接入项目一律按结构化「项目载体」段写

### Phase 4.5：状态就绪检查

载体建好后**必检**（工作流需要的状态是否就绪，检查清单见 `phper666-teamflow-consensus-scan/references/载体适配.md` 状态就绪检查章节）：

- **统一 6 态模板**（双清单共用）：`Backlog → Todo → In Progress → Verify → Done` + `Blocked`
- **ticket**：完整走 6 态；**Q-items 映射**：open=Todo、answered=Verify、closed=Done，**Blocked 对 q-item 同样有效**（等外部确认），复核不通过 Verify→Todo 打回

按载体执行：
- **飞书任务清单**：`sections list` 查看板列——**默认 6 列即满足**（Backlog/Blocked/Todo/In Progress/Verify/Done），零配置；缺列才**自动创建**（`sections create`）
  - ⚠️ **新清单自带一个空名默认列**（回归实测 2026-08）：处理方式 = **patch 改名为第一个必需态（Todo）**，再建其余缺失列——**不要删除默认列**（sections delete 是 high-risk-write，需用户 --yes 确认，agent 不得自行确认）
  - 目标终态：恰好 6 列（Backlog/Blocked/Todo/In Progress/Verify/Done），无多余列
- **飞书多维表格**：查状态字段单选选项 → 缺则补选项（6 选项）
- **OpenProject / Linear**：默认状态已含必需态 → 用默认映射，不建
- **Jira**：查工作流状态 → 缺则**提示用户配置**（Jira 工作流无法 API 创建）
- **GitHub**：answered 需 label `q-answered` → 缺则自动建 label

检查结果写入 `docs/spec/团队配置.md` 的 status_map（抽象状态 → 载体实际状态名/guid），供 phper666-teamflow-consensus-scan 闭环使用。缺失且无法自动补的（Jira）→ 明确告知用户配置后重跑本阶段。

### Phase 5：角色账号登记

建 `docs/spec/团队配置.md` 的角色映射段：

```yaml
roles:
  pm:   { name: 赵六, account: <可选，用于自动挂载> }
  be:   { name: 张三, account: ... }
  fe:   { name: 李四, account: ... }
  qa:   { name: 王五, account: ... }
```

- 不知道账号 → 只记名字，挂载退化为"指定人名"
- 中途有人加入/换角色 → 直接编辑此文件追加/修改一行即可，无需重跑本 skill
- **角色管归属，需求标识管唯一性（分离）**：角色 `name` = **归属**（谁负责哪个需求，问题挂载/影响清单指派责任人），需求标识 = **唯一性**（文档名/规则编号，见 consensus-doc Phase 1）。**新角色加入 = 配角色（归属），不改变已有需求文档名**——需求标识跟需求生命周期走，不跟角色走。团队配置只登记"角色 | name | 负责需求"的归属关系，文档命名唯一性由需求标识保证
- 此映射供 `phper666-teamflow-consensus-scan`（问题自动挂载到人）和 `phper666-teamflow-change-propagation`（影响清单指派责任人）使用

### Phase 5.5：合并模式配置（PR 合并模式两级表）

在 `docs/spec/团队配置.md` 加「合并模式」两级表，供 phper666-git-pr 合并时读取：

**项目级默认**（必配）：

```
合并模式（项目级默认）：
| 项目 | 默认模式 | 说明 |
|:-----|:---------|:-----|
| <项目名> | full/semi/manual | 不配则默认 full |
```

**需求级覆盖**（可选，覆盖项目默认）：

```
合并模式（需求级覆盖）：
| 项目 | 需求标识 | 模式 | 说明 |
|:-----|:---------|:-----|:-----|
| <项目名> | <m1/login> | full/manual | 覆盖项目默认 |
```

AI 合并时查找顺序：**需求级覆盖 > 项目级默认 > 问用户**。切换模式 = 改这里一行，不改 skill 代码。

- 三模式语义：**full**（AI 提 PR + AI 自己 merge）/ **semi**（AI 提 PR + 等人工 approve + AI 检测合并）/ **manual**（AI 提 PR + 人工全权 merge + AI 检测合并）
- 检测合并在 semi/manual 都要（merge 非 AI 自做时 AI 无法自知结果），full 不需要

### Phase 5.6：评审机制配置（技术方案评审两级表）

在 `docs/spec/团队配置.md` 加「评审机制」两级表，供 phper666-teamflow-tech-design 评审技术方案时读取（决定走 gate / self-check / review / review-auto 哪条）。

**初始化时先列模式让用户选**（决定项目级默认值）：

```
评审机制有四种模式，选一个作为项目级默认（不选则默认 self-check）：
  [self-check]   AI 自查通过即 frozen —— 不打扰用户（solo/小团队）
  [review]       先给用户/指定人 review 再 frozen —— 用户不表态则阻塞
  [review-auto]  先给用户 review（给选项），用户跳过则 AI 自查冻结 —— 不阻塞也不黑盒（推荐）
  [gate]         正式 Gate 评审，评审记录留痕 —— 多人团队

review-auto 交互：方案 draft → AI 问用户 [A]通过 [B]要改 [C]跳过 → A 冻结 /
                  B 用户列问题 → AI 修订 → 再给用户看 → 确认才冻结 / C AI 自查通过则冻结
                  （只有用户明确选 C 才降级 AI 自查，不默认跳过）
```

用户选一个写入「评审机制（项目级默认）」；用户不选 → 默认 self-check（兜底）。

**项目级默认**（必配，不配则默认 self-check）：

```
评审机制（项目级默认）：
| 项目 | 默认模式 | 说明 |
|:-----|:---------|:-----|
| <项目名> | gate/self-check/review/review-auto | 不配则默认 self-check |
```

**需求级覆盖**（可选，覆盖项目默认）：

```
评审机制（需求级覆盖）：
| 项目 | 需求标识 | 模式 | 说明 |
|:-----|:---------|:-----|:-----|
| <项目名> | <m1/login> | gate/review/review-auto | 覆盖项目默认 |
```

AI 评审时查找顺序：**需求级覆盖 > 项目级默认 > 默认 self-check**。切换模式 = 改这里一行，不改 skill 代码。

- 四模式语义：**self-check**（solo/小团队，AI 自查通过即 frozen，默认值）/ **review**（方案先给用户/指定人 review 再 frozen）/ **review-auto**（方案先给用户 review（给选项 A/B/C），用户跳过则自动降级 AI 自查后 frozen——不阻塞也不黑盒）/ **gate**（多人团队，方案走正式 Gate 评审，评审记录留痕：评审人/机制 + 日期 + 结论）
- solo 项目可直接配 self-check；有评审文化/多人团队配 gate；对内部设计有把关诉求配 review；希望不阻塞也不黑盒配 review-auto（推荐）

### Phase 5.7：worktree 模式配置（分支开发工作区两级表）

在 `docs/spec/团队配置.md` 加「worktree 模式」两级表，供 phper666-git-worktree 分支开发时读取（决定建 worktree 还是主目录直切）。

**初始化时先列模式让用户选**（决定项目级默认值）：

```
worktree 模式有三种，选一个作为项目级默认（不选则默认 auto）：
  [auto]    AI 判断——多需求并行/持续开发 → worktree；单 commit 小修 → 主目录直切（完事回 main）（默认）
  [always]  所有分支开发一律 worktree，无例外
  [manual]  不用 worktree，主目录切分支（收尾必须回 main）
```

**项目级默认**（必配，不配则默认 auto）：

```
worktree 模式（项目级默认）：
| 项目 | 默认模式 | 说明 |
|:-----|:---------|:-----|
| <项目名> | auto/always/manual | 不配则默认 auto |
```

> 初始化后的模式切换（含评审机制/合并模式），按 `docs/团队AI研发工作流-配置说明.md` 的「模式切换交互」三分流（了解 → 讲解；目标明确 → 确认后改；目标模糊 → 列选项）。

**需求级覆盖**（可选，覆盖项目默认）：

```
worktree 模式（需求级覆盖）：
| 项目 | 需求标识 | 模式 | 说明 |
|:-----|:---------|:-----|:-----|
| <项目名> | <m1/login> | always/auto | 覆盖项目默认 |
```

AI 开分支前查找顺序：**需求级覆盖 > 项目级默认 > 默认 auto**。切换模式 = 改这里一行，不改 skill 代码。

- 三模式语义：**auto**（AI 判断：多需求并行/持续开发的需求 → worktree；单文件单 commit 小修 → 主目录直切，完成后回 main）/ **always**（所有分支开发一律 worktree，无例外）/ **manual**（不用 worktree，主目录切分支，收尾必须回 main）
- 配套纪律（不管什么模式都适用）：收尾回 main（防新会话加载错分支）+ ticket Done 三重门清理 worktree（防目录爆炸），见 phper666-git-worktree「收尾纪律」

### Phase 6：导航与实现管道落地

在项目 `AGENTS.md`（无则创建）写工作流段，**用 `<!-- team-workflow:begin/end -->` 标记包裹**。项目段只写「接入标记 + 项目专属信息」，**不复制管道全文**——管道定义单一源 = 全局模板 `ai-workflow-skills/templates/AGENTS.global.md`（安装时加载到全局 AGENTS.md），项目段引用它：

```markdown
<!-- team-workflow:begin -->
## AI 研发工作流（已接入）

- 流程定义见全局 AGENTS.md `team-workflow` 段（ai-workflow-skills 模板）；未加载全局模板 → 跑 phper666-teamflow-workflow-setup 或按 README 加载
- 文档地图：docs/spec/（共识、规则索引、团队配置、可选工具链 tools.json、变更摘要）、docs/api/（契约）、docs/qa/（QA 测试用例/验收矩阵）、docs/quality/（代码质量标准/审查清单）、docs/design/（技术方案）、docs/prd/（需求）、docs/prototype/（原型）、docs/lessons/（经验）
- 载体：Q-items 见 docs/spec/团队配置.md；可选工具检查配置见 docs/spec/tools.json（未配置/未验证风险会记录）
- 项目专属：<红线/约定，按项目补充>
<!-- team-workflow:end -->
```

写入规则（幂等 + 可回滚）：
- 已有 `team-workflow` 标记 → **只替换标记内的内容**（更新不追加）
- 无标记 → 在文件末尾追加标记段，不动已有内容；若发现旧版未标记导航段（标题「AI 研发工作流（已接入）」）或旧版含完整管道段的标记段 → 替换为新项目段
- 可回滚：删除标记段即完整移除，无残留

**项目级完整管道段 → 全局模板迁移**：存量项目若项目 AGENTS.md 含完整管道段（v1 早期格式）→ 替换为上面的项目段；全局 AGENTS.md 加载 `AGENTS.global.md` 模板（见仓库 README，写入前向用户确认）。

### Phase 7：存量模式（--existing 或项目已有存量文档）

- 不重写存量文档；存量文档在索引中标注"未纳入流程"
- 从下一个新需求开始走流程
- 已有规则从可识别处登记编号，标注来源
- 明确告知用户：存量部分以"增量接入"处理，历史欠账不回流

## 产出确认

完成后向用户汇报：
- 文档目录（docs/spec/、docs/api/ 已建；模板不复制进项目，生成时从 skill references 读取）
- 规则索引起始编号
- Q-items 载体（平台 + 地址）
- **可选自动检查状态**：`docs/spec/tools.json`（若配置了部分/全部 provider；写入的 runtime/validate/preflight 状态摘要）或“未配置（未验证风险，可后续补配）”；外部 CI 校验仅备注；**未配置不影响接入完成**
- 角色映射（哪些人已登记，缺账号的标注）
- AGENTS.md 导航位置
- 下一步建议（通常：从第一个共识文档开始）

**接入完成提示（收尾必说）**：告知用户——
「接入完成。现在你可以说：'给 XX 模块建立 XX 需求的共识文档' 开始第一个需求；
想跟着教程跑，说'带我跑一遍快速上手'（见 docs/快速上手.md）。」

## 纪律

- **幂等**：重跑只更新配置，不重建模板、不覆盖已有文档、不产生 -v2 副本；AGENTS.md 段靠 `team-workflow` 标记去重（有标记替换、无标记追加），重复跑不产生重复段；`docs/spec/tools.json` 重跑保留用户自定义 provider/命令，只补变化项
- 接入动作只写以上接入配置文件（含 `docs/spec/tools.json`，若用户选择配置），**不碰**项目业务代码和已有业务文档
- 自动检查/工具缺失、缺 runtime、未配置、preflight exit 2/3、外部 CI 未确认 → **如实记录未验证风险后继续接入**，不得阻断接入，也不得伪造 pass；不得自动安装工具（安装必须用户确认）
- 载体选择一旦定下尽量不变；确需更换时只迁移 Q-items 数据（共识/契约文档在 git/wiki 中不受影响），流程逻辑不变
