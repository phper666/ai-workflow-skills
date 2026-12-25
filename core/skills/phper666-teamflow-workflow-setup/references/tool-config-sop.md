# Phase 1.5：可选自动检查配置 SOP

> 由 `phper666-teamflow-workflow-setup` Phase 1.5 按需加载；工具检查是可选质量检查，不是流程门禁。


> 工具检查是可选质量检查，不是流程门禁；不配置/不安装/无 runtime 不影响接入完成，只记录“未配置/未验证风险”。客户要硬门禁可自行在 CI/提交后钩子调用 `phper666-teamflow-implement-discipline/scripts/toolchain` 退出码（本流程不接 CI）。合约见 `phper666-teamflow-implement-discipline/references/tool-capabilities.md`，provider/安装建议见 `phper666-teamflow-implement-discipline/references/tool-providers.md`。

1. **问用户怎么选**（人话+例子：每项给一句“它防什么”，不出现 strict/advisory/manual 内部词）：
   - `[1] 使用推荐默认配置`（**选择即视为授权自动安装缺失的默认工具，当前最新版**）：**先识别项目技术栈**再映射默认 provider：
     - JS/TS：`lint=eslint`、`typecheck=tsc`
     - Java/Maven：`lint=checkstyle 或 spotless`（`mvn -q -DskipTests checkstyle:check` / `mvn -q spotless:check`）、`typecheck=mvn -q -DskipTests compile`（优先 `./mvnw`）
     - Python：`ruff` / `mypy`；Go：`golangci-lint` / `go vet`；Rust：`cargo clippy` / `cargo check`
     - 通用：`code_review=ocr`、`security_scan=semgrep`（可换等价）
     - **无法识别栈 → 先问用户，禁止直接套 eslint/tsc**；检测项目已有工具/依赖/脚本 → **已有就复用（不自动升级）**；缺失默认工具自动安装最新版（项目本地优先；否则用户级安装，不 sudo、不循环重试）；装后重新 detect 写实际 provider/version 与 `docs/spec/tools.json`；逐项输出状态（已复用/已自动安装/安装失败/待脚手架），**不得静默省略能力或只报 not_configured 就结束**；缺构建文件（如 Java 无 `pom.xml`/Maven wrapper）→ 明确记为“待工程基线/脚手架建立后补”，不误装 eslint/tsc。
   - `[2] 自定义`：逐项选 `[用默认] / [填项目已有命令] / [暂不配置]`（可只配 1–2 项）；只问“跑什么命令 + 结果默认看退出码（0 通过/非 0 有问题）”，JSON 解析放高级选项；其中选 `用默认` 且缺失的工具同样自动安装最新版。
   - `[3] 先不配置，继续流程`（默认）：不写/不改 `tools.json`，记录“工具检查未配置（未验证风险）”；后续可补。
2. **自动安装规则（用户选默认 provider 即授权）**：按项目技术栈/包管理器自动执行安装（项目本地优先；无本地环境时用户级/全局用户目录；**不 sudo、不循环重试**，需管理员权限/登录时输出手动命令并记录失败）；安装**当前最新版**并记录实际版本（已有工具不自动升级）；失败给错误+手动命令/替代工具；装后重新 `detect`，**装过≠可用**，以 detect/run 为准。
3. **写 `docs/spec/tools.json`**：模板 `core/templates/tools.json`；已有先读只更新变化项，**保留用户自定义 provider/命令**；只写已配置能力（可缺省）；`security_scan` 若配置须绑定可用 provider/等价工具；密钥/Token 走环境变量不写入；外部 CI 只在 `团队配置.md` 或记录备注，不接 CI API、不改 CI。
4. **校验/冒烟（仅当有配置时 best-effort）**：`sh <skill>/scripts/toolchain runtime`；`sh <skill>/scripts/toolchain validate --config docs/spec/tools.json`；`sh <skill>/scripts/toolchain preflight --config docs/spec/tools.json --level security_sensitive`（输出 `resolved / blocked / not_required / not_configured`）。exit 2/3、缺工具/runtime/能力未配置 → 如实记录原因/未验证风险，不阻断接入、不要求清零、不可伪造 pass；配置了 `security_scan` 运行发现问题不得静默忽略（记录处置或风险责任人）。
5. **后续补装/补配置（只重跑本 Phase）**：读已有 `tools.json` → 检测工具/脚本/provider 状态（可用（复用）/ 已配置未安装 / 未配置）→ 用户选补哪项（可只补 1 个）或补配命令 → 默认 provider 缺失时按自动安装规则装最新版；自定义 provider 安装需确认 → detect → 更新对应 provider/版本/状态，不覆盖已有自定义、不改旧记录；用户手动装了工具则 detect 识别并询问是否绑定；下次实现自动生效。
6. **产出**：`docs/spec/tools.json`（若配置）+ 状态汇总（逐项：已配置可用 / 已自动安装（版本）/ 已配置未安装 blocked / 待脚手架 / 不适用 / 未配置；含外部 CI 备注）。**不得把安装失败或待脚手架写成已配置完成**；即使什么都没配也可完成接入，收尾提示仍正常给出。
