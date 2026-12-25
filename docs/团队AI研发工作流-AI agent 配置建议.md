# 团队 AI 研发工作流 — AI agent 配置建议

> 参考文档，非强制。团队 skills 本身角色中立、独立可用，**不配置任何 agent 也能用全流程**。
> 本表只是「哪些 AI agent 挂哪些 skills 效果更好」的建议，供使用者参考。
> 项目初期，部分搭配**待使用验证**——验证有效的会持续更新本表。

## 0. 一句话总览

团队流程 skills（phper666-teamflow-*）负责**流程编排**；专业能力（测试/设计/评审/架构）靠 **opencode slim 的角色 agent + 工具层 skills** 补足。两者松耦合：agent 是执行者，团队 skills 是流程路由。

## 1. 核心原则

1. **不配置也能用**：团队流程 skills 是角色中立的 skill，任何 agent 加载即可走流程。本表只是优化组合的建议。
2. **编排与能力分离**：流程路由（该走哪个 skill）由 orchestrator 判断；具体执行（怎么写测试/怎么设计/怎么评审）靠专业 agent + 工具 skills。
3. **建议非强制**：以下搭配来自当前使用经验，验证后会更新。你有更好的组合随时可覆盖。

## 2. 推荐搭配（基于 slim 专家分工）

> 按 slim 3.0.9 + 当前本机 `~/.config/opencode/oh-my-opencode-slim.json` preset 核对（2026-12-25 已卸载本机 Matt skills，工具 skill 列表已按团队流程/非 Matt skill 调整）；skill 必须先在该 preset 对应 agent 的 `skills` 列表授权，否则该 agent 无法加载；不同 preset 请按实际 `skills` 调整。

| 角色 | opencode slim agent | 挂载 skills（当前 preset） | 说明 |
|:-----|:--------------------|:-----------|:-----|
| **pm** | orchestrator | `*`（全部：团队流程 + 工具层） | 流程编排者，按 skill 名路由；可自行拆独立子任务并 `subagent` 并发派发 |
| **be**（后端） | fixer | `phper666-teamflow-implement-discipline` + `open-code-review` + 技术栈 skills | 后端实现：TDD 核心路径 + 实现纪律 + 排障；不可再嵌套派子 agent |
| **fe**（前端） | fixer | `frontend-design` + `webapp-testing` | 前端实现与验证 |
| **qa** | oracle | `simplify` + `phper666-teamflow-story-to-contract`（QA 复核/验收）+ `open-code-review`（如需，请加入 `oracle.skills`） | 评审、简化与复杂问题 |
| **designer** | designer | `frontend-design` + `webapp-testing` | UI 产出与原型验证 |
| **oracle**（架构） | oracle | `phper666-teamflow-tech-design` + `simplify` | 方案评审、简化与架构决策 |

## 3. 工具层 skills 路由（按任务类型）

工具层 skills 是**方法论提供者**，等价工具引用，不构成流程路由。orchestrator 按任务类型挂给对应 agent：

| 任务类型 | 工具层 skill | 挂给谁 |
|:---------|:------------|:-------|
| 明确小任务（<20 行单文件） | —（主 agent 直接做） | orchestrator（slim 内置：small clear changes directly；不派 fixer） |
| Bug 排查 | —（直接修复 + 测试；复杂疑难升级 oracle） | fixer（复杂疑难可升级 oracle） |
| 踩坑沉淀（可选） | `phper666-teamflow-lesson-deposit` | 任意 |
| 架构改进 | `phper666-teamflow-tech-design`（方案评审；复杂升级 oracle） | oracle |
| 非平凡逻辑（分支/循环/解析器/资金/安全） | `phper666-teamflow-implement-discipline`（TDD 核心路径必须） | fixer |
| 领域术语/方案拷问 | `phper666-teamflow-consensus-doc`（术语表/共识）+ `phper666-teamflow-consensus-scan`（歧义扫描/Q-item） | oracle |
| 新需求/功能想法 | `brainstorming`（外部可选 skill，非 workflow 阶段） | orchestrator |
| 原型验证 | `designer` 内置 + `webapp-testing` | designer |
| 通用实现 | `phper666-teamflow-implement-discipline` | fixer |

## 4. 待验证搭配（项目初期，用后更新）

以下组合**尚未充分验证**，标注为待验证；需先在 preset 中给对应 agent 授权对应 skill 后才生效。使用后把有效的移入第 2 节推荐表，无效的移除。

| 待验证组合 | 场景 | 验证点 |
|:----------|:-----|:-------|
| designer + huashu-design | 正式级原型/评审/演示（多格式 MP4/PPTX） | 是否有「正式级原型」需求；与内置 designer / 原型验证是否互补 |
| oracle + frontend-design | 前端架构评审兼顾视觉 | 前端架构评审是否需要视觉视角 |

## 5. 与其他文档的关系

- **角色使用手册**（docs/团队AI研发工作流-角色使用手册.md）：讲**人的业务角色**（PM/后端/前端/QA）怎么用流程。本文讲 **AI agent 的配置**。对象不同，互补不重复。
- **orchestrator-append 模板**（`adapters/platform/opencode/orchestrator-append.md` → 由 `install.sh`/`workflow-setup` Phase 0.5 自动幂等同步为 `~/.config/opencode/oh-my-opencode-slim/orchestrator_append.md`）：只放 slim 原生 `subagent`/`task_*` 并发派发 + 专家分工（不含已废弃的 `/role` 命令）；工具层 skill 路由见本文第 2/3 节。
