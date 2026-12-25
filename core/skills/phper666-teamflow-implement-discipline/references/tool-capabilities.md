# 工具检查能力与配置合约（tool-capabilities）

> 适用：`phper666-teamflow-implement-discipline`、`phper666-teamflow-workflow-setup`、`phper666-teamflow-tech-design`、`phper666-teamflow-story-to-contract`。
> **定位：可选质量检查，不是流程门禁。** 配置了就跑并记录证据；没配置/没安装/没 runtime 就如实记风险，流程继续。
> 客户若要硬拦截，可在自己的 CI / 提交后钩子里调用本脚本的退出码；本流程不接入、不修改客户 CI。

## 1. 四个可选能力槽位（默认推荐，不强制全配）

| 能力 | 默认 provider | 说明（用户可理解） | 建议默认 `required_for` |
|:--|:--|:--|:--|
| `lint` | eslint | 代码规范/语法/风格/低级错误（可换 Biome、ruff、golangci-lint…） | regular / complex / security_sensitive |
| `typecheck` | tsc | 类型不匹配、字段拼错、空值/未定义风险（可换 mypy、pyright、go vet…） | complex / security_sensitive |
| `code_review` | ocr | 代码质量/可维护性/明显逻辑缺陷审查（可换 SonarQube、CodeQL、团队 review 脚本…） | complex / security_sensitive |
| `security_scan` | semgrep | 密钥泄露/漏洞/危险依赖（可换 gitleaks、trivy、Snyk、CodeQL…） | security_sensitive |

- **只配 1 个、2 个都可以**；四个都不配、或 `docs/spec/tools.json` 不存在也可以走流程。
- 未配置的能力在记录里写 `未配置`（不阻断、不伪造 pass）。
- 配置了 `code_review`/`security_scan` 等能力，发现的问题**不能静默忽略**：要么修复、要么记录风险/处置与责任人；但不自动阻断流程。
- 若 `security_scan` 被写入配置：发现问题不得静默忽略（修复或记录处置/责任人）；整个能力未配置属于“未验证风险”。不需要某项能力直接不配置（不写 capabilities 项，未配置=未验证风险）。

## 2. 配置文件：`docs/spec/tools.json`（可选存在、可选子集）

- 模板：`core/templates/tools.json`（默认处方 eslint/tsc/ocr/semgrep；按项目栈替换 provider）。
- 写入时机：`workflow-setup` Phase 1.5 可选配置（可跳过；可后续补装/补配置，幂等保留自定义）。
- 配置文件被视为仓库受信配置；密钥/Token 走环境变量，禁止写入 JSON/证据日志。`detect`/`run` 在项目根通过系统 shell 执行（等价于 `package.json` scripts），务必像代码一样评审后再合入；不要把不可信外部输入拼进命令。

### 最小结构

```json
{
  "version": 1,
  "providers": {
    "<provider-id>": {
      "capability": "lint | typecheck | code_review | security_scan",
      "detect": "eslint --version",
      "run": "eslint . --format json",
      "timeout": 300,
      "output": "eslint-json | tsc-text | semgrep-json | exit-code | json",
      "version_regex": "(\\d+\\.\\d+\\.\\d+)",
      "severity_map": {"error": "BLOCKER", "warning": "MAJOR"},
      "success_exit_codes": [0],
      "parse": {"findings": "summary.findings", "errors": "summary.errors"}
    }
  },
  "capabilities": {
    "lint": {
      "required_for": ["regular", "complex", "security_sensitive"],
      "provider": "eslint",
      "fallback": []
    }
  }
}
```

- `providers` / `capabilities` 可为空/部分；**未列出的能力 = 未配置**。
- 列出能力时：`provider` 必须引用同 `capability` 的 provider；`fallback` 必须同 capability；不需要某项能力时直接从 `capabilities` 省略（未配置=未验证风险）；`security_scan` 若配置则 findings 不得静默忽略。
- `output: json` 时 `parse` 必填：点路径映射 `errors` / `warnings` / `findings`（数组按长度计数）。
- `detect`/`run` 是项目根可执行的命令行；默认命令按项目实际包管理器调整（如 `npx --no-install eslint` / `pnpm exec eslint`）。

## 3. 校验 / 预检 / 执行（helper 与流程分层）

脚本（本 skill 目录 `scripts/`）：
- `scripts/toolchain`：POSIX sh 分发器，按 **node → bun → python3** 选择；`TOOLCHAIN_RUNTIME=node|bun|python3` 可强制；
- `scripts/toolchain.mjs`：Node 18+ / Bun 零依赖 JS 实现；
- `scripts/toolchain.py`：Python 3 标准库实现（无 PyYAML）；
- 三者都无 → exit 2（提示安装任一即可）；是否阻断由调用方决定，本流程记录后继续。

```bash
sh <skill>/scripts/toolchain runtime
sh <skill>/scripts/toolchain validate --config docs/spec/tools.json
sh <skill>/scripts/toolchain preflight --config docs/spec/tools.json --level <regular|complex|security_sensitive>
sh <skill>/scripts/toolchain run --config docs/spec/tools.json --level <级别> \
  --capability <lint|typecheck|code_review|security_scan> --evidence-dir .workflow/evidence
```

`preflight` 输出字段：`resolved` / `blocked`（已配置但 detect 失败）/ `not_required`（当前级别不要求）/ `not_configured`（未配置能力，不阻断）。`ok` 仅当没有 `blocked`；**流程把 preflight exit 2 / 未配置当“记录后继续”，不停止实现**。

| 退出码 | 语义（helper 供 CI/调用方使用） | 本流程默认行为 |
|:--|:--|:--|
| `0` | 配置合法 / preflight 无可解析问题 / provider pass | 记录 pass |
| `1` | provider 执行成功但 findings/非零失败 | 记录 findings；修复或记风险，不自动阻断 |
| `2` | 配置非法 / 已配置能力缺 provider / 能力未配置 run / 无 runtime | 记录原因/未验证风险，继续流程（安全类未配置记录风险，配置后 findings 不得静默忽略） |
| `3` | provider 执行失败/超时/解析错误 | 记录 error + 原因，不得当 pass；继续流程 |

客户若要在 CI/提交后钩子硬拦截：直接调用 `validate/preflight/run` 并使用其退出码（这是客户自己的门禁）。

## 4. 证据与上下文纪律

`run` 产生：
- 原始日志 `.workflow/evidence/raw/<capability>.stdout.log` / `.stderr.log`（**只落文件，不贴进对话**）；
- 证据 JSON `.workflow/evidence/<capability>.json`；
- stdout 摘要 JSON（**只带摘要/计数/路径进上下文**）。
- 同一 evidence 目录按**单写者**使用：证据/原始日志按 `<capability>` 固定文件名落盘，并发 `run` 会互相覆盖（摘要路径可能指向另一次运行）；需要并发时各自指定不同 `--evidence-dir`。

证据字段：`capability`, `level`, `provider`, `version_number`, `detect_command`, `command`, `fallback_used`, `exit_code`, `status`（`pass|fail|error`）, `counts`, `severity_counts`, `raw_log`, `raw_stderr`, `checked_at`, `runtime`, `runtime_version`, `helper_version`。

实现/核验记录只写 4–6 行证据表；未配置/未运行/错误/风险也记录清楚：

```markdown
### 工具检查状态
| 能力 | 状态 | Provider/版本 | 结果摘要 | 证据/说明 |
|:--|:--|:--|:--|:--|
| lint | pass | eslint 9.0.1 | errors=0 warnings=2 | .workflow/evidence/raw/lint.stdout.log |
| security_scan | 未配置 | — | 未验证风险 | 客户 CI 备注：待确认 |
```

上下文纪律：provider 文档/模板按需读；不内联完整 provider 目录；不把原始输出贴进对话；只重跑受影响能力。

## 5. 未配置 / 降级语义

| 情况 | 处理 |
|:--|:--|
| 能力未写入 `tools.json` | `not_configured`；流程继续；记录未验证风险 |
| 已配置 provider 但 detect 失败（没装/命令错） | `blocked`（preflight exit 2）；流程记录 `未安装/不可用 + 风险` 后继续 |
| provider 执行失败/解析错误（exit 3） | 记录 error；不得写成 pass；修 provider 或记录风险 |
| 无 runtime（node/bun/python3） | helper 不可执行 → 记录“未运行（无 runtime）”；安装任一后可用 / CI 可运行 |
| 用户未安装工具但以后想装 | `workflow-setup` Phase 1.5 重跑增量补装；检测已有→复用；确认后才安装；不覆盖自定义 |

## 6. 扩展 provider / 安装

见 `references/tool-providers.md`：
- 替换 provider 只需改 `docs/spec/tools.json`；
- 自定义 CLI：`output: exit-code` 最小可用；JSON 输出用 `output: json` + `parse`；
- SaaS/wrapper：环境变量 token，不写入配置，不打印 token；
- 安装建议是元数据（项目本地优先/用户级/全局）——用户选择 `[1] 推荐默认` 即视为授权自动安装缺失默认工具（不升级已有、不 sudo）；自定义 provider/手动补装仍需用户确认。

## 7. 变更与测试

- 改 schema/输出解析：**同时改 `toolchain.py` 与 `toolchain.mjs`**，保持相同 CLI/退出码/JSON 字段；在下节测试加用例。
- 测试：`sh tests/run-tests.sh`（需 Python 3 驱动测试），对可用 runtime（`TOOLCHAIN_RUNTIME=node|bun|python3`）各跑同一套 `tests/test_toolchain.py`，防行为漂移。
- 模板更新：新项目从 `core/templates/tools.json` 生成；已有项目按需合并字段（幂等，不重建凭证/工具配置）。
- 质量规范/经验升级：`docs/quality/` 标准 `CQ-Sxxx`、审查清单 `CR-xxx`；经验在 `docs/lessons/`，升级去向写 `promoted_to`（不新建工具门禁 skill）。
