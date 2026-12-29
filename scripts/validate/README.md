# D3 确定性校验器

非 LLM、跨平台（bash + Python 3.10+ 标准库）。成功 `exit 0` + JSON summary；失败 `exit != 0` + JSON violations（含 code/message/location）。

| 校验器 | 用法 | 检查要点 |
|:--|:--|:--|
| `validate-consensus.sh` | `<file>` | 1..15 节完整、版本/状态元信息、§8 规则编号格式与去重 |
| `validate-contract.sh` | `<md> [openapi.yaml]` | 固定骨架章节、状态三态、接口形态（`http`/`library`/`cli`）；HTTP 契约校验接口清单 vs OpenAPI paths（CONS-02 双向相等含路径前缀）；library/cli 契约校验接口标识/入口、可省略 OpenAPI；已冻结时接口行全冻结、模板占位符 |
| `validate-design.sh` | `<file>` | `-design.md` 命名、必需章节（兼容旧技术方案骨架与 Design Review 模板；新模板含流程图/数据库表字段设计/API 接口与数据结构/依赖服务与上下游等章节）、draft/frozen 状态、frozen 评审留痕（评审记录/评审方式/会议记录/self-check）、lessons 检索记录 |
| `validate-record.sh` | `<file>` | 实现记录 + 核验记录两节、判级结论、测试/验证结果、工具状态、未验证风险、lessons 记录 |
| `validate-change.sh` | `<file>` | L1 索引表或 L2 模块摘要（版本行 + CON-R 驱动条目） |
| `validate-scope.sh` | `<event.json>` | 范围收缩事件字段完整；敏感范围收缩必须 `confirmed: true` |
| `validate-intake.sh` | `<file> [repo-root]` | 需求输入元数据：schema/slug、审查状态与 R 记录、接受确认、当前基线路径与哈希、重复基线/快照目录拒绝 |

> 兼容说明：规则编号支持带连字符 slug（如 `CON-R-coupon-m1-001`，旧 `CON-R-m1-001` 兼容）；QA 用例文件名推荐 `docs/qa/<id>-<slug>-test-cases.md`（旧 `<id>-test-cases.md` 兼容）；本地 Q/T ID 支持项目/业务前缀（`Q-cxg-001`/`T-internal-001`，旧纯数字兼容）。

## 契约接口形态（`接口形态：` 行）

- `http`（缺省）：接口清单列 `方法 | 路径`，路径以 `/` 开头，必须提供 OpenAPI 并满足 CONS-02；
- `library` / `cli`：接口清单列 `接口标识 | 入口/导出`（如 `quoteOrder | src/coupon-engine.js#quoteOrder`），OpenAPI 可省略；`validate-contract.sh` 可只传 `<md>`。
- 非法接口形态返回 `CONTRACT_KIND`。

## 工作流辅助脚本（仓库 `scripts/`）

| 脚本 | 用途 |
|:--|:--|
| `scripts/workflow-check.py` | 一键发现并运行共识/契约/设计/记录/变更/intake 校验 + 跨产物一致性 + 输入索引校验 + lessons lint + 项目测试 + `git diff --check`，输出统一 |
| `scripts/intake-index.py` | `generate --repo .` / `check --repo .`：由 `docs/spec/inputs/*.json` 生成或校验 `docs/spec/输入索引.md` |
| `scripts/intake-source.py` | Phase 2 可选只读来源适配器：`providers` / `fetch --tool figma|command` / `refresh` / `status`；staging-only，不覆盖基线 |
| `scripts/ui-spec-extract.py` | `propose --repo . --slug <slug>` 或 `--prototype-dir`：从原型 CSS/HTML/design-tokens 生成 UI 规范建议，并调用截图视觉分析；不直接写 `docs/ui/UI规范.md` |
| `scripts/intake-convert.py` | `providers` / `convert --input <file> --kind prd|prototype --slug <slug> --out <staging>`：PDF/Word/PPT/图片转 staging Markdown/原型资产 |
| `scripts/ui-vision-extract.py` | `analyze --image <png> [--ocr-lang chi_sim+eng]`：截图 OCR 文本/bbox、精确像素取色、组件识别候选；输出建议 JSON |
| `scripts/ui-html-draft.py` | `generate --repo . --slug <slug> --out <html>`：从视觉分析生成明确标注 LOW-FIDELITY DRAFT 的 HTML 线框草稿 |
| `scripts/validate-workflow-consistency.py` | 跨产物一致性：规则索引覆盖/版本、最新变更摘要版本、契约/QA 共识版本引用、Q-item 状态与评论双证、影响清单无待复核/待指派、需求包完整性（共识+契约+QA 验收+Design Review）；支持 `--scope <business>` |
| `scripts/workflow-metrics.py` | 轻量度量：规则/Q-item/QA 用例/文档/源码/测试行数与比例（可合并 workflow-check 证据摘要；支持 `--scope <business>`） |
| `scripts/pr-slug-gate.py` | PR 合并 gate：检查新增共识文档的需求标识是否与 base 已有 slug 冲突，冲突时建议 `<slug>b` |
| `scripts/merge-readiness.py` | 合并前交付就绪门禁（顺序 B）：feature/<slug> 分支需有 frozen Design、已冻结契约、定稿 QA 矩阵、含「交付就绪核验（合并前）」通过结论的记录；不要求 QA 已执行；支持 `--scope <business>`/`--slug` |
| `scripts/workflow_config.py` | 方案 A 业务解析/团队配置校验：`resolve`（`--business`/`--ticket-key`）、`validate`（workflow.config.json + 各业务 `docs/spec/团队配置.md`） |
| `scripts/ticket_ai.py` | AI 工单拆解 `plan`/`apply`：local-file 内置落盘 + 外部载体 `--adapter-command`（listItems 去重、createItem、readItem 回读；策略 `ticket_automation`）；无 adapter 拒绝写平台；`apply` 成功写入 `inputs/<slug>.json` 的 `ticket` 映射；`status` 更新 local-file ticket 状态（需 `--confirm`，回读校验；Done 仅允许 Verify→Done 且必须 `--note`） |
| `scripts/ticket_identity.py` | 全平台 ticket 身份归一化：`normalize --platform ... --ref ...` → `canonical_ref/short_id/url`（GitHub/Jira/Linear/TAPD/OpenProject/飞书任务/local-file） |
| `scripts/commit_ticket_check.py` | commit/PR 与 ticket 强关联校验：`--commit-msg-file` / `--base ... --head ... --pr-body-file` / `--check-mapping`；强制 `Refs: <url>`（local-file canonical_ref），禁止产品 ticket `Closes/Fixes/Resolves` |
| `scripts/install_ticket_hooks.py` | 安装 commit-msg + pre-commit hooks（调用 `commit_ticket_check.py`；支持 `--docs-repo`/`--force`） |
| `scripts/workflow-index.py` | 自动生成/校验 `_index/requirements.json` + `_index/README.md`（`build`/`check`，支持 `--scope <business>`） |
| `scripts/skill-context-audit.py` | Skill 上下文审计：`snapshot` / `check`（description 不变、规范行 token 与命令/路径型代码 token 保留、references 链接存在）/ `report`（字符/长行/括号/分号指标） |
| `scripts/run-python.sh` + `*.sh` wrappers | 统一 Python 3.10+ 前置检查（缺失/过旧/异常 exit 2 + JSON）；`workflow-check.sh`、`validate-workflow-consistency.sh`、`workflow-metrics.sh`、`pr-slug-gate.sh`、`workflow-index.sh`、`ticket-ai.sh`、`workflow-config.sh` |
| `phper666-teamflow-consensus-scan/scripts/qitem_local.py` | local-file 载体 Q-item CLI: `create/create-batch/answer/review/close/list/check`（字段+评论+状态原子更新；`--id-prefix` / `--business` 业务前缀 `Q-<business>-NNN`） |
| `phper666-teamflow-bugfix/scripts/patch_version.py` | staging bugfix `patch.x` 版本计算/可选本地 tag（`next --base v1.2.3 [--style dash|plus] [--create-tag --confirm]`；不 push/不发版） |

## scope event JSON 约定

```json
{
  "event": "scope_shrink",
  "changes": ["去掉鉴权"],
  "affected": {
    "interfaces": ["POST /orders"],
    "schemas": ["Order"],
    "error_scenarios": ["401/403"],
    "tests": ["权限校验用例"]
  },
  "risks": ["未授权访问"],
  "reverse_evidence": ["现有 migration 含 owner_id 约束"],
  "followup": "补齐 owner 校验后恢复鉴权",
  "sensitive": true,
  "confirmed": true
}
```

`sensitive` 缺省时按 `changes`/`risks` 中是否出现权限、鉴权、凭据、租户、PII、幂等、事务、审计、隔离、安全等关键词自动判定。
