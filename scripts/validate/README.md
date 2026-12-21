# D3 确定性校验器

非 LLM、跨平台（bash + Python 3 标准库）。成功 `exit 0` + JSON summary；失败 `exit != 0` + JSON violations（含 code/message/location）。

| 校验器 | 用法 | 检查要点 |
|:--|:--|:--|
| `validate-consensus.sh` | `<file>` | 1..15 节完整、版本/状态元信息、§8 规则编号格式与去重 |
| `validate-contract.sh` | `<md> [openapi.yaml]` | 固定骨架章节、状态三态、接口形态（`http`/`library`/`cli`）；HTTP 契约校验接口清单 vs OpenAPI paths（CONS-02 双向相等含路径前缀）；library/cli 契约校验接口标识/入口、可省略 OpenAPI；已冻结时接口行全冻结、模板占位符 |
| `validate-design.sh` | `<file>` | `-design.md` 命名、必需章节（兼容旧技术方案骨架与 Design Review 模板；新模板含流程图/数据库表字段设计/API 接口与数据结构/依赖服务与上下游等章节）、draft/frozen 状态、frozen 评审留痕（评审记录/评审方式/会议记录/self-check）、lessons 检索记录 |
| `validate-record.sh` | `<file>` | 实现记录 + 核验记录两节、判级结论、测试/验证结果、工具状态、未验证风险、lessons 记录 |
| `validate-change.sh` | `<file>` | L1 索引表或 L2 模块摘要（版本行 + CON-R 驱动条目） |
| `validate-scope.sh` | `<event.json>` | 范围收缩事件字段完整；敏感范围收缩必须 `confirmed: true` |

## 契约接口形态（`接口形态：` 行）

- `http`（缺省）：接口清单列 `方法 | 路径`，路径以 `/` 开头，必须提供 OpenAPI 并满足 CONS-02；
- `library` / `cli`：接口清单列 `接口标识 | 入口/导出`（如 `quoteOrder | src/coupon-engine.js#quoteOrder`），OpenAPI 可省略；`validate-contract.sh` 可只传 `<md>`。
- 非法接口形态返回 `CONTRACT_KIND`。

## 工作流辅助脚本（仓库 `scripts/`）

| 脚本 | 用途 |
|:--|:--|
| `scripts/workflow-check.py` | 一键发现并运行共识/契约/设计/记录/变更校验 + 跨产物一致性 + lessons lint + 项目测试 + `git diff --check`，输出统一 JSON 证据（`--evidence` 可落盘） |
| `scripts/validate-workflow-consistency.py` | 跨产物一致性：规则索引覆盖/版本、最新变更摘要版本、契约/QA 共识版本引用、Q-item 状态与评论双证、影响清单无待复核/待指派、需求包完整性（共识+契约+QA 验收+Design Review） |
| `scripts/workflow-metrics.py` | 轻量度量：规则/Q-item/QA 用例/文档/源码/测试行数与比例（可合并 workflow-check 证据摘要） |
| `scripts/pr-slug-gate.py` | PR 合并 gate：检查新增共识文档的需求标识是否与 base 已有 slug 冲突，冲突时建议 `<slug>b` |
| `phper666-teamflow-consensus-scan/scripts/qitem_local.py` | local-file 载体 Q-item CLI: `create/create-batch/answer/review/close/list/check`（字段+评论+状态原子更新） |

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
