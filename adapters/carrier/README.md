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
