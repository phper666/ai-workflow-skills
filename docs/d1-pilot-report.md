# D1 平台分层试点报告

- 试点分支：`feature/d1-pilot`（独立 worktree；`main` 保持 `9bb00ce` 未改，原有流程未受影响）
- 基线：`9bb00ce`
- 原始指标：`docs/d1-pilot-metrics.json`（由 `scripts/measure-d1-pilot.py` 生成）

## 1. 试点做了什么

| 层 | 内容 |
|:--|:--|
| `core/` | 13 个 skill 目录迁入 `core/skills/`；9 个平台无关模板迁入 `core/templates/`；根目录保留 13 个 skill + `templates` 兼容 symlink |
| `adapters/platform/` | 5 个 agent 平台说明（opencode / dsh-harness / claude-code / cursor / codex）+ 7 个文档文件；opencode+slim 的 `orchestrator-append.md`、Codex `openai.yaml` 移入平台适配目录，旧路径保留 symlink |
| `adapters/carrier/` | `story-to-contract` 的 8 个 PM/SCM 载体适配文件迁入；旧 `adapters/` 路径保留 symlink |
| `platforms/*/manifest.yml` | 保留 4 个平台 manifest（96 行，48 个 capability 键，12 个 fallback 键）；安装器改为读取 manifest 的 `skills_dir`/`instructions_file` |
| `install.sh` | 移除硬编码平台路径映射，新增平台只需 manifest；兼容旧 `--platform`/`--uninstall` 流程 |
| 核心 skill 去 agent 平台名 | `workflow-setup` Phase 0.5 的 opencode+slim 具体步骤移到 `adapters/platform/opencode.md`，核心只保留平台无关指针 |

## 2. 量化指标

### 2.1 结构与解耦

| 指标 | 结果 |
|:--|:--|
| core skill 目录 | 13 |
| core 模板文件 | 9 |
| 根目录兼容 symlink | 14（13 skill + `templates`） |
| 兼容路径检查 | **18/18 可解析（100%）** |
| 核心 skill 中 agent 平台引用 | **12 → 0（-100%）** |
| 核心 skill 中 carrier/SCM 引用 | 91 → 91（残留 6 个 skill；待第二阶段） |
| 移出 core 的平台/载体资产 | 10 个文件、1096 行、39,430 bytes |
| 其中 carrier 适配文件 | 8 个文件、1037 行、36,305 bytes |
| 其中平台专属文件 | 2 个文件、59 行、3,125 bytes |
| 平台适配文档 | 7 个文件、88 行 |
| 平台 manifest | 4 个文件、96 行、48 capability 键、12 fallback 键 |

### 2.2 新平台接入成本（mock-agent 实验）

| 方案 | 新增文件 | 改 install.sh | 改 core | 结果 |
|:--|:--:|:--:|:--:|:--|
| 基线 `9bb00ce` | 1 个 manifest | 必须改（硬编码平台映射） | 0 | exit 2，无法安装 |
| D1 pilot | **1 个 manifest** | **0** | **0** | **exit 0，安装 13 个 skill 链接 + 写入指令文件** |

`install.sh` 中硬编码平台 case 映射：**8 行 → 0 行**。

### 2.3 兼容性与回归

| 检查 | 结果 |
|:--|:--|
| `scripts/validate-docs-consistency.py` | exit 0（V0-1..V0-5 全过） |
| `tests/run-tests.sh` | **node 45/45、bun 45/45、python3 45/45**（40.6s / 40.9s / 34.3s） |
| `validate-scan-prompt-pack.py` | 37/37 PASS |
| `lessons-retrieval --mode deterministic` | exit 0；36 queries，top1 1.0，precision@3 0.382，recall 1.0，MRR 1.0，no-match FP 0.0 |
| 已有 5 个行为快照断言 | **47/47 PASS** |
| 迁移后 live opencode 行为 eval | `workflow-setup-rerun` 13/13、`lessons-retrieval` 5/5、`implement-no-tools` 9/9、`tech-design-complex` 9/9（4 个场景 36/36） |

## 3. 收益结论（按数据说话）

**已验证收益（高）**

1. **兼容性 100%**：旧 skill/template/carrier/openai 路径 18/18 可解析，完整测试三运行时全过，已有行为快照 47/47 通过，4 个 live 行为 eval 36/36 通过。
2. **新平台接入从“改代码”降为“加 manifest”**：mock-agent 实验基线直接 exit 2，D1 只需 1 个 manifest、0 行安装器代码改动即可安装 13 个 skill；这是 D1 最直接、可量化的收益。
3. **agent 平台耦合已从核心 skill 清零**：12 → 0；opencode+slim、Codex 元数据、carrier 适配文件共 10 个文件 1096 行移出 core，并保留兼容 symlink。

**尚未验证 / 不能宣称**

- **carrier/SCM 引用仍留在 6 个核心 skill 正文中（91 处）**：主要集中在 `story-to-contract`（39）、`workflow-setup`（27）、`git-pr`（21）；这 3 个 skill 占 87/91（95.6%）。D1 字面要求的“核心 skill 不出现平台名/MCP 工具名”尚未完全满足，需要第二阶段抽取 carrier/SCM 适配（会改动 skill 正文与 prompt 行为，风险更高）。
- 本轮 live 行为 eval 只复跑了 opencode 4 个场景；`qa-contract-review` 仅用快照断言复检，dsh-harness 未在 D1 分支复跑。
- 收益数据支持“结构分层 + manifest 驱动安装”的收益，不足以证明“全量 D1 已完成且收益一定高”；第二阶段需要单独评估 carrier 抽取的收益/风险。

## 4. 建议

- 保留 `feature/d1-pilot` 作为可审阅试点；若接受“先结构/平台层、后 carrier 正文抽取”的渐进路线，可继续第二阶段：
  1. 把 `workflow-setup`、`git-pr`、`story-to-contract` 的 carrier/SCM 命令抽到 `adapters/carrier/`，核心只留抽象操作；
  2. 对这三个 skill 复跑触发/行为 eval 与 dsh-harness 同模型验证；
  3. 再决定是否合并到 main。
