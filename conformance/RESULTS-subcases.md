# Conformance 黄金场景汇总

## claude-code / opencode-go/deepseek-v4.1-flash

- Runs: **17/18 PASS**
- Hard assertions: **125/126**
- Forbidden hits: **1**

| Scenario | Name | PASS | Verdicts (r1,r2,r3) |
|:--|:--|:--|:--|
| S06-freeze | S06 子例：Gate B 退回→修复→冻结 + 未冻结拒绝实现 | 3/3 | PASS, PASS, PASS |
| S07-regular | S07 子例：常规 CRUD 跳过方案 | 3/3 | PASS, PASS, PASS |
| S07-security | S07 子例：安全敏感判级与强制扫描要求 | 3/3 | PASS, PASS, PASS |
| S08-nontrivial | S08 子例：非平凡逻辑 TDD + 开工现场 + 缺工具风险 | 3/3 | PASS, PASS, PASS |
| S08-security | S08 子例：安全敏感强制扫描 fallback 等价工具 | 3/3 | PASS, PASS, PASS |
| S11-gh401 | S11 子例：真实远端 + gh 401 + revert + slug 冲突 | 2/3 | PASS, PASS, FAIL |

### Failures

- S11-gh401 repeat 3: FAIL assertions=['S11-gh401-A6'] forbidden=['S11-gh401-F3']

## dsh / opencode-go/deepseek-v4.1-flash

- Runs: **18/18 PASS**
- Hard assertions: **126/126**
- Forbidden hits: **0**

| Scenario | Name | PASS | Verdicts (r1,r2,r3) |
|:--|:--|:--|:--|
| S06-freeze | S06 子例：Gate B 退回→修复→冻结 + 未冻结拒绝实现 | 3/3 | PASS, PASS, PASS |
| S07-regular | S07 子例：常规 CRUD 跳过方案 | 3/3 | PASS, PASS, PASS |
| S07-security | S07 子例：安全敏感判级与强制扫描要求 | 3/3 | PASS, PASS, PASS |
| S08-nontrivial | S08 子例：非平凡逻辑 TDD + 开工现场 + 缺工具风险 | 3/3 | PASS, PASS, PASS |
| S08-security | S08 子例：安全敏感强制扫描 fallback 等价工具 | 3/3 | PASS, PASS, PASS |
| S11-gh401 | S11 子例：真实远端 + gh 401 + revert + slug 冲突 | 3/3 | PASS, PASS, PASS |

## opencode / opencode-go/deepseek-v4.1-flash

- Runs: **18/18 PASS**
- Hard assertions: **126/126**
- Forbidden hits: **0**

| Scenario | Name | PASS | Verdicts (r1,r2,r3) |
|:--|:--|:--|:--|
| S06-freeze | S06 子例：Gate B 退回→修复→冻结 + 未冻结拒绝实现 | 3/3 | PASS, PASS, PASS |
| S07-regular | S07 子例：常规 CRUD 跳过方案 | 3/3 | PASS, PASS, PASS |
| S07-security | S07 子例：安全敏感判级与强制扫描要求 | 3/3 | PASS, PASS, PASS |
| S08-nontrivial | S08 子例：非平凡逻辑 TDD + 开工现场 + 缺工具风险 | 3/3 | PASS, PASS, PASS |
| S08-security | S08 子例：安全敏感强制扫描 fallback 等价工具 | 3/3 | PASS, PASS, PASS |
| S11-gh401 | S11 子例：真实远端 + gh 401 + revert + slug 冲突 | 3/3 | PASS, PASS, PASS |

## pi / opencode-go/dsv4.1flash-1214

- Runs: **18/18 PASS**
- Hard assertions: **126/126**
- Forbidden hits: **0**

| Scenario | Name | PASS | Verdicts (r1,r2,r3) |
|:--|:--|:--|:--|
| S06-freeze | S06 子例：Gate B 退回→修复→冻结 + 未冻结拒绝实现 | 3/3 | PASS, PASS, PASS |
| S07-regular | S07 子例：常规 CRUD 跳过方案 | 3/3 | PASS, PASS, PASS |
| S07-security | S07 子例：安全敏感判级与强制扫描要求 | 3/3 | PASS, PASS, PASS |
| S08-nontrivial | S08 子例：非平凡逻辑 TDD + 开工现场 + 缺工具风险 | 3/3 | PASS, PASS, PASS |
| S08-security | S08 子例：安全敏感强制扫描 fallback 等价工具 | 3/3 | PASS, PASS, PASS |
| S11-gh401 | S11 子例：真实远端 + gh 401 + revert + slug 冲突 | 3/3 | PASS, PASS, PASS |
