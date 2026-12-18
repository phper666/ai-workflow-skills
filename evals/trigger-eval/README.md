# 真实触发 Eval

用真实 fresh session 执行 `evals/evals.json` 的 19 条用例，验证 skill 描述与全局路由能否让 agent 在正确场景加载目标 skill、且不在负向场景误加载。

## 判定规则

- 从 agent 事件流提取 `skill` 工具调用：
  - opencode：`tool_use` 事件中 `part.tool == "skill"` → `part.state.input.id`
  - dsh headless：`tool_call` 事件中 `tool == "skill"` → `input.name`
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

# 单条调试
python3 evals/trigger-eval/run_eval.py --platform opencode --case git-pr-001
```

- opencode 默认模型如未传 `--model` 则走本机默认；需要同模型对比时显式传 `--model`。
- dsh 需要 `--dsh-patch`（或环境变量 `DSH_PATCH`）提供 `opencode-go/deepseek-v4.1-flash` provider 与默认模型覆盖。
- `--case` 可重复；`--workers` 控制并发；`--json` 输出完整结果；`--output` 写入 JSON 结果文件。

## 结果

见 [RESULTS.md](RESULTS.md)，原始结果 JSON 在 `results/`。
