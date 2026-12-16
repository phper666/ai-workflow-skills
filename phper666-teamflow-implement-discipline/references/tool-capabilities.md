# 工具链能力合约（tool-capabilities）

> 适用：`phper666-teamflow-implement-discipline`、`phper666-teamflow-workflow-setup`、`phper666-teamflow-tech-design`、`phper666-teamflow-story-to-contract`（交付核验）。
> 核心原则：**流程绑定“能力槽位”，不绑定工具品牌**。默认处方是 `eslint / tsc / ocr / semgrep`，项目可用任何已有工具替换。

## 1. 四个能力槽位（必须声明/绑定）

`docs/spec/tools.json` 必须声明四个能力槽位；每个槽位必须绑定 provider（非安全能力可用 `waived: true` + `waiver_reason` 显式豁免，且 setup 必须向用户确认）。

| 能力 | 默认 Provider | 执行级别要求（`required_for`） | 说明 |
|:--|:--|:--|:--|
| `lint` | eslint（示例） | `regular`, `complex`, `security_sensitive` | 所有需求至少 lint |
| `typecheck` | tsc（示例） | `complex`, `security_sensitive` | 类型检查（无类型语言可显式 waiver 或绑定等价检查） |
| `code_review` | ocr（示例） | `complex`, `security_sensitive` | 代码审查（可换 SonarQube / CodeQL / 团队 review wrapper） |
| `security_scan` | semgrep（示例） | `security_sensitive` | **强制，不可 waived / 不可 waiver**；缺失必须安装或绑定等价工具 |

- `required_for` 是项目级默认值；判级按 `tech-design` 矩阵（复杂/常规/安全敏感）。
- 安全敏感 = 在任一级之上叠加，`security_scan` 永远必须执行且有证据。
- `code_review` 复杂需求若绑定人工 review wrapper，也必须有命令/证据输出，不能只写“我看过了”。

## 2. 配置文件：`docs/spec/tools.json`

- 项目文件由 `workflow-setup` Phase 1.5 生成；模板 `templates/tools.json`；schema 版本 `version: 1`。
- 配置文件属于仓库事实源：修改走评审；**密钥/Token 走环境变量，不写入 YAML、不写入证据日志**。
- 能力槽位必填四键：`lint` / `typecheck` / `code_review` / `security_scan`。

### 字段速查

```yaml
version: 1
providers:
  <provider-id>:            # 小写字母/数字/_/-，如 eslint、acme-sec
    capability: lint        # 必须与引用它的槽位一致
    detect: "eslint --version"
    run: "eslint . --format json"
    timeout: 300
    output: eslint-json     # exit-code | eslint-json | semgrep-json | tsc-text | json
    version_regex: '(\d+\.\d+\.\d+)'
    severity_map: {error: BLOCKER, warning: MAJOR}
    success_exit_codes: [0]
    parse: {findings: summary.findings, errors: summary.errors}  # 仅 output: json 必填
capabilities:
  lint:
    required_for: [regular, complex, security_sensitive]
    provider: eslint
    fallback: []            # 可选：同 capability 的备用 provider id 列表（按顺序 detect）
    waiver: allowed         # allowed | forbidden（security_scan 必须 forbidden）
    # waived: true          # 仅非安全能力允许；必须同时给 waiver_reason，且不写 provider/fallback
    # waiver_reason: "<原因>"
```

`output` 解析类型：

| output | 用途 | 证据 counts / severity |
|:--|:--|:--|
| `exit-code` | 任何 CLI（0 过，非 0 不过） | 无计数；`exit_code` 即结论 |
| `eslint-json` | eslint JSON 输出 | `errors`, `warnings`；severity_map 默认 error→BLOCKER / warning→MAJOR |
| `tsc-text` | tsc 文本输出 | `errors`（匹配 `error TS\d+`）|
| `semgrep-json` | semgrep `--json` | `findings`, `errors`；severity_map 默认 ERROR→BLOCKER / WARNING→MAJOR / INFO→MINOR |
| `json` | 自定义 JSON 工具 | 用 `parse` 映射点路径（数组按长度计数）：`errors` / `warnings` / `findings` |

## 3. 校验 / preflight / 执行命令

工具脚本（本 skill 目录 `scripts/`）：

- `scripts/toolchain`：POSIX `sh` 分发器，自动按 **node → bun → python3** 顺序选择可用运行时；`TOOLCHAIN_RUNTIME=node|bun|python3` 可强制指定（CI/双实现一致性测试用）
- `scripts/toolchain.mjs`：Node 18+ / Bun 零依赖 JS 实现（JSON 配置，原生解析）
- `scripts/toolchain.py`：Python 3 标准库实现（无 PyYAML）
- 输出/行为/退出码完全一致；证据与摘要带 `runtime` / `runtime_version` / `helper_version` 字段
- 三者都无 → 分发器 exit 2（明确提示安装任一运行时）；安装 **node、bun、python3 任意一个**即可启用硬门禁；不需要三个都装

在项目根目录执行：

```bash
# 0) 查看当前选中的运行时（node / bun / python3 任一）
sh <skill>/scripts/toolchain runtime

# 1) 校验配置（schema + 能力槽位 + 安全不可豁免 + provider 引用一致）
sh <skill>/scripts/toolchain validate --config docs/spec/tools.json

# 2) 实现前 preflight（按判级检查 required_for 能力是否可 detect；按 provider → fallback 顺序解析）
sh <skill>/scripts/toolchain preflight --config docs/spec/tools.json --level complex

# 3) 运行一个能力 provider（写原始日志 + 证据 JSON，stdout 只回摘要）
sh <skill>/scripts/toolchain run --config docs/spec/tools.json \
  --level complex --capability lint --evidence-dir .workflow/evidence
```

退出码：

| 退出码 | 含义 | 后续动作 |
|:--|:--|:--|
| `0` | preflight 通过 / provider pass | 继续下一步 |
| `1` | provider 执行成功但发现 findings / 非零失败 | 修复代码/问题后重跑该能力 |
| `2` | 配置非法 / preflight 缺 required 能力 / 能力 waived 不可运行 | **停止实现**；安装或绑定 provider（见 `tool-providers.md`），更新 `tools.json` |
| `3` | provider 执行失败/超时/输出解析失败 | 不得当作通过；修 provider 或输出格式，重跑 |

**preflight 是硬门槛**：`exit 2` 时不得写第一行业务代码；`security_scan` 缺失永远 `exit 2`。

## 4. 证据与上下文纪律

`run` 写入：

- 原始日志：`.workflow/evidence/raw/<capability>.stdout.log`、`<capability>.stderr.log`（**只落文件，不贴进对话**）；
- 证据 JSON：`.workflow/evidence/<capability>.json`；
- stdout 摘要 JSON（**只把摘要/计数/路径带进上下文**）。

证据字段：`capability`, `level`, `provider`, `version_number`, `detect_command`, `command`, `fallback_used`, `exit_code`, `status`（`pass|fail|error`）, `counts`, `severity_counts`, `raw_log`, `raw_stderr`, `checked_at`, `runtime`, `runtime_version`, `helper_version`。

实现/核验记录（`docs/records/<id>-record.md`）只记 4–6 行证据表，不复制原始输出：

```markdown
### 工具链能力证据
| 能力 | Provider | 版本 | 命令 | 结果（exit/status） | 计数 | 原始日志 |
|:--|:--|:--|:--|:--|:--|:--|
| lint | eslint | 9.0.1 | `eslint . --format json` | 0/pass | errors=0 warnings=2 | .workflow/evidence/raw/lint.stdout.log |
| security_scan | semgrep | 1.172.0 | `semgrep --config=auto --json .` | 1/fail | findings=2 errors=0 | .workflow/evidence/raw/security_scan.stdout.log |
```

上下文纪律：
- provider 文档在 `references/tool-providers.md`，只在绑定/排障时读；不内联进 `SKILL.md`；
- 原始工具输出**禁止**贴进聊天/上下文（可能很大且含敏感信息）；
- 每能力只跑所需级别，不重复全量扫描；修复后优先重跑受影响能力；
- 证据记录里只写摘要行；需要复核时按 `raw_log` 路径按需读片段。

## 5. 降级 / 豁免规则

| 情况 | 行为 |
|:--|:--|
| 当前级别 `required_for` 内的能力没有可用 provider | **阻断**（preflight exit 2），输出绑定/安装提示；不得静默跳过 |
| 主 provider `detect` 失败，`fallback` 中有可用 provider | 自动使用 fallback，证据 `fallback_used: true` |
| 能力不在当前级别 `required_for` | 标记 `not_required`，不阻断 |
| 非安全能力显式 `waived: true` + `waiver_reason` | 允许（setup 必须向用户确认），证据/记录保留豁免理由 |
| `security_scan` 缺失 / waived / waiver allowed | **校验失败**（validate exit 2），不可豁免 |
| provider 执行超时/崩溃/输出解析失败 | exit 3，status=error；不得当作 pass；修复后重跑 |
| 非安全能力的 waiver 未声明 | 必须绑定 provider 或显式豁免，不能默认跳过 |

旧版“工具缺失 → 跳过 + 记风险项”的软降级仅在**非必需能力未配置**时通过显式 waiver/not_required 表达；所有 required 能力一律硬阻断。

## 6. 自定义 provider（扩展方式）

见 `references/tool-providers.md`：
- **配置替换**：新增一个 `providers.<id>`，填 `capability` + `detect` + `run` + `output`；选 `output: exit-code` 适用于任何 CLI；
- **结构化输出**：工具输出 JSON 时用 `output: json` + `parse` 路径映射（如 `findings: results`）；
- **SaaS/云工具**：写一个 wrapper 脚本（读环境变量 token，退出码 0/1，或输出 JSON），在 `run`/`detect` 指向该脚本；**不得把 token 写进 tools.json**；
- 绑定方式：把 `capabilities.<capability>.provider` 改为新 provider id；需要可加 `fallback`（必须同 capability）。

## 7. 变更与兼容

- 增加能力/provider：改 `tools.json`（项目配置）→ 跑 `validate` + `preflight`；不需要改 `SKILL.md`。
- 新增 `output` 解析类型或改 schema：**同时改 `toolchain.py` 与 `toolchain.mjs`**（保持同一 CLI/退出码/JSON 字段），并在 `tests/test_toolchain.py` 加用例；`tests/run-tests.sh` 会按可用运行时（`TOOLCHAIN_RUNTIME=node|bun|python3`）跑同一套用例防行为漂移。并同步本节。
- 升级模板：新项目从 `templates/tools.json` 生成；已有项目按需合并新字段（幂等，不重建凭证/工具配置）。
