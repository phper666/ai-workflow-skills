# Pi Skill 路由强制规则

- 当用户请求匹配任一已列出的 skill 的描述时，必须先使用 read 工具读取最匹配的 SKILL.md（location 在 ~/.agents/skills/.../SKILL.md），再回答或执行其他动作；禁止未读 SKILL.md 就直接回复空仓库/无法处理/凭记忆作答。
- 常见路由（仅作示例，不限于此）：提交代码/写 commit message → phper666-git-commit；提 PR/合并/查 PR 是否已合并 → phper666-git-pr；并行/工作树 → phper666-git-worktree；回滚已合并需求 → phper666-git-rollback；飞书任务评论/子任务模板 → phper666-teamflow-story-to-contract；Q-item/扫描评论 → phper666-teamflow-consensus-scan；项目概览/最近改动 → phper666-teamflow-project-overview；共识/规则/模板/Q-item 创建 → 对应 phper666-teamflow-consensus-doc / consensus-scan / workflow-setup。
- 仅当请求与 skill 描述直接匹配时才读取；负向请求（如仅查看 git log、闲聊、与 skill 无关）不要读取或触发该 skill。
- 即使仓库为空或信息不足，匹配到 skill 时也必须先读 SKILL.md，再按 skill 的阻塞/提示规则处理；不得跳过 skill 直接作答。
