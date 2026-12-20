# Gemini CLI 平台适配

- 平台包：`@google/gemini-cli`（npm，bin `gemini`；本地已验证 **0.74.1**）
- 安装/发现：
  - Skills：`~/.gemini/skills/`（agents-sync 逐 skill symlink）+ 原生读取 `~/.agents/skills/`；同时存在时 CLI 会提示同名 skill 冲突并按后加载覆盖（实测 `add-feature` 等被 `~/.agents/skills` 版本覆盖），两处指向同一 canonical 不影响执行；
  - 指令文件：`~/.gemini/GEMINI.md`（symlink → `~/.agents/AGENTS.md`，由 agents-sync 维护）；
  - 本地模型配置（OpenCode Go Gemini API 入口）：
    - `~/.gemini/settings.json` 需要 `"security": {"auth": {"selectedType": "gemini-api-key"}}`（否则 `Invalid auth method selected`，rc 41；仅设 `GEMINI_DEFAULT_AUTH_TYPE` 无效）；
    - 环境变量：
      - `GOOGLE_GEMINI_BASE_URL=https://opencode.ai/inference/go/google`（OpenCode Go 的 `/google/v1beta` 入口）；
      - `GOOGLE_API_KEY=$OPENCODE_GO_API_KEY` 与 `GEMINI_API_KEY=$OPENCODE_GO_API_KEY`（两者都设可用，CLI 优先用 `GOOGLE_API_KEY`）；
      - `GEMINI_MODEL=deepseek-v4.1-flash`；
      - `GEMINI_CLI_CUSTOM_HEADERS="x-opencode-session: <session-id>"`（必需；缺少时 API 返回 `MissingSessionID`，runner 每次运行注入唯一 id）。
- 无头验收调用：
  ```bash
  gemini -m deepseek-v4.1-flash -p "<prompt>" --yolo --skip-trust --output-format stream-json
  ```
  `stream-json` 事件：`type=tool_use`（`tool_name=activate_skill`，`parameters.name=<skill>`）判定 skill 加载；`message`/`result` 取最终文本。
- 实测（2026-12-20，gemini 0.74.1 / model `deepseek-v4.1-flash`）：
  - 模型连通：`只回复 OK` → `OK`；
  - 触发 eval：**19/19**（should_trigger 14/14，should_not_trigger 5/5，`results/gemini-cli.json`），但 `feishu-comment-001` 在加载目标 skill 后触发 240s 超时（exit=124）；低并发复测 **exit=0 / 308.5s**（`results/gemini-cli-feishu-retest.json`），执行慢风险保留；
  - conformance：基线 `a0b7bb7` 正式主场景 12×3 **36/36 PASS**（186/186 断言，forbidden 0，avg 206.6s；S05 单次 783.2s 较慢）；历史冒烟 **5/5**（24/24，`results-gemini-cli-smoke/`）；
  - 能力：`skill_discovery: true`、`instruction_file: true`；`shell/file_write` 由 S01 通过间接验证；`mcp/ask_user/subagent/hooks/background_jobs` 未测（manifest 保持 `unknown`）。
  - 结论：OpenCode Go `deepseek-v4.1-flash` 可通过 Gemini API 兼容入口使用；头部依赖环境变量，Tier 判定见 `docs/platform-support.md`。
