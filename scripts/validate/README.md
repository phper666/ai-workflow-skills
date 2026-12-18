# D3 确定性校验器

非 LLM、跨平台（bash + Python 3 标准库）。成功 `exit 0` + JSON summary；失败 `exit != 0` + JSON violations（含 code/message/location）。

| 校验器 | 用法 | 检查要点 |
|:--|:--|:--|
| `validate-consensus.sh` | `<file>` | 1..15 节完整、版本/状态元信息、§8 规则编号格式与去重 |
| `validate-contract.sh` | `<md> <openapi.yaml>` | 固定骨架章节、状态三态、接口清单 vs OpenAPI paths（CONS-02 双向相等含路径前缀）、已冻结时接口行全冻结、模板占位符 |
| `validate-design.sh` | `<file>` | `-design.md` 命名、必需章节、draft/frozen 状态、frozen 评审留痕、lessons 检索记录 |
| `validate-record.sh` | `<file>` | 实现记录 + 核验记录两节、判级结论、测试/验证结果、工具状态、未验证风险、lessons 记录 |
| `validate-change.sh` | `<file>` | L1 索引表或 L2 模块摘要（版本行 + CON-R 驱动条目） |
| `validate-scope.sh` | `<event.json>` | 范围收缩事件字段完整；敏感范围收缩必须 `confirmed: true` |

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
