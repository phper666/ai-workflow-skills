# 真实触发 Eval

用真实 fresh session 执行 `evals/evals.json` 的 41 条用例（覆盖全部 15 个 skill，均含 should_trigger + should_not_trigger；其中 34 条为历史 live 基线，新增 5 条 intake 用例待 live 重跑；2026-12-28 新增 `git-resolve-conflicts-001/002` 已单跑 live 2/2 PASS，结果 `results/opencode-git-resolve-conflicts.json`），验证 skill 描述与全局路由能否让 agent 在正确场景加载目标 skill、且不在负向场景误加载。

## 判定规则

- 从 agent 事件流提取 `skill` 工具调用：
  - opencode：`tool_use` 事件中 `part.tool == "skill"` → `part.state.input.id`
  - dsh headless：`tool_call` 事件中 `tool == "skill"` → `input.name`
  - pi（1.10.0，`--print --mode json`）：`tool_execution_start` 事件；`toolName == "skill"` 用 `args.name/id`，否则解析 `args` 中 `([A-Za-z0-9_.-]+)/SKILL.md`（Pi 用 `read` 工具读取 SKILL.md）；最终文本取 assistant `message_end` 的 text block
  - claude-code（2.1.353，`-p --output-format stream-json --verbose`）：`assistant` 事件 `message.content` 中 `tool_use.name == "Skill"` 取 `input.skill`（回退匹配读取 `SKILL.md` 路径）；最终文本取 `result` 事件或 assistant text block
  - cline（3.0.77，`-c <workdir> --json -P opencode-go -m deepseek-v4.1-flash`）：`agent_event.contentType=tool` 且 `toolName=skills` 取 `input.skill`；最终文本取 `run_result.text`
  - gemini-cli（0.74.1，`-m ... -p prompt --yolo --skip-trust --output-format stream-json`）：`type=tool_use` 且 `tool_name=activate_skill` 取 `parameters.name`；最终文本取 assistant `message` content
  - kimi-code-cli（2.10.1，`-p prompt --output-format stream-json -m deepseek-v4.1-flash`）：assistant `tool_calls[].function.name == "Skill"` 取 `arguments.skill`；最终文本取 assistant `content`
  - qwen-code（0.30.8，`-p --auth-type openai -m deepseek-v4.1-flash -y --output-format stream-json`）：assistant `message.content[].tool_use` 且 `name == "skill"` 取 `input.skill`；最终文本取 `result` 或 assistant text
- `should_trigger`：目标 skill 被加载 → PASS（触发 eval 只判定触发；后续执行超时/非 0 退出单独记录在 `timed_out` / `exit_code`）
- `should_not_trigger`：目标 skill 未被加载且进程 exit 0、未超时 → PASS
- 每条用例使用独立临时 git 仓库（`README.md` + baseline commit），不读取/修改仓库业务文件；失败项保存 prompt、触发列表、退出码与输出摘录。

## 用法

```bash
# opencode（同模型显式指定）
python3 evals/trigger-eval/run_eval.py --platform opencode \
  --model opencode-go/deepseek-v4.1-flash --workers 2 --timeout 180 \
  --output evals/trigger-eval/results/opencode.json

# dsh-harness headless（用 patch 注入同模型 provider/default-model；需 OPENCODE_GO_API_KEY 或 ~/.dsh/.credentials.yaml）
python3 evals/trigger-eval/run_eval.py --platform dsh \
  --model deepseek-v4.1-flash \
  --dsh-patch ~/.dsh/profiles/hull/cordis.patch.yml \
  --workers 2 --timeout 180 \
  --output evals/trigger-eval/results/dsh.json

# pi（本地已配置 ~/.pi/agent/models.json：展示名 dsv4.1flash-1214 → API id deepseek-v4.1-flash；auth.json 存 opencode-go key）
python3 evals/trigger-eval/run_eval.py --platform pi \
  --model opencode-go/dsv4.1flash-1214 --workers 2 --timeout 240 \
  --output evals/trigger-eval/results/pi.json

# claude-code（~/.claude/settings.json env 配 OpenCode Go Anthropic 入口 + token；~/.claude/skills 由 agents-sync 镜像）
python3 evals/trigger-eval/run_eval.py --platform claude-code \
  --model opencode-go/deepseek-v4.1-flash --workers 3 --timeout 240 \
  --output evals/trigger-eval/results/claude-code.json

# cline / kimi-code-cli / qwen-code / gemini-cli（配置分别见 adapters/platform/*.md）
python3 evals/trigger-eval/run_eval.py --platform cline \
  --model opencode-go/deepseek-v4.1-flash --workers 2 --timeout 240 \
  --output evals/trigger-eval/results/cline.json
python3 evals/trigger-eval/run_eval.py --platform kimi-code-cli \
  --model opencode-go/deepseek-v4.1-flash --workers 2 --timeout 240 \
  --output evals/trigger-eval/results/kimi-code-cli.json
python3 evals/trigger-eval/run_eval.py --platform qwen-code \
  --model opencode-go/deepseek-v4.1-flash --workers 2 --timeout 240 \
  --output evals/trigger-eval/results/qwen-code.json
python3 evals/trigger-eval/run_eval.py --platform gemini-cli \
  --model opencode-go/deepseek-v4.1-flash --workers 2 --timeout 240 \
  --output evals/trigger-eval/results/gemini-cli.json

# 单条调试
python3 evals/trigger-eval/run_eval.py --platform opencode --case git-pr-001
```

- opencode 默认模型如未传 `--model` 则走本机默认；需要同模型对比时显式传 `--model`。
- dsh 需要 `--dsh-patch`（或环境变量 `DSH_PATCH`）提供 `opencode-go/deepseek-v4.1-flash` provider 与默认模型覆盖。
- pi 需要：`~/.pi/agent/AGENTS.md`（agents-sync symlink → `~/.agents/AGENTS.md`，Pi 1.10.0 实测可加载；legacy 安装写实体文件也可）、`~/.pi/agent/APPEND_SYSTEM.md`（模板 `platforms/pi/APPEND_SYSTEM.md`，`install.sh --platform pi` 自动安装）、`~/.pi/agent/settings.json` 合并 `{"defaultThinkingLevel":"high"}`；不配路由提示时全量仅 15–17/19。
- claude-code 需要：`~/.claude/settings.json` 的 `env` 配 `ANTHROPIC_BASE_URL=https://opencode.ai/inference/go/anthropic`、`ANTHROPIC_AUTH_TOKEN`（OpenCode Go API key）、`ANTHROPIC_MODEL/ANTHROPIC_DEFAULT_*_MODEL=deepseek-v4.1-flash`；`~/.claude/skills` 镜像与 `~/.claude/CLAUDE.md` symlink 由 `agents-sync --fix` 创建。
- cline 需要：`cline auth -p opencode-go -k "$OPENCODE_GO_API_KEY" -m deepseek-v4.1-flash`（写入 `~/.cline/data/settings/providers.json`，0600）；内置 `opencode-go` provider 自动带 `x-opencode-session`，无需本地代理。
- kimi-code-cli 需要：`~/.kimi-code/config.toml` 配 `opencode-go` OpenAI 兼容 provider（`customHeaders` 必填 `x-opencode-session`）+ `OPENCODE_GO_API_KEY`。
- qwen-code 需要：`~/.qwen/settings.json` 的 `modelProviders.openai[0]` + 动态 `${session_id}` customHeaders + `outboundCorrelation.allowDynamicHeaderValues: true` + `OPENCODE_GO_API_KEY`。
- gemini-cli 需要：`~/.gemini/settings.json` 中 `security.auth.selectedType=gemini-api-key`；env `GOOGLE_GEMINI_BASE_URL=https://opencode.ai/inference/go/google`、`GOOGLE_API_KEY`/`GEMINI_API_KEY`、`GEMINI_MODEL=deepseek-v4.1-flash`、`GEMINI_CLI_CUSTOM_HEADERS=x-opencode-session: <id>`（缺 session header 会被 OpenCode Go 拒绝；runner 每次注入唯一值）。
- 同时跑多平台/复测时，确保 `~/.agents/skills/phper666-*` 指向目标分支（本轮临时指向 pilot 后恢复，校验 `RESTORED_OK=True`）。
- `--case` 可重复；`--workers` 控制并发；`--json` 输出完整结果；`--output` 写入 JSON 结果文件。

## 结果

见 [RESULTS.md](RESULTS.md)，原始结果 JSON 在 `results/`。
