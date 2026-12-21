# 团队研发流程与 AI 嵌入流程图

本目录存放两类流程文档，便于团队对照和新人/新 AI 接手：

- `original/`：团队**原有**需求开发流程、staging BUG 修复流程（不改写、不替代）
- `ai-embedded/`：使用 `ai-workflow-skills` 后的流程（人工 / AI 分工、门禁、分支与异常）

## 文件索引

- [团队原有：需求开发流程](original/需求开发流程.md)
- [团队原有：BUG 修复流程](original/BUG修复流程.md)
- [AI 嵌入：需求开发流程](ai-embedded/需求开发流程.md)
- [AI 嵌入：BUG 修复流程](ai-embedded/BUG修复流程.md)
- [多项目共享文档仓目录建议](ai-embedded/多项目文档仓目录建议.md)

## 运行时前置（统一一种）

- **工作流确定性脚本统一使用 Python 3（建议 3.10+，只用标准库，无第三方依赖）**：
  `scripts/validate/*.sh`、`scripts/workflow-check.py`、`scripts/validate-workflow-consistency.py`、`ref_scan.py`、`qitem_local.py`、`workflow-metrics.py`、`pr-slug-gate.py` 等。
- **Node.js / Bun 不是本工作流的前置条件**：仅在项目本身的测试/构建/toolchain 需要时安装（`phper666-teamflow-implement-discipline/scripts/toolchain` 可按项目选择 node/bun/python）。
- 开发机没有 Python 时：
  1. 推荐把确定性校验放到 **CI / 统一检查机**（文档仓 CI 跑 `workflow-check.py`，代码仓 CI 跑项目测试和 PR review 脚本）；
  2. 本地 AI 仍可编辑文档/代码，但未经 Python 校验的结果按“未验证”记录；
  3. 不建议同时维护 Python 与 Node 两套校验实现——需要无 Python 体验时，一次性把脚本迁移到 Node/Bun 并删除 Python 版，避免行为漂移。

## 流程文档约定

- 人工负责：需求取舍、业务规则拍板、评审会、ticket 负责人/优先级、环境部署、QA/staging 验证、生产发版、关单。
- AI 自动化：文档生成/同步、扫描/Q-items、校验器、契约/QA 生成、代码/测试辅助、变更传播、证据整理。
- 硬门禁：所有产品需求四件套齐全；**Design Review 文档 frozen + 契约 frozen 才允许开发/创建实现子任务**；发版仍人工。
