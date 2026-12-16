# 工具链 Provider 参考（默认处方 + 自定义适配）

> 配置落点：`docs/spec/tools.json`（模板 `templates/tools.json`）；能力合约见 `tool-capabilities.md`。
> 默认处方不是强制品牌：**优先用项目已有工具替换**；没有对应能力工具时，setup 必须让用户安装/绑定或对非安全能力显式 waiver。

## 1. 默认处方（四个能力槽位）

| 能力 | 默认 provider | detect | run | output | 备注 |
|:--|:--|:--|:--|:--|:--|
| lint | eslint | `eslint --version` | `eslint . --format json` | `eslint-json` | 局部安装可用 `npx --no-install eslint` / `pnpm exec eslint` |
| typecheck | tsc | `tsc --version` | `tsc --noEmit` | `tsc-text` | 项目实际可用 vue-tsc/其他；无类型语言显式 waiver 或等价检查 |
| code_review | ocr | `ocr --version` | `ocr review --audience agent` | `exit-code` | 需先配置 ocr（auth/provider）；只在 git diff 场景有效 |
| security_scan | semgrep | `semgrep --version` | `semgrep --config=auto --json .` | `semgrep-json` | **强制能力，不可豁免**；缺 semgrep 时绑定等价 gitleaks/trivy/CodeQL wrapper 或安装 |

> 检测/运行命令必须是能在项目根目录直接执行的命令行；命令字符串为仓库受信配置（评审后才能改）。
> 默认 `detect`/`run` 是示例；**以项目实际工具命令为准**。Windows/不同包管理器命令自行调整。

## 2. 按语言/栈替换（示例）

| 能力 | JS/TS | Python | Go | Rust | 通用 |
|:--|:--|:--|:--|:--|:--|
| `lint` | eslint / biome | ruff | golangci-lint | clippy | 任意 lint CLI（`output: exit-code`） |
| `typecheck` | tsc | mypy / pyright | go vet | cargo check | 任意类型检查 CLI |
| `code_review` | ocr / SonarQube wrapper | ocr / ruff review wrapper | ocr / 静态分析 wrapper | ocr / clippy wrapper | 团队 review 脚本（必须输出退出码/JSON） |
| `security_scan` | semgrep / CodeQL / Snyk | semgrep / bandit / trivy | semgrep / gosec / trivy | semgrep / cargo audit | gitleaks / trivy / 依赖扫描 |

替换步骤：
1. 在 `templates/tools.json` 基础上，在 `docs/spec/tools.json` 增加 provider（或改现有 provider 的 `command`/`output`）；
2. 把 `capabilities.<capability>.provider` 指向新 provider id（可留旧 provider 进 `fallback`）；
3. 执行 `sh <skill>/scripts/toolchain validate --config docs/spec/tools.json`；
4. 执行 `preflight` 冒烟；失败按提示修命令/安装。

## 3. 自定义 Provider 模板

### 3.1 任何 CLI：`exit-code`（最小可用）

```yaml
providers:
  ruff:
    capability: lint
    detect: "ruff --version"
    run: "ruff check ."
    timeout: 120
    output: exit-code
    version_regex: 'ruff (\d+\.\d+\.\d+)'
```

退出码 0 = pass；非 0 = fail（发现/失败）。注意：`exit-code` 无法区分“发现问题”和“工具崩溃”，需要区分时用 JSON 输出 + `output: json`。

### 3.2 自定义 JSON 输出：`output: json` + `parse`

```yaml
providers:
  acme-sec:
    capability: security_scan
    detect: "acme-sec --version"
    run: "acme-sec scan --json ."
    timeout: 300
    output: json
    version_regex: '(\d+\.\d+\.\d+)'
    parse:
      findings: summary.findings   # 数值或数组（数组取长度）
      errors: summary.errors
```

约定：
- 路径支持点号访问对象字段 + 数组下标（`results.0.count`）；
- `errors`/`findings` 任一 > 0 或退出码非 `success_exit_codes`（默认 `[0]`）→ fail；
- `warnings` 只记录，不判 fail；
- 解析失败 → runner 退出码 3（status=error），必须修复 provider 输出，不得视为通过。

### 3.3 SaaS / 需要认证的工具：wrapper 脚本

例如 SonarQube / Snyk / 私有扫描平台：
- 在项目 `scripts/toolchain/<provider>.sh` 写 wrapper：从环境变量读 token（如 `SONAR_TOKEN`），调用 API/CLI，输出 JSON 或 0/1 退出码；
- `tools.json` 只写 `detect: "bash scripts/toolchain/sonar.sh --version"` / `run: "bash scripts/toolchain/sonar.sh"`，**不要写 token**；
- 证据日志由 `scripts/toolchain` 执行器落盘：注意不要把 token 打出来；wrapper 输出前做脱敏；
- 若输出为 JSON，优先用 `output: json` + `parse`，比 exit-code 更可核验。

## 4. 绑定/排障检查清单

- [ ] `docs/spec/tools.json` 四个能力槽位都存在，未绑定非安全能力已写明 `waived: true` + `waiver_reason`
- [ ] `security_scan.waiver: forbidden` 且实际绑定 provider（semgrep 或等价工具）
- [ ] `validate` exit 0
- [ ] `preflight --level <当前级别>` exit 0（fallback 可用时显示 `fallback_used: true`）
- [ ] 每个能力 `run` 后：exit 0/1 或 3；`raw_log` 落盘；证据表 4–6 行进 record
- [ ] 缺能力时先安装/绑定/替换，不靠 AI 口头“已 review”；无法解决则停止实现并报告

## 5. 常见问题

**Q：项目已有其他 lint/typecheck/review/security 工具，怎么接？**
A：在 `providers` 里加 adapter（`capability` 填对应槽位，填 `detect`/`run`/`output`），把 `capabilities.<槽位>.provider` 指过去即可；不改 skill 代码。

**Q：缺工具会打折扣吗？**
A：会。所以现在 `workflow-setup` 必须绑定；实现前 `preflight` 对 required 能力硬阻断（安全敏感永不可豁免）；普通需求也必须 lint。工具质量/覆盖仍取决于你选的 provider——证据里记录 provider + 版本 + 原始日志，便于审计。

**Q：会不会把上下文撑爆？**
A：不会内联 provider 文档/原始输出。配置 ~30–60 行；SKILL 只增 preflight/读取配置的十几行；provider 说明只在 setup/排障时读；`run` stdout 只回摘要，原始输出只落 `.workflow/evidence/raw/`。
