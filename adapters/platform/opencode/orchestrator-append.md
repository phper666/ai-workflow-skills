## OpenCode + slim 调度增强（可选）

> 仅 `opencode + oh-my-opencode-slim`（当前验证 3.0.9 / OpenCode v2）使用。通用路由、团队模式判定、守卫、版本嗅探、需求分类、通用并行判断在全局 AGENTS.md `team-workflow` 段；本文件只补充 slim 原生专家调度，不重复管道定义。

## 独立任务并发执行（slim）

> 是否并行、同一轮发起与统一收口的通用规则见全局 AGENTS.md「并行判断（通用）」；本节只列 slim 原生执行方式。

- 先按全局三问拆任务：可拆 ≥2 个独立子任务且不修改同一文件 → **同一轮并发派发**，不串行等待；主 agent 无需等用户点名，自行判断拆分并派发。
- 用 OpenCode v2 原生 `subagent` 工具（旧 `task()` / `background: true` 语法已过时）：`subagent(agent, description, prompt)` 后台执行并返回 session ID；独立新任务不传 `sessionID`，同交付续跑才复用 `sessionID`；旧版 v1 兼容名为 `task`。
- 用 `task_status` / `task_cancel` / `task_reply` / `task_report` 跟踪、补充与收口；收齐后由主 agent 统一校验和汇总。
- 专家分工（按当前实际可用为准）：
  - `fixer`：边界明确的实现/修复/测试/文档改动（不可嵌套再派子 agent）
  - `explorer`：只读代码库检索、证据收集
  - `oracle`：架构/复杂方案/评审/调试升级
  - `designer`：UI/原型/交互
  - `council`：多模型共识/评审（可选）
- 主 agent 保留流程门禁：共识/契约/设计/分支/tag/发布/外部 PM 写操作不由子 agent 越权；不并行修改同一文件；不自动派发需人工确认的操作。

## 派发规则（按任务类型）

- 明确小任务 → 直接派 `fixer` 执行（通用「不走全流程」规则在全局需求分类路由）
- Bug 排查/修复 → 按流程加载 `phper666-teamflow-bugfix`；主 agent 负责流程与收口，可将独立排查/复现/修复/回归子任务派 `fixer` 并发执行；可选 `diagnosing-bugs`；涉及规则/契约先回 `phper666-teamflow-consensus-scan` / `phper666-teamflow-change-propagation`；踩坑可选 `phper666-teamflow-lesson-deposit`
- 架构改进 → `fixer` + `codebase-design`（复杂/高风险由主 agent 或 `oracle` 评审）
- 工具层 skill（方法论提供者，仅等价工具引用，不构成流程路由）：`tdd` `diagnosing-bugs` `codebase-design` `domain-modeling` `grill-with-docs` `brainstorming` `prototype` `implement`

## 管道引用

流程定义唯一源 = 全局/项目 AGENTS.md `team-workflow` 段（ai-workflow-skills 模板生成）；orchestrator 只按 skill 名路由，禁止在本文件重复管道步骤。
