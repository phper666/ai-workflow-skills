---
name: phper666-teamflow-consensus-scan
metadata.source: https://github.com/phper666/ai-workflow-skills
description: 团队 AI 研发工作流中的扫描与待确认闭环：对共识文档做 BE/FE/QA 三角色扫描（默认一人跑三角色，--role 单视角）、AI 查重聚类、合并扫描报告、创建/更新/闭环待确认项（Q-items，载体按团队配置）、复盘重复问题升级为扫描规则。当用户说"扫描共识文档"、"我是 BE/FE/QA 扫描一下"、"合并扫描报告"、"处理待确认项"、"闭环待确认项"、"Q-0xx 怎么处理"、"复盘扫描规则"时使用。也用于 PM 反向提问（PM 建问题给 BE/FE/QA 确认）。正式 Q-item 只在共识基线发布后创建并绑定当前共识版本；共识前输入审查用 R-xxx、共识草稿未决项用 U-xxx，均不等于正式 Q-item。
---

# 共识扫描与待确认闭环

执行工作流步骤 3-4：三角色扫描 → 去重聚类 → 待确认项创建/闭环 → 复盘升级。角色是视角不是人头——一人可分批带不同帽子扫描，但**视角必须全覆盖**。

## 模式

- **默认（fast，单人三角色）**：agent 自动分批切换 BE → FE → QA 三视角，分别扫描后合并。用户零参数。
- **`--role=BE|FE|QA`**：只跑指定视角（分工明确或只关心单视角时）。多视角跑完需执行 Phase 3 merge 收口。
- **deep（推荐：复杂/安全敏感/跨模块）**：BE/FE/QA 分别在独立 session（可不同模型）加载对应 prompt 扫描，再交给独立 adjudicator 复核/定级；保留视角分歧。
- PM 不参与扫描（PM 是回答闭环的人，不是挑问题的人）。

## Prompt Pack（v1，扫描前必读）

- 公共硬规则与输出格式：`references/prompts/wrapper.md`
- 视角 prompt：`references/prompts/role-be.md` / `references/prompts/role-fe.md` / `references/prompts/role-qa.md`
- 合并/裁决 prompt：`references/prompts/merge.md` / `adjudicate.md`
- 扫描前必须加载规则：项目规则 `docs/spec/扫描规则.md`（存在读）+ 共享规则 `references/扫描规则库.md`；报告输出规则命中（`RULES-xxx`）。
- fast 模式也按“每视角加载 wrapper + 对应 role prompt”执行；视角之间不要把上一视角的完整发现带入下一次扫描，合并只在 merge/adjudicate 阶段做。

## Phase 1：扫描

**阶段前提**：必须已有已发布的共识基线版本（Phase 2 发布后）；共识前的输入审查问题为 `R-xxx`，共识草稿未决项为 `U-xxx`，不得在基线发布前创建正式 Q-item。PM 反向提问同样在已发布共识版本下创建并绑定当前共识版本。

输入：共识文档（当前版本）；长文按章节/规则分块扫描，不能只读首尾。

查变更摘要（核对规则变更历史/取代链时）：用 grep/ctx_search 按版本号/规则号定点读 `docs/spec/变更摘要-<模块>.md`，**禁全文加载**。

扫描前：
1. 加载 `references/prompts/wrapper.md` + 当前视角的 `role-{be|fe|qa}.md`（用法见 `references/prompts/README.md`）。
2. 加载规则：`docs/spec/扫描规则.md`（如存在）+ `references/扫描规则库.md`；报告中逐条输出规则命中（`RULES-xxx -> 发现 id / 无`）。
3. 按 wrapper 输出覆盖清单（`covered / N/A / not_covered` + 原因）+ 发现表（证据必填；无证据不得标 BLOCKER、只能进入待确认问题）。

按视角扫描（问题分类语义与 `phper666-teamflow-story-to-contract` Phase 4 一致；检查维度以当前角色 `role-{be|fe|qa}.md` 的「必查维度」为准，逐项输出覆盖清单）：

问题格式（统一）：

```
[BLOCKER][Q-007][Hull][m1][后端] 订单取消并发下库存回补可能重复扣减，幂等未定义。
```

- 前缀：契约影响（`BLOCKER`=改变字段/状态机/鉴权/幂等/事务/隔离；`MAJOR`=可搭框架不可宣告验收；`MINOR`=按既有约定即可）+ 编号 + 模块 + prd_slug + 视角/角色
- **模块 + 需求标识**：`[Hull]`=模块，`[m1]`=需求标识（复杂=PRD slug，如 `2026-08-14-m1-prd.md`；常规=需求 slug，如 `login`）；**需求标识必填，不留空占位**（`[Hull][后端]` 仅散任务类可用，子需求类 Q-item 必须带需求标识）
- **语义区分**：名称前缀视角/角色=**发起视角**（谁发现，如 `[QA]`）；载体「待确认角色」字段=**谁回答**（如 QA 提的→待确认角色=BE）；名称记发起，字段记回答
- 编号连续：`Q-001` 起，查 Q-items 载体现有编号避免冲突
- 自动关闭已有答案的问题：共识、决策记录、输入审查记录 `R-xxx` 或代码已明确回答的 → 记录来源，不重复提交；已关闭的 `R/U` 不再生成 Q-item
- 扫描发现表额外必填字段：证据 / 受影响规则/字段 / 影响 / 待确认角色 / 建议动作 / 建议测试场景 / 置信度（格式见 `references/prompts/wrapper.md`）；同一根因合并、不要刷条数

## Phase 2：去重聚类

- **历史 lessons 去重（P1）**：创建/更新 Q-items 前运行 `python3 <skills_root>/phper666-teamflow-lesson-deposit/scripts/lessons_tool.py find --repo . --module <模块> --text "<问题摘要>" --tags state-machine,validation,auth,api-contract,error-handling --limit 5 --json`，读 0–3 条 active：历史 lesson 已有明确结论且**当前共识已体现** → 不重复建 Q-item（引用 `L-xxxx` 作为已决策证据）；当前共识未体现/与 lesson 冲突 → 仍建 Q-item，并在描述中标注 `参考 lessons: L-xxxx（差异：...）`；无命中写 `lessons_checked: 0`；**不得仅凭 lesson 覆盖当前共识版本**（共识是业务事实源）。
- 按 `references/prompts/merge.md` 做语义合并：保留来源 id、交叉引用、分歧；不擅自改定级、不新增发现（细节见 merge.md）
- 按编号去重（不同载体中的同一问题不重复计数）；绑定：共识版本 + 章节 + 规则编号
- 分级：业务优先级 P0（阻断）/ P1 / P2（未标按 P0 保守处理，直到补齐优先级；人工分诊可降级并记录理由）
- **证据要求**：每个发现须附证据锚点（规则编号 / 文档路径 / 接口字段 / 复现场景或冲突点）；无证据不得标 `BLOCKER`。落 Q-item 时写入问题描述「证据」段（不新增字段、不改模板 schema）

## Phase 3：merge 收口（分角色跑后）

合并各视角报告，输出「视角覆盖确认」与去重问题集（规则见 merge.md）。

合并后执行 `references/prompts/adjudicate.md` 独立裁决（复杂/安全敏感/跨模块必跑；fast 模式至少对 BLOCKER/P0 候选跑）：复核证据（不足则降级/删除）、独立重新定级、输出需人工分诊清单（P0 候选/安全敏感/资金权限数据/跨模块争议/视角分歧）、保留异议；裁决阶段不新增发现（需复扫写入 needs_rescan）。

## Phase 4–6：Q-item 生命周期（按需加载）

进入 Q-item 创建/更新、状态流转、闭环校验或复盘升级时加载 `references/qitem-lifecycle.md`，按 Phase 4/4.5/5/6 执行；扫描阶段不读。

## 产出确认

扫描完成后汇报：各视角问题数、P0/P1/P2 分布、已自动关闭的、新增 Q-items 编号列表、待回答角色、视角覆盖情况。
