# Codex / OpenAI 平台适配

- 元数据：`adapters/platform/codex/openai.yaml`（原 `phper666-teamflow-story-to-contract/agents/openai.yaml`，保留兼容 symlink）
- 该文件含 `interface` 平台元数据与 `dependencies.tools` 载体工具映射；工具映射部分后续可再拆到 `adapters/carrier/`（M4 处理）
- 安装/指令入口与能力矩阵待 M4 实测并补 `platforms/codex/manifest.yml`
- 降级：无 MCP → 只读 + 本地草稿 + dry-run；无 hooks → skill 末尾校验命令 + CI 兜底；无 subagent → 顺序切换视角
