# adapters/

平台差异适配层，与 `core/` 流程资产分离：

- `adapters/platform/`：agent 平台适配（opencode / dsh-harness / claude-code / cursor / codex）；平台清单在 `platforms/<name>/manifest.yml`。
- `adapters/carrier/`：PM/SCM 载体适配（Jira / TAPD / 飞书任务 / GitHub Issues / Linear / OpenProject）；接口定义见 `carrier/interface.md`。

兼容路径：`phper666-teamflow-story-to-contract/adapters/` 仍指向 `adapters/carrier/`；`templates/orchestrator-append.md` 与 `phper666-teamflow-story-to-contract/agents/openai.yaml` 仍可解析到平台适配目录。
