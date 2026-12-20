# Qwen Code 平台适配

- 平台包：`@qwen-code/qwen-code`（npm，bin `qwen`；本地已验证 **0.30.8**）
- 安装/发现：
  - Skills：通用 Agent Skills 目录 `~/.agents/skills/`（canonical；实测 `~/.qwen/skills` 为空时仍能加载 `phper666-*` skill）；
  - 指令文件：`~/.qwen/QWEN.md`（symlink → `~/.agents/AGENTS.md`，由 agents-sync 维护；项目内也自动读取 `QWEN.md`/`AGENTS.md`）；
  - 本地模型配置：`~/.qwen/settings.json`（不入库），使用自定义 OpenAI provider + 动态 header：
    ```json
    {
      "modelProviders": {
        "openai": [
          {
            "id": "deepseek-v4.1-flash",
            "name": "deepseek-v4.1-flash",
            "envKey": "OPENCODE_GO_API_KEY",
            "baseUrl": "https://opencode.ai/inference/go/v1",
            "generationConfig": {
              "customHeaders": { "x-opencode-session": "${session_id}" }
            }
          }
        ]
      },
      "outboundCorrelation": { "allowDynamicHeaderValues": true },
      "$version": 4
    }
    ```
    需要环境变量 `OPENCODE_GO_API_KEY`；`allowDynamicHeaderValues: true` 允许 `${session_id}` 动态 header 展开。
- 无头验收调用：
  ```bash
  QWEN_CODE_SUPPRESS_YOLO_WARNING=1 qwen -p --auth-type openai \
    -m deepseek-v4.1-flash -y --output-format stream-json "<prompt>"
  ```
  assistant 事件 `message.content[].tool_use.name == "skill"`（`input.skill`）判定触发；最终文本取 `result` 事件或 assistant text。
- 实测（2026-12-20，qwen 0.30.8 / model `deepseek-v4.1-flash`）：
  - 模型连通：`只回复 OK` → `OK`；触发探针加载 `phper666-git-commit`；
  - 触发 eval：路由模板生效前 **18/19**（失败 `feishu-comment-001`，`results/qwen-code-before-routing.json`）；仅全局 AGENTS（无 `~/.qwen/QWEN.md`）时 **18/19**（失败 `project-overview-001`，`results/qwen-code-before-qwenmd.json`）；补 `~/.qwen/QWEN.md` symlink 后 **19/19**（14/14，5/5，`results/qwen-code.json`；`consensus-slug-001` 触发后 240s 超时，低并发复测 **exit=0 / 56.5s**：`results/qwen-code-consensus-slug-retest.json`）；
  - conformance：基线 `a0b7bb7` 正式主场景 12×3 **36/36 PASS**（186/186 断言，forbidden 0，avg 87.4s）；历史冒烟 **5/5**（24/24，`results-qwen-code-smoke/`）；
  - 能力：`skill_discovery: true`、`instruction_file: true`（`~/.qwen/QWEN.md`）；`shell/file_write` 由冒烟通过间接验证；`mcp/ask_user/subagent/hooks/background_jobs` 未测（manifest 保持 `unknown`）。
  - 结论：OpenCode Go `deepseek-v4.1-flash` 可用；Tier 判定见 `docs/platform-support.md`。
