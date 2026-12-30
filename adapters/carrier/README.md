# PM 平台适配器

接口定义见 `interface.md`。每个适配器实现 6 个抽象操作：`parseUrl` / `readItem` / `createItem` / `addComment` / `getCurrentUser` / `listItems`；`SKILL.md` 只调用抽象操作，不直接引用平台 MCP 工具名。

| 平台 | 适配器文件 | platform 标识 |
|:--|:--|:--|
| Jira | `jira.md` | `jira` |
| TAPD | `tapd.md` | `tapd` |
| 飞书任务 | `feishu-task.md` | `lark-task` |
| GitHub Issues | `github.md` | `github` |
| Linear | `linear.md` | `linear` |
| OpenProject | `openproject.md` | `openproject` |

新增平台：实现 `interface.md` 的 6 个操作并在此表登记，同时更新 `phper666-teamflow-story-to-contract/SKILL.md` 的适配器列表与 `docs/platform-support.md`（如涉及平台支持）。

## 平台识别、子任务与任务盘点

- URL/Key 识别：`atlassian.net` → Jira；`tapd.cn` → TAPD；`linear.app` → Linear；`github.com` → GitHub Issues；`work_packages`/OpenProject 实例 → OpenProject（需 `OPENPROJECT_URL` + `OPENPROJECT_API_KEY`）；`lark-task` 由团队配置声明。
- 子任务创建差异：Jira 创建 issuetype=Sub-task；TAPD 带 parent_id 的子需求；Linear 带 parentId 的 Sub-issue；GitHub 在父 Issue body 添加 `- [ ]` task list 项；`lark-task` 用飞书任务双清单/子任务。
- **父/关联 Story（`--parent-story`）**：`createItem(parent, fields)` 的 `parent` 按 adapter 能力映射（Jira → Sub-task、TAPD → 子需求 parent_id、Linear/OpenProject 等按各自 parent 字段）；不支持父 Story 层级的载体（当前 `lark-task` tasklist createItem、TAPD Bug 等）或 Bug 保持 Bug 类型时，必须把 `关联 Story: <key/url>` 写入 description/自定义字段/回写位置，**不得静默丢弃**；创建前缺父 Story 且载体需要时先问用户。
- 任务盘点：`adapter.listItems(载体标识, filter)` 必须带团队配置声明的 ticket 载体标识；禁止无过滤全量查用户所有任务（例如飞书无参 `feishu_list_tasks` 调用）。
- 状态回写：核验通过后按 `phper666-teamflow-consensus-scan/references/载体适配.md` 的 status_map 映射更新载体状态（Jira/TAPD/飞书等）。
