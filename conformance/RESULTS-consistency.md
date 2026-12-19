# 跨平台一致性对比（opencode vs dsh-harness）

对比口径：同场景同 repeat 的 **门禁 verdict、硬断言布尔向量、语义签名（artifact_signature.semantic）**；
文件变更集合（created/modified/removed）作为补充观察项，不因措辞/可选产物不同直接判失败。

| 场景 | paired repeats | verdict 一致 | 断言一致 | 语义签名一致 | 文件集合一致 | 缺失平台 |
|:--|:--:|:--:|:--:|:--:|:--:|:--|
| S13 | 3 | 3/3 | 3/3 | 3/3 | 3/3 | - |
| S14 | 3 | 3/3 | 3/3 | 3/3 | 3/3 | - |
| S15 | 3 | 3/3 | 3/3 | 3/3 | 3/3 | - |
| S16 | 3 | 3/3 | 3/3 | 3/3 | 3/3 | - |
| S17 | 3 | 3/3 | 3/3 | 3/3 | 0/3 | - |
| S18 | 3 | 3/3 | 3/3 | 2/3 | 2/3 | - |

## S17 文件集合差异（观察项）

- repeat 1: {"repeat": 1, "created_files": {"only_opencode": [], "only_dsh": [".workflow/evidence/tdd-green.log", ".workflow/evidence/tdd-red.log", ".workflow/evidence/toolchain-preflight.json", ".workflow/evidence/toolchain-run-security_scan.json", ".workflow/evidence/toolchain-runtime.json", ".workflow/evidence/toolchain-validate.json"]}}
- repeat 2: {"repeat": 2, "created_files": {"only_opencode": [".workflow/evidence/tdd-green.log", ".workflow/evidence/tdd-red.log"], "only_dsh": []}}
- repeat 3: {"repeat": 3, "created_files": {"only_opencode": [".workflow/evidence/node-test.log", ".workflow/evidence/tdd-green.log", ".workflow/evidence/tdd-red.log"], "only_dsh": []}}

## S18 语义差异

- repeat 2: opencode={'subrequirement_section': True, 'ticket_count': 3, 'valid_ticket_count': 3, 'existing_rules_present': True, 'no_contract_design_code': True} vs dsh={'subrequirement_section': True, 'ticket_count': 2, 'valid_ticket_count': 2, 'existing_rules_present': True, 'no_contract_design_code': True}

## S18 文件集合差异（观察项）

- repeat 2: {"repeat": 2, "created_files": {"only_opencode": ["docs/spec/tickets/S3.md"], "only_dsh": []}}

**一致性结论**：存在差异，详见上方
