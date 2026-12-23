# core/ — 平台无关流程资产

```text
core/
  skills/     # 14 个 phper666 skill（流程规则、references、脚本）
  templates/  # 平台无关模板（AGENTS.global / UI / q-item / ticket / comment / tools / 质量模板 / BE-FE 开发规范模板）
```

- 核心流程规则与门禁只放在这里；新增平台不应修改 core skill。
- 平台专属内容放 `adapters/platform/` 与 `platforms/<name>/manifest.yml`；PM/SCM 载体适配放 `adapters/carrier/`。
- 仓库根目录不再保留 `phper666-*` 与 `templates` 符号链接；安装器、agents-sync、docs、evals 统一引用 `core/skills` 与 `core/templates`。
- 平台专属文件 `orchestrator-append.md`（opencode+slim；安装为 `~/.config/opencode/oh-my-opencode-slim/orchestrator_append.md`）与 `openai.yaml`（Codex）归 `adapters/platform/`，其中 orchestrator append 源文件为 `adapters/platform/opencode/orchestrator-append.md`，由 `install.sh`/`workflow-setup` Phase 0.5 自动幂等同步；`core/templates/` 与仓库根均不放旧路径 symlink。
