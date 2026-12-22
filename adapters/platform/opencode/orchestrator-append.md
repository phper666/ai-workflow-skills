## OpenCode + slim 调度增强（可选）

> 仅 `opencode + oh-my-opencode-slim`（3.0.9 / OpenCode v2）使用；通用规则（团队模式判定、守卫、版本嗅探、需求分类、并行三问、管道定义）在全局 AGENTS.md `team-workflow` 段，本文件只补 slim 原生调度。

## 独立任务并发执行（slim）

- 可拆 ≥2 个独立子任务且不修改同一文件 → **主 agent 自行在同一轮并发派发**（无需等用户点名），不串行等待。
- 派发用 OpenCode v2 原生 `subagent(agent, description, prompt)`，后台执行返回 session ID；独立新任务不传 `sessionID`，同交付续跑才复用。
- 用 `task_status` / `task_cancel` / `task_reply` / `task_report` 跟踪、补充与收口；结果由主 agent 统一校验汇总。
- 专家：`fixer`（实现/修复/测试/文档，不可嵌套再派）；`explorer`（只读检索）；`oracle`（架构/复杂方案/评审/调试升级）；`designer`（UI/原型/交互）；`council`（多模型共识/评审，可选）。
- 流程门禁（共识/契约/设计/分支/tag/发布/外部 PM 写操作）与人工确认操作由主 agent 保留，不交子 agent 越权。

## 派发规则（按任务类型）

- 明确小任务 → 直接派 `fixer`
- Bug 排查/修复 → 加载 `phper666-teamflow-bugfix`；独立排查/复现/修复/回归子任务可派 `fixer` 并发；可选 `diagnosing-bugs`；规则/契约变更按全局路由；踩坑可选 `phper666-teamflow-lesson-deposit`
- 架构改进 → `fixer` + `codebase-design`（复杂/高风险由主 agent 或 `oracle` 评审）
- 工具层 skill（仅等价方法论引用，不构成流程路由）：`tdd` `diagnosing-bugs` `codebase-design` `domain-modeling` `grill-with-docs` `brainstorming` `prototype` `implement`
