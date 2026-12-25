# 工具检查 Provider 参考（默认推荐 + 自定义 + 安装/补装）

> 配置落点：`docs/spec/tools.json`（模板 `core/templates/tools.json`）；能力合约见 `tool-capabilities.md`。
> **工具检查是可选质量检查，不是流程门禁。** 只配 1–2 项、甚至不配，都不影响流程；未配置/未安装如实记录“未验证风险”。

## 1. 默认推荐处方（四项都可选，可只配一部分）

| 能力 | 默认 provider | 用户可理解的作用 | detect / run 示例 | output |
|:--|:--|:--|:--|:--|
| `lint` | eslint | 代码规范/语法/风格/低级错误 | `eslint --version` / `eslint . --format json` | `eslint-json` |
| `typecheck` | tsc | 类型不匹配、字段拼错、空值/undefined 风险 | `tsc --version` / `tsc --noEmit` | `tsc-text` |
| `code_review` | ocr | 代码质量/可维护性/明显逻辑缺陷审查 | `ocr --version` / `ocr review --audience agent` | `exit-code` |
| `security_scan` | semgrep | 密钥泄露/漏洞/危险依赖 | `semgrep --version` / `semgrep --config=auto --json .` | `semgrep-json` |

> 默认处方偏 JS/TS 示例；非 JS/TS 项目按技术栈替换（见下表）。命令是项目根可直接运行的命令；局部安装可用 `npx --no-install eslint` / `pnpm exec eslint` 等。

## 2. 按技术栈替换（示例）

| 能力 | JS/TS | Java/Maven | Python | Go | Rust | 通用 |
|:--|:--|:--|:--|:--|:--|:--|
| `lint` | eslint / biome | checkstyle / spotless（`mvn -q -DskipTests checkstyle:check` / `mvn -q spotless:check`） | ruff | golangci-lint | cargo clippy | 任意 lint CLI（`output: exit-code`） |
| `typecheck` | tsc | `mvn -q -DskipTests compile`（或 `./mvnw -q -DskipTests compile`） | mypy / pyright | go vet | cargo check | 任意类型检查 CLI |
| `code_review` | ocr / SonarQube wrapper | ocr / 静态分析 wrapper | ruff review / ocr wrapper | ocr / 静态分析 wrapper | ocr / clippy wrapper | 团队 review 脚本（输出退出码/JSON） |
| `security_scan` | semgrep / CodeQL / Snyk | semgrep / CodeQL / Snyk | semgrep / bandit / trivy | semgrep / gosec / trivy | semgrep / cargo audit | gitleaks / trivy / 依赖扫描 |

> Java/Maven 前置：优先使用项目自带 `./mvnw`，无 wrapper 用 `mvn`；**项目尚无 `pom.xml`/构建骨架时 `mvn compile/checkstyle` 无法运行**，必须明确记为“待工程基线/脚手架建立后补”，不能静默当作 `not_configured` 已完成默认配置或误装 eslint/tsc。

替换步骤：
1. 在 `docs/spec/tools.json` 新增 provider（或改已有 provider 的 `run`/`output`）；
2. 把 `capabilities.<能力>.provider` 指向新 provider（可选 `fallback` 同能力）；
3. `sh <skill>/scripts/toolchain validate --config docs/spec/tools.json`（只对已配置能力校验）；
4. `preflight` 冒烟；失败按提示修命令/安装；
5. 未配置的能力保持不写即可（不用强配齐四项）。

## 3. 用户怎么选（workflow-setup Phase 1.5 对用户只展示人话）

```
可选自动检查（可只配其中 1~2 项，也可先不配；不影响流程）：

  [1] 使用推荐默认配置（先检测项目已有工具并复用；缺失的默认工具自动安装最新版并接入）
  [2] 自定义（逐项：用默认 / 填已有命令 / 暂不配置）
  [3] 先不配置，继续流程  ← 默认不阻断

每项显示：它能防什么问题 + 常用例子：
  lint          防语法/风格/低级错误（如 ESLint、Biome、ruff）
  typecheck     防类型/字段/空值风险（如 tsc、mypy）
  code_review   找可维护性/明显逻辑问题（如 ocr、SonarQube）
  security_scan 防密钥/漏洞/危险依赖（如 Semgrep、gitleaks、trivy）
```

- 用户说“用默认配置” → **先识别项目技术栈**，按栈映射默认 provider（无法识别栈先问用户，禁止直接套 eslint/tsc）；**选择默认即视为授权自动安装缺失的默认工具（当前最新版）**：
  - 已有工具/脚本复用，**不自动升级**；
  - 缺失工具按项目本地优先（例如 lockfile 对应 package manager 的 devDependency）→ 否则用户级/全局用户目录安装；**不 sudo、不循环重试**；
  - 安装后重新 `detect` 记录实际 provider/version，写入 `docs/spec/tools.json`；
  - 逐项输出状态（已复用 / 已自动安装(版本) / 安装失败 / 待脚手架），**不得静默删除能力或只报 not_configured 就结束**；
- 默认 provider 缺失自动安装**当前最新版**（已存在工具/脚本复用，不自动升级）；
- 项目缺构建文件（例如 Java 无 `pom.xml`/Maven 骨架）→ 明确说明 lint/typecheck 当前不可配置，记录“待工程基线/脚手架建立后补”，并在产出状态表标明，不声称“默认工具已安装/已配置”；不误装 eslint/tsc；
- 用户说“自定义” → 逐项 `[用默认] / [填项目命令] / [暂不配置]`；其中选“用默认”的缺失项同样自动安装最新版；
- 只填命令即可：`detect` 可默认用 `run --version` 或类似；`output` 默认 `exit-code`（0 通过/非 0 有问题），JSON 解析放高级选项；
- 用户选 `[3]` 不配置 → 不写/不改 `tools.json`，状态汇总写“未配置（未验证风险）”；**不阻断接入/实现/交付**。

## 4. 安装与后续补装（默认配置自动安装缺失最新版；已有工具不升级）

### 默认推荐安装策略（示例，按项目实际栈/系统调整）

| provider | 优先方式 | 备选/说明 |
|:--|:--|:--|
| eslint（lint） | 项目本地 devDependency：按 lockfile 选 npm/pnpm/yarn/bun 安装最新版 | 如 `pnpm add -D eslint@latest` / `npm install -D eslint@latest`；写命令用 `pnpm exec eslint` / `npx --no-install eslint`；无本地环境时可全局安装 |
| tsc（typecheck） | 项目本地 `typescript@latest` devDependency | 同上；非 TS 项目换语言工具 |
| checkstyle/spotless（Java lint） | Maven 项目本地 plugin（需 `pom.xml`/构建骨架）；`mvn checkstyle:check` 自动下载当前最新插件 | 命令 `./mvnw -q -DskipTests checkstyle:check` 或 `mvn -q spotless:check`；无 `pom.xml` 记待脚手架 |
| Maven compile（Java typecheck） | JDK + Maven（优先项目 `./mvnw`）；自动下载项目依赖 | `./mvnw -q -DskipTests compile` 或 `mvn -q -DskipTests compile`；缺 Maven/JDK 时用 brew/sdkman 用户级安装或输出手动命令，不 sudo |
| ocr（code_review） | `npm install -g @alibaba-group/open-code-review@latest`（或官方分发方式）；用户级/全局 | 装后如 auth/config 未配 → 记录错误/未运行，不伪造 pass |
| semgrep（security_scan） | 有 brew → `brew install semgrep`；有 uv/pipx → 用户级安装最新版 | 否则输出手动命令；未配置 = 未验证风险，配置了必须可运行/可换等价工具 |
| ruff / mypy（Python） | `uv tool install ruff@latest` / `uvx` 或 `python3 -m pip install --user --upgrade ruff mypy` | 项目 venv 优先（`uv pip install ruff mypy`）；不 sudo |
| golangci-lint（Go） | `go install github.com/golangci/golangci-lint/cmd/golangci-lint@latest`（用户级 GOPATH/bin） | `go vet` 内置无需安装 |
| clippy（Rust） | `rustup component add clippy`（最新 toolchain 组件）；`cargo check` 内置 | 无 rustup 给手动命令 |

原则：
- **项目本地优先**；无本地环境时用用户级安装；**不自动 sudo**；需要管理员权限/登录时输出手动命令并记录失败；
- 默认 provider 缺失时自动安装**当前最新版**；**已有工具不自动升级**；
- 安装失败 → 给出手动命令/替代工具，不自动循环重试；
- 安装后重新 `detect` + 记录实际 provider/version；**装过 ≠ 可用**，以 detect/run 为准。

### 后续补装 / 补配置（不重走完整接入）

触发：重跑 `workflow-setup`（“补充配置检查工具/更新工具链”）或用户说明“我装了 semgrep / 帮我配 lint”：

1. 读取现有 `docs/spec/tools.json`（不存在视为空配置）；
2. detect 所有已配置 provider + 项目已有命令/脚本；
3. 展示当前状态：`可用（复用）/ 已配置未安装 / 未配置`；
4. 用户选择要补的能力（可只补一个）；默认 provider 缺失自动安装最新版，自定义 provider 展示命令/位置/权限并确认；
5. 安装 → detect → 更新对应 `provider`/版本/状态；**不覆盖用户自定义 provider/命令**；
6. 校验（validate，已配置项） → 记录；仍失败给手动方案；
7. 下次 `run` 自动生效；之前记录不改写，只追加新状态。

### 用户手动装好了工具

- 若 `tools.json` 已配置该 provider：下次 `detect` 自动通过，直接运行记录；
- 若没配置：检测到可用工具后可提示“检测到已安装 X，是否绑定为某能力？”，用户确认后写入；不自动乱绑；
- 不需要重跑完整 workflow-setup 其他阶段。

### 外部 CI / 提交后校验

- 客户 CI/钩子已有校验 → 在记录写备注即可（例如“外部校验：CI job lint/security”）；**不接入 API、不改 CI、不要求 CI 跑我们的脚本**；
- 客户想硬门禁：可在自己的 CI/hook 里调用 `scripts/toolchain validate/preflight/run` 并使用退出码；这是客户自己的选择。

## 5. 自定义 Provider 模板

### 5.1 任意 CLI：`exit-code`（最小可用）

```json
{
  "providers": {
    "ruff": {
      "capability": "lint",
      "detect": "ruff --version",
      "run": "ruff check .",
      "timeout": 120,
      "output": "exit-code",
      "version_regex": "ruff (\\d+\\.\\d+\\.\\d+)"
    }
  },
  "capabilities": {
    "lint": {"required_for": ["regular", "complex", "security_sensitive"], "provider": "ruff", "fallback": []}
  }
}
```

退出码 0 = pass；非 0 = fail（注意：exit-code 不区分 findings 与工具崩溃；需要区分用 JSON 输出）。

### 5.2 自定义 JSON：`output: json` + `parse`

```json
{
  "providers": {
    "acme-sec": {
      "capability": "security_scan",
      "detect": "acme-sec --version",
      "run": "acme-sec scan --json .",
      "output": "json",
      "version_regex": "(\\d+\\.\\d+\\.\\d+)",
      "parse": {"findings": "summary.findings", "errors": "summary.errors"}
    }
  },
  "capabilities": {
    "security_scan": {"required_for": ["security_sensitive"], "provider": "acme-sec", "fallback": []}
  }
}
```

- 路径：点号字段；数组取长度；`errors`/`findings` > 0 或退出码不在 `success_exit_codes`（默认 `[0]`）→ fail；
- 解析失败 → exit 3，记录 error；
- 自定义 `output` 类型需同时改 `toolchain.py`/`toolchain.mjs` 并加测试。

### 5.3 SaaS / 需要认证的工具：wrapper 脚本

- 在项目 `scripts/toolchain/<provider>.sh` 写 wrapper：从环境变量读 token（如 `SONAR_TOKEN`），调用 API/CLI，输出 JSON 或 0/1 退出码；
- `tools.json` 只写 `detect`/`run` 指向 wrapper，**不要写 token**；wrapper 输出前脱敏；
- 证据日志由 `scripts/toolchain` 落盘，注意不要打印 token；
- 优先 `output: json` + `parse` 以区分 findings 与工具错误。

## 6. 常见问题

**Q：项目已有其他 lint/typecheck/review/security 工具，怎么接？**
A：在 `providers` 加 adapter，填 `capability`/`detect`/`run`/`output`（JSON 加 `parse`），把 `capabilities.<能力>.provider` 指过去即可；只配这一个也行，其他能力留空/未配置。

**Q：缺工具会打折扣吗？会阻断吗？**
A：缺工具/未配置时没有对应自动证据，记录“未验证风险”，但**不阻断流程**；配置了但执行发现 findings 要记录处置，不能静默忽略；安全类是否强制由客户 CI/流程外的门禁决定。

**Q：会不会把上下文撑爆？**
A：不会内联 provider 文档/原始输出；配置是可选小 JSON；provider 说明只在 setup/排障时读；`run` stdout 只回摘要，原始日志落 `.workflow/evidence/raw/`。

**Q：没有 node/bun/python 怎么办？**
A：helper 跑不了 → 记录“未运行（无 runtime）”，流程继续；要自动检查则安装任一（node/bun/python3）；三个都无也可以手工命令/外部 CI。
