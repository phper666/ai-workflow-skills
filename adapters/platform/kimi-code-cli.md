# Kimi Code CLI 平台适配

- 平台包：`@moonshot-ai/kimi-code`（npm，bin `kimi`；本地已验证 **2.10.1**）
- 安装/发现：
  - Skills：通用 Agent Skills 目录 `~/.agents/skills/`（canonical；manifest `skills_dir: ~/.agents/skills`）；
  - 指令文件：`~/.agents/AGENTS.md`（manifest 约定；路由模板更新后失败用例恢复，证明已加载）；
  - 本地模型配置：`~/.kimi-code/config.toml`（0600，不入库），使用 provider `opencode-go`（OpenAI 兼容入口）：
    ```toml
    default_model = "deepseek-v4.1-flash"

    [providers.opencode-go]
    type = "openai"
    base_url = "https://opencode.ai/inference/go/v1"
    api_key_env = "OPENCODE_GO_API_KEY"
    customHeaders = { "x-opencode-session" = "ses_kimi_workflow" }

    [models."deepseek-v4.1-flash"]
    provider = "opencode-go"
    model = "deepseek-v4.1-flash"
    max_context_size = 1048576
    max_output_size = 65536
    ```
    需要环境变量 `OPENCODE_GO_API_KEY`；不配置 `customHeaders` 时请求会因缺少 `x-opencode-session` 失败。
- 无头验收调用：
  ```bash
  kimi -p "<prompt>" --output-format stream-json -m deepseek-v4.1-flash
  ```
  assistant 消息 `tool_calls[].function.name`=`Skill`（`arguments.skill`）判定触发；最终文本取 assistant `content`。
- 实测（2026-12-20，kimi 2.10.1 / model `deepseek-v4.1-flash`）：
  - 模型连通：`只回复 OK` → `OK`（配置 customHeaders 后）；`kimi doctor config` 校验通过；
  - 触发 eval：路由模板生效前 **17/19**（失败 `project-overview-002`、`feishu-comment-001`，`results/kimi-code-cli-before-routing.json`）；v23 路由模板生效后 **19/19**（14/14，5/5，`results/kimi-code-cli.json`；`consensus-slug-001` 触发后 240s 超时，低并发复测 **exit=0 / 56.1s**：`results/kimi-code-cli-consensus-slug-retest.json`）；
  - conformance：基线 `a0b7bb7` 正式主场景 12×3 **36/36 PASS**（186/186 断言，forbidden 0，avg 66.0s）；历史冒烟 **5/5**（24/24，`results-kimi-code-cli-smoke/`）；
  - 能力：`skill_discovery: true`、`instruction_file: true`；`shell/file_write` 由冒烟通过间接验证；`mcp/ask_user/subagent/hooks/background_jobs` 未测（manifest 保持 `unknown`）。
  - 结论：OpenCode Go `deepseek-v4.1-flash` 可用；Tier 判定见 `docs/platform-support.md`。
