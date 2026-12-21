# 命名与 ID 冲突审计（多项目共享文档仓）

> 审计日期：2026-12-21。范围：团队工作流模板、local-file 载体、`ai-workflow-skills` 脚本与样例文档。

## 1. 结论先说

- **单项目内**：`docs/spec/q-items/`、`docs/spec/tickets/` 共用一个目录计数器时，`Q-001`、`T-001` 在同项目内不重复；`qitem_local.py` 会扫描全部 `Q-*.md` 取最大编号 +1。
- **多项目/多份独立文档目录**：每个项目各自从 `Q-001`、`T-001` 开始，**短编号会重复**；物理文件路径不冲突，但工单评论/文档引用/全局搜索只写 `Q-001`/`T-001` 会歧义。
- **需求 slug**：文件名里大量带 `m1` 这类短标识；如果多个项目或同项目多个模块都用 `m1`，会出现同名 `共识-<module>-m1.md` 或规则编号 `CON-R-m1-001` 冲突（即使在不同目录，跨项目引用/规则引用也歧义）。
- **规则编号与带连字符 slug**：当前 `validate-consensus` / `validate-workflow-consistency` 只接受 `CON-R-[A-Za-z0-9]+-\d{3}`；如果 slug 用 `coupon-m1`，规则编号 `CON-R-coupon-m1-001` 不合法。需要先定规则：slug 用纯字母数字（如 `couponm1`）或放宽规则编号正则。
- **结论**：项目目录必须分；建议**项目内 slug 唯一且带模块前缀**，local-file ID 与 QA/记录文件名补充 slug/项目前缀，或在共享仓内始终用 `<project>/<id>` 引用。

## 2. 逐项审计表

| 产物/标识 | 当前命名/规则 | 冲突风险 | 建议 |
|:--|:--|:--|:--|
| 共识文档 | `docs/spec/共识-<模块>-<slug>.md` | 同项目不同模块同 slug 不会同名（模块前缀）；跨项目同 slug 同名；规则号重复 | slug 项目内唯一；共享仓跨项目用 `<project>/<slug>` 引用；必要时 slug 加项目前缀 |
| 规则编号 | `CON-R-<需求标识>-<三位>` | 同项目多模块/跨项目同 slug → 规则号重复；slug 带 `-` 当前正则不通过 | slug 在项目内唯一；规则号若需跨项目唯一加 project 前缀；同步校验器正则；或对规则编号使用纯 alnum slug |
| 规则索引/变更摘要 | `docs/spec/规则索引.md`、`变更摘要.md`、`变更摘要-<模块>.md` | 若多个项目共享一个 `docs/spec` 平铺会重名；同项目同模块不会 | 项目目录下各自一份 `docs/spec`，必须分开；不要根目录平铺多项目 |
| 影响清单 | `docs/spec/影响清单-<规则编号>.md` | 依赖规则编号唯一；规则号重复会覆盖/歧义 | 规则号唯一（见上）；清单放项目 `docs/spec/` 内 |
| 契约文档/OpenAPI | `<platform>-<item>-<slug>-api-contract.md` + `-openapi.yaml` | `<platform>-<item>` 跨项目可能重复（如 `local-file-t-001`）但 slug 同项目唯一；跨项目需路径/前缀 | 项目目录分离；slug 项目内唯一；跨项目引用带项目路径/commit |
| Design Review 文档 | `<id>-<module>-<slug>-design.md` | 依赖 `<id>` + slug；跨项目 id 可能都是 `T-001` | 项目目录分离；共享仓内引用 `<project>/docs/design/...` |
| QA 验收矩阵 | `docs/qa/<id>-test-cases.md` | **文件名不含 slug/项目**；不同项目同 id（`T-001`）会同名；同项目如果 id 跨需求重复也冲突 | 推荐改 `docs/qa/<id>-<slug>-test-cases.md`（或 `<project>-<id>-<slug>-test-cases.md`）；模板/脚本/夹具同步 |
| 实现记录 | `docs/records/<id>-<slug>-record.md` | 含 id+slug；跨项目同 id/slug 需项目目录隔离 | 项目目录分离；共享仓路径带项目 |
| 交付核验/复核记录 | `<id>-delivery-verify.md`、`<id>-contract-review.md` | **仅 `<id>`**；跨项目同 `T-001` 重名；同项目 id 需全局唯一 | 推荐补 slug：`<id>-<slug>-delivery-verify.md` / `<id>-contract-review.md`；或项目目录 + id 全局唯一 |
| Q-item（local-file） | `docs/spec/q-items/Q-001.md`，标题 `[Q-001][module][req][role]` | 每个项目独立目录均从 `Q-001` 开始；跨项目/多需求若混目录会重复；无项目标识 | 项目目录分开；如需跨项目引用，使用 `<project>/Q-001`；后续支持 `Q-<project>-001` 或 `qitem_local.py --prefix`（需同步 `Q-\d+` 正则） |
| Ticket（local-file） | `docs/spec/tickets/T-001.md`，标题 `[T-001][module][req]` | 同上；每个项目/每个 local-file 目录从 T-001 开始；跨项目重复 | 使用 `<project>/T-001` 引用；后续支持 `T-<project>-001`；真实 Jira/TAPD key 已自带项目前缀（DH-12）无此问题 |
| PRD | `docs/prd/<date>-<slug>-prd.md` | date+slug 跨项目可重复；同项目同 slug 唯一 | 项目目录分离；slug 唯一；跨项目引用带项目路径 |
| Lessons | `<date>-<slug>-<prd_slug>-lesson.md` | 含 date+slug+req；跨项目重复 | 项目目录分离；共享检索时记录来源项目 |
| 分支/Worktree | `feature/<slug>`、`../<repo>-<slug>` | 同一代码仓内 slug 重复会冲突；不同代码仓同名不冲突 | slug 项目内唯一；monorepo 多项目时分支加 project 前缀（如 `feature/<project>-<slug>`） |
| local-file 配置 | 团队配置/规则索引/Q-items/tickets 均 `docs/spec/*` | 多项目共享仓如不按项目分目录会全部覆盖 | 强制 `<project>/docs/spec/`；团队配置项目级一份 |

## 3. 推荐命名策略（最小改动）

1. **顶层按项目分目录**（已写入目录建议）；同一共享仓里禁止把两个项目的 `docs/spec` 混在一个目录。
2. **需求 slug 项目内唯一，并带模块前缀**（如 `coupon-m1`、`datahub-sso-refactor`）；如果规则编号要保持当前不放宽正则，可另用纯 alnum 的内部 slug（如 `couponm1`）或放宽校验器到 `CON-R-[A-Za-z0-9][A-Za-z0-9_-]*-\d{3}`。
3. **local-file 短编号**：可以继续用 `Q-001`/`T-001`，但文档/评论中跨项目必须写 `<project>/Q-001`；若要全局唯一 ID，需一次性改：
   - q-item 模板/正则、`qitem_local.py`、ticket 模板、相关测试支持 `Q-<project>-001` / `T-<project>-001`；
   - 历史数据迁移脚本（或在旧项目保留旧格式，新项目用新格式并注明）。
4. **补 slug 的文件**：QA 用例矩阵、交付核验记录优先从 `<id>-...` 改为 `<id>-<slug>-...`；脚本 glob 支持 `*-<slug>-test-cases.md`/旧格式兼容。
5. **引用规范**：文档/工单评论/PR 描述用完整相对路径 + 项目名；跨仓链接附 docs commit SHA 或 PR。

## 4. 审计结论优先级

| 优先级 | 事项 | 原因 |
|:--|:--|:--|
| P0 | 项目目录隔离 + slug 项目内唯一 | 不分离会引起文件名/规则号/团队配置整体冲突 |
| P0 | 规则编号与 slug 正则统一 | 带 `-` 的 slug 当前会卡 validator；必须定标准并加测试 |
| P1 | QA/记录文件名补 slug | 当前 `<id>-test-cases.md` / `<id>-delivery-verify.md` 跨项目易重名 |
| P1 | local-file Q/T 编号项目前缀（或引用必须带项目路径） | 跨项目 `Q-001`/`T-001` 歧义；需要同步模板/工具/校验 |
| P2 | 自动化引用索引（`_index/`）生成唯一 ID 映射 | 降低人肉查找与重复 ID 风险 |

> 以上是审计结果；P0 的项目目录 + 团队配置布局已更新到《多项目文档仓目录建议》，P0/P1 的脚本/模板改造已落地（见下方 §5；`待实现计划.md` 已关闭）。

## 5. 落地状态（2026-12-22）

- **规则编号正则**：`validate-consensus.sh` / `validate-workflow-consistency.py` 已支持带连字符的 `CON-R-coupon-m1-001`，并保留旧 `CON-R-m1-001`；测试覆盖。
- **local-file Q-item**：`qitem_local.py` 支持 `--id-prefix <project>` → `Q-<project>-001`（多段如 `Q-saas-mall-001`），旧 `Q-001` 兼容；模板正则同步。
- **local-file ticket**：`ticket_ai.py` 按业务生成 `T-<business>-001` 等；`core/templates/ticket.md` 正则支持前缀；旧 `T-001` 兼容。
- **QA 用例文件**：模板推荐 `docs/qa/<id>-<slug>-test-cases.md`（旧 `docs/qa/<id>-test-cases.md` 兼容）；校验 glob 均支持。
- **记录文件**：契约复核/交付核验 SOP 推荐 `<id>-<slug>-contract-review.md` / `<id>-<slug>-delivery-verify.md`（旧格式兼容，不强制重命名存量）。
- **多项目/多业务命名空间**：`workflow.config.json` + `workflow_config.py` 业务解析、alias、ticket key prefix 校验已实现；多业务创建错误业务/未知业务拒绝（见 `tests/test_workflow_business_ticket.py`）。
- **仍为建议**：跨项目全局引用统一写 `<business>/<slug>`；monorepo 分支加业务前缀；请勿只在同一业务内用 `m1` 同时在多个模块复用（规则编号按 slug 生成）。
