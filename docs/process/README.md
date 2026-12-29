# 团队研发流程与 AI 嵌入流程图

本目录存放两类流程文档，便于团队对照和新人/新 AI 接手：

- `original/`：团队**原有**需求开发流程、staging BUG 修复流程（不改写、不替代）
- `ai-embedded/`：使用 `ai-workflow-skills` 后的流程（人工 / AI 分工、门禁、分支与异常）

## 文件索引

- [工作流可视化总览（HTML，适合演讲展示）](../ai-team-workflow.html)
- [全部支持场景流程图（六面板）](../ai-workflow-scenarios.svg) · [PNG 预览](../ai-workflow-scenarios.png) · [离线 HTML 缩放查看](../ai-workflow-scenarios.html)
- [团队原有：需求开发流程](original/需求开发流程.md)
- [团队原有：BUG 修复流程](original/BUG修复流程.md)
- [AI 嵌入：需求开发流程](ai-embedded/需求开发流程.md)
- [AI 嵌入：BUG 修复流程](ai-embedded/BUG修复流程.md)
- [Design-first 与 Contract-first 使用场景与流程图](ai-embedded/Design-first与Contract-first.md)
- [多项目共享文档仓目录建议](ai-embedded/多项目文档仓目录建议.md)
- [命名与 ID 冲突审计](ai-embedded/命名与ID冲突审计.md)
- [全仓重复与可合并分析报告](ai-embedded/全仓重复与可合并分析报告.md)
- [流程自动化实现计划（已实现并验收）](待实现计划.md)
- [多仓布局真实流程验收](ai-embedded/多仓布局真实流程验收.md)
- [需求输入接入 SOP](../../core/skills/phper666-teamflow-consensus-doc/references/需求输入接入.md)
- [契约复核 SOP](../../core/skills/phper666-teamflow-story-to-contract/references/contract-review-sop.md)
- [AI 工单拆解 SOP](../../core/skills/phper666-teamflow-story-to-contract/references/ticket-ai-sop.md)

## 全部支持场景流程总览

![团队 AI 研发工作流全部支持场景流程总览](../ai-workflow-scenarios.png)

> 可缩放查看：[离线 HTML](../ai-workflow-scenarios.html) · [SVG 源图](../ai-workflow-scenarios.svg) · [PNG 预览](../ai-workflow-scenarios.png)

## 运行时前置（统一一种）

- **工作流确定性脚本统一使用 Python 3.10+（只用标准库，无第三方依赖）**：
  `scripts/validate/*.sh`、`scripts/workflow-check.sh`、`scripts/validate-workflow-consistency.sh`、`scripts/workflow-metrics.sh`、`scripts/pr-slug-gate.sh`、`scripts/workflow-index.sh`、`scripts/ticket-ai.sh`、`scripts/workflow-config.sh`、`ref_scan.py`、`qitem_local.py` 等；脚本 wrapper 统一经 `scripts/run-python.sh` 做 Python 3.10+ 前置检查（不可用 exit 2 + JSON）。
- 方案 A 多业务文档仓：校验脚本加 `--scope <business>`；q-item local-file 用 `qitem_local.py --business <business>`；外部工单平台用 `ticket_ai.py --adapter-command`（不提供 adapter 时拒绝写平台）。
- **Node.js / Bun 不是本工作流的前置条件**：仅在项目本身的测试/构建/toolchain 需要时安装（`phper666-teamflow-implement-discipline/scripts/toolchain` 可按项目选择 node/bun/python）。
- 开发机没有 Python 时：
  1. **先检查**：`bash scripts/ensure-python.sh --check`；缺失/版本低会输出 JSON 提示与安装命令；
  2. **安装**：用户同意后可 `bash scripts/ensure-python.sh --install` 按系统包管理器安装，或按提示自行安装 Python 3.10+；不允许 AI 未询问就安装；
  3. 也可把确定性校验放到 **CI / 统一检查机**（文档仓 CI 跑 `workflow-check.py`，代码仓 CI 跑项目测试和 PR review 脚本）；
  4. 本地 AI 仍可编辑文档/代码，但未经 Python 校验的结果按“未验证”记录；
  5. 不建议同时维护 Python 与 Node 两套校验实现——需要无 Python 体验时，一次性把脚本迁移到 Node/Bun 并删除 Python 版，避免行为漂移。
- Node.js / Bun 仅在代码项目自身是 JS/TS 或测试/构建需要时安装；使用本 workflow 本身**不需要 Node/Bun**。

## 流程文档约定

- 人工负责：需求取舍、业务规则拍板、评审会、ticket 负责人/优先级、环境部署、QA/staging 验证、生产发版、关单。
- AI 自动化：文档生成/同步、扫描/Q-items、校验器、契约/QA 生成、代码/测试辅助、变更传播、证据整理。
- 硬门禁：所有产品需求四件套齐全；**Design Review 文档 frozen + 契约 frozen 才允许开发/创建实现子任务**；发版仍人工。
