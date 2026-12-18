## OpenCode + slim 调度增强（可选）

> 仅 `opencode + oh-my-opencode-slim` 使用。通用路由、团队模式判定、守卫、版本嗅探、需求分类已在全局 AGENTS.md `team-workflow` 段；本文件只补充 slim 专属调度能力，不重复管道定义。

## 独立任务并发执行（slim）

> 是否并行、同一轮发起与统一收口的通用规则见全局 AGENTS.md「并行判断（通用）」；本节只列 slim 专属执行方式。

- 并行派发：同一消息多个 task()，全部 `background: true`，hook 通知后收口
- 强制并行组合：多独立 bug→多 fixer；搜索+文档→explorer+librarian；多模块重构→多 fixer；审查+安全扫描→oracle+扫描任务；前端+后端→designer+fixer

## 角色切换（slim /role）

| /role | 对应 agent | 输出风格 |
|:------|:----------|:---------|
| pm | orchestrator | 完整叙事 |
| be / fe | fixer（be=tdd+codebase-design，fe=frontend-design） | caveman lite |
| qa | oracle（open-code-review） | 标准 |
| designer | designer（prototype） | 完整叙事 |
| oracle | oracle（domain-modeling+codebase-design） | 完整叙事 |

## slim 专属派发与工具层 skills

- 明确小任务 → 派 fixer 执行（通用「不走全流程」规则在全局需求分类路由）
- Bug 排查 → fixer + `diagnosing-bugs`；踩坑可选 `phper666-teamflow-lesson-deposit`
- 架构改进 → fixer + `codebase-design`
- 工具层 skill（方法论提供者，仅等价工具引用，不构成流程路由）：`tdd` `diagnosing-bugs` `codebase-design` `domain-modeling` `grill-with-docs` `brainstorming` `prototype` `implement`

## 管道引用

流程定义唯一源 = 全局/项目 AGENTS.md `team-workflow` 段（ai-workflow-skills 模板生成）；orchestrator 只按 skill 名路由，禁止在本文件重复管道步骤。
