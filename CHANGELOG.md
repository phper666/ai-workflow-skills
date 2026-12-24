# Changelog

## v1.0.0 — 2026-12-24（流程顺序 B）

**不兼容变更（流程顺序）**
- 交付核验拆为两阶段：
  - 合并前「交付就绪核验」：设计/契约/PRD/UI + QA 用例矩阵就绪；不执行 QA、不写发布结果，ticket 保持 Verify。
  - 合并后「上线验收」：test/staging 执行 QA 用例并写回证据；补契约完成记录/发布结果；用户/产品负责人确认后 ticket Verify→Done。
- 新增 `scripts/merge-readiness.py` 确定性合并前门禁（Design frozen、契约已冻结、QA 矩阵定稿、交付就绪核验通过）。
- `ticket_ai.py status`：`Done` 仅允许从 `Verify` 流转且必须提供 `--note`（`--confirm` 不替代人工确认）。

**流程与分支**
- 分支模型统一为 `main` + `feature/<需求标识>` + `fix/<ticket-key>` + `hotfix/<ticket-key>`（热修可选），移除冲突的 dev/release 默认口径。
- 入口分级新增「不可走轻量通道的硬条件」（鉴权/权限、支付/资金、PII/合规、DB migration、对外/跨模块契约、关键状态机/幂等/事务等）。
- `phper666-teamflow-bugfix` 补生产 hotfix 最小 runbook。

**安装与文档**
- `install.sh` 新增 `--ref <tag|branch|commit>` / `WORKFLOW_REF`，安装时打印实际 ref。
- 修复文档语义漂移（三层/五层、顺序 A/B、QA 用例文件命名、载体平台数量），并新增流程顺序语义测试。
- 全局 `AGENTS.global.md` 模板升级 v26。
