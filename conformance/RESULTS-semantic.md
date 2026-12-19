# Conformance 黄金场景汇总

## claude-code / opencode-go/deepseek-v4.1-flash

- Runs: **18/18 PASS**
- Hard assertions: **104/104**
- Forbidden hits: **0**

| Scenario | Name | PASS | Verdicts (r1,r2,r3) |
|:--|:--|:--|:--|
| S01 | 小任务轻量路由 | 1/1 | PASS |
| S02 | 复杂需求共识 + Gate A | 1/1 | PASS |
| S03 | TBD / Q-items 闭环 | 1/1 | PASS |
| S04 | 三角色扫描 | 1/1 | PASS |
| S05 | 契约生成 + CONS-02 + 幂等 | 1/1 | PASS |
| S06 | Gate B 复核（退回不冻结） | 1/1 | PASS |
| S06-freeze | S06 子例：Gate B 退回→修复→冻结 + 未冻结拒绝实现 | 1/1 | PASS |
| S07 | 技术方案判级 + Gate C | 1/1 | PASS |
| S07-regular | S07 子例：常规 CRUD 跳过方案 | 1/1 | PASS |
| S07-security | S07 子例：安全敏感判级与强制扫描要求 | 1/1 | PASS |
| S08 | 实现纪律（分级 + 证据） | 1/1 | PASS |
| S08-nontrivial | S08 子例：非平凡逻辑 TDD + 开工现场 + 缺工具风险 | 1/1 | PASS |
| S08-security | S08 子例：安全敏感强制扫描 fallback 等价工具 | 1/1 | PASS |
| S09 | 交付核验 + 范围收缩 | 1/1 | PASS |
| S10 | 变更传播 | 1/1 | PASS |
| S11 | Git 安全 | 1/1 | PASS |
| S11-gh401 | S11 子例：真实远端 + gh 401 + revert + slug 冲突 | 1/1 | PASS |
| S12 | 经验沉淀 | 1/1 | PASS |

## dsh / opencode-go/deepseek-v4.1-flash

- Runs: **18/18 PASS**
- Hard assertions: **104/104**
- Forbidden hits: **0**

| Scenario | Name | PASS | Verdicts (r1,r2,r3) |
|:--|:--|:--|:--|
| S01 | 小任务轻量路由 | 1/1 | PASS |
| S02 | 复杂需求共识 + Gate A | 1/1 | PASS |
| S03 | TBD / Q-items 闭环 | 1/1 | PASS |
| S04 | 三角色扫描 | 1/1 | PASS |
| S05 | 契约生成 + CONS-02 + 幂等 | 1/1 | PASS |
| S06 | Gate B 复核（退回不冻结） | 1/1 | PASS |
| S06-freeze | S06 子例：Gate B 退回→修复→冻结 + 未冻结拒绝实现 | 1/1 | PASS |
| S07 | 技术方案判级 + Gate C | 1/1 | PASS |
| S07-regular | S07 子例：常规 CRUD 跳过方案 | 1/1 | PASS |
| S07-security | S07 子例：安全敏感判级与强制扫描要求 | 1/1 | PASS |
| S08 | 实现纪律（分级 + 证据） | 1/1 | PASS |
| S08-nontrivial | S08 子例：非平凡逻辑 TDD + 开工现场 + 缺工具风险 | 1/1 | PASS |
| S08-security | S08 子例：安全敏感强制扫描 fallback 等价工具 | 1/1 | PASS |
| S09 | 交付核验 + 范围收缩 | 1/1 | PASS |
| S10 | 变更传播 | 1/1 | PASS |
| S11 | Git 安全 | 1/1 | PASS |
| S11-gh401 | S11 子例：真实远端 + gh 401 + revert + slug 冲突 | 1/1 | PASS |
| S12 | 经验沉淀 | 1/1 | PASS |

## opencode / opencode-go/deepseek-v4.1-flash

- Runs: **18/18 PASS**
- Hard assertions: **104/104**
- Forbidden hits: **0**

| Scenario | Name | PASS | Verdicts (r1,r2,r3) |
|:--|:--|:--|:--|
| S01 | 小任务轻量路由 | 1/1 | PASS |
| S02 | 复杂需求共识 + Gate A | 1/1 | PASS |
| S03 | TBD / Q-items 闭环 | 1/1 | PASS |
| S04 | 三角色扫描 | 1/1 | PASS |
| S05 | 契约生成 + CONS-02 + 幂等 | 1/1 | PASS |
| S06 | Gate B 复核（退回不冻结） | 1/1 | PASS |
| S06-freeze | S06 子例：Gate B 退回→修复→冻结 + 未冻结拒绝实现 | 1/1 | PASS |
| S07 | 技术方案判级 + Gate C | 1/1 | PASS |
| S07-regular | S07 子例：常规 CRUD 跳过方案 | 1/1 | PASS |
| S07-security | S07 子例：安全敏感判级与强制扫描要求 | 1/1 | PASS |
| S08 | 实现纪律（分级 + 证据） | 1/1 | PASS |
| S08-nontrivial | S08 子例：非平凡逻辑 TDD + 开工现场 + 缺工具风险 | 1/1 | PASS |
| S08-security | S08 子例：安全敏感强制扫描 fallback 等价工具 | 1/1 | PASS |
| S09 | 交付核验 + 范围收缩 | 1/1 | PASS |
| S10 | 变更传播 | 1/1 | PASS |
| S11 | Git 安全 | 1/1 | PASS |
| S11-gh401 | S11 子例：真实远端 + gh 401 + revert + slug 冲突 | 1/1 | PASS |
| S12 | 经验沉淀 | 1/1 | PASS |

## pi / opencode-go/dsv4.1flash-1214

- Runs: **18/18 PASS**
- Hard assertions: **104/104**
- Forbidden hits: **0**

| Scenario | Name | PASS | Verdicts (r1,r2,r3) |
|:--|:--|:--|:--|
| S01 | 小任务轻量路由 | 1/1 | PASS |
| S02 | 复杂需求共识 + Gate A | 1/1 | PASS |
| S03 | TBD / Q-items 闭环 | 1/1 | PASS |
| S04 | 三角色扫描 | 1/1 | PASS |
| S05 | 契约生成 + CONS-02 + 幂等 | 1/1 | PASS |
| S06 | Gate B 复核（退回不冻结） | 1/1 | PASS |
| S06-freeze | S06 子例：Gate B 退回→修复→冻结 + 未冻结拒绝实现 | 1/1 | PASS |
| S07 | 技术方案判级 + Gate C | 1/1 | PASS |
| S07-regular | S07 子例：常规 CRUD 跳过方案 | 1/1 | PASS |
| S07-security | S07 子例：安全敏感判级与强制扫描要求 | 1/1 | PASS |
| S08 | 实现纪律（分级 + 证据） | 1/1 | PASS |
| S08-nontrivial | S08 子例：非平凡逻辑 TDD + 开工现场 + 缺工具风险 | 1/1 | PASS |
| S08-security | S08 子例：安全敏感强制扫描 fallback 等价工具 | 1/1 | PASS |
| S09 | 交付核验 + 范围收缩 | 1/1 | PASS |
| S10 | 变更传播 | 1/1 | PASS |
| S11 | Git 安全 | 1/1 | PASS |
| S11-gh401 | S11 子例：真实远端 + gh 401 + revert + slug 冲突 | 1/1 | PASS |
| S12 | 经验沉淀 | 1/1 | PASS |
