# Cline 平台适配

- 平台包：`cline`（npm，bin `cline`；本地已验证 **3.0.77**）
- 安装/发现：
  - Skills：通用 Agent Skills 目录 `~/.agents/skills/`（canonical；agents-sync 无需 platform mirror，manifest `skills_dir: ~/.agents/skills`）；
  - 指令文件：`~/.agents/AGENTS.md`（manifest 约定）；
  - 模型配置：Cline 内置 `opencode-go` provider（baseUrl `https://opencode.ai/inference/go/v1`，`stickySession` 自动注入 `x-opencode-session`），无需本地代理/customHeaders：
    ```bash
    cline auth -p opencode-go -k "$OPENCODE_GO_API_KEY" -m deepseek-v4.1-flash
    ```
    写入 `~/.cline/data/settings/providers.json`（0600，不入库）。
- 无头验收调用：
  ```bash
  CLINE_TRUST_WORKSPACE=1 cline -c <workdir> --json \
    -P opencode-go -m deepseek-v4.1-flash "<prompt>"
  ```
  CLI 会把不含空白的单 token prompt 误判为子命令，`evals/trigger-eval/run_eval.py` 与 `conformance/runner.py` 在末尾补空格规避；JSONL 中 `agent_event.contentType=tool` 且 `toolName=skills` 的 `input.skill` 用于判定 skill 加载。
- 实测（2026-12-20，cline 3.0.77 / model `deepseek-v4.1-flash`）：
  - 模型连通：`只回复 OK` → `OK`，无需额外 header 代理；
  - 触发 eval：路由模板生效前 **19/19**（r2；should_trigger 14/14，should_not_trigger 5/5）、v23 路由模板生效后 **19/19**（14/14，5/5，`results/cline.json`；`feishu-comment-001` 触发后 exit=1，低并发复测 exit=0 86.3s：`results/cline-feishu-retest.json`）；
  - conformance：基线 `a0b7bb7` 正式主场景 12×3 **36/36 PASS**（186/186 断言，forbidden 0，avg 108.2s）；历史冒烟 S01/S02/S05/S07/S09 **5/5**（24/24，`results-cline-smoke/`）；
  - 能力：`skill_discovery: true`（`skills` 工具加载 `phper666-*`）；`instruction_file: true`（读 `~/.agents/AGENTS.md`）；`shell/file_write` 由冒烟通过间接验证；`mcp/ask_user/subagent/hooks/background_jobs` 未测（manifest 保持 `unknown`）。
  - 结论：OpenCode Go `deepseek-v4.1-flash` 可用；Tier 判定见 `docs/platform-support.md`。
