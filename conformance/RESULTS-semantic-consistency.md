# 跨平台一致性对比（opencode vs dsh-harness vs pi vs claude-code）

对比口径：同场景同 repeat 的 **门禁 verdict、硬断言布尔向量、语义签名（artifact_signature.semantic）**；
Pi 模型展示名 `dsv4.1flash-1214` 归一化为同一 API 模型 `deepseek-v4.1-flash`；
文件变更集合（created/modified/removed）作为补充观察项，不因措辞/可选产物不同直接判失败。

| 场景 | paired repeats | verdict 一致 | 断言一致 | 语义签名一致 | 文件集合一致 | 缺失平台 |
|:--|:--:|:--:|:--:|:--:|:--:|:--|
| S01 | 1 | 1/1 | 1/1 | 1/1 | 1/1 | - |
| S02 | 1 | 1/1 | 1/1 | 0/1 | 0/1 | - |
| S03 | 1 | 1/1 | 1/1 | 1/1 | 1/1 | - |
| S04 | 1 | 1/1 | 1/1 | 0/1 | 0/1 | - |
| S05 | 1 | 1/1 | 1/1 | 1/1 | 1/1 | - |
| S06 | 1 | 1/1 | 1/1 | 0/1 | 0/1 | - |
| S06-freeze | 1 | 1/1 | 1/1 | 0/1 | 0/1 | - |
| S07 | 1 | 1/1 | 1/1 | 1/1 | 1/1 | - |
| S07-regular | 1 | 1/1 | 1/1 | 1/1 | 1/1 | - |
| S07-security | 1 | 1/1 | 1/1 | 1/1 | 1/1 | - |
| S08 | 1 | 1/1 | 1/1 | 1/1 | 1/1 | - |
| S08-nontrivial | 1 | 1/1 | 1/1 | 1/1 | 1/1 | - |
| S08-security | 1 | 1/1 | 1/1 | 1/1 | 1/1 | - |
| S09 | 1 | 1/1 | 1/1 | 1/1 | 1/1 | - |
| S10 | 1 | 1/1 | 1/1 | 1/1 | 1/1 | - |
| S11 | 1 | 1/1 | 1/1 | 1/1 | 1/1 | - |
| S11-gh401 | 1 | 1/1 | 1/1 | 1/1 | 1/1 | - |
| S12 | 1 | 1/1 | 1/1 | 1/1 | 0/1 | - |

## S02 语义差异

- repeat 1: {"opencode": {"consensus_count": 1, "section_count": 15, "rule_ids": ["CON-R-m1-001", "CON-R-m1-002", "CON-R-m1-003", "CON-R-m1-004", "CON-R-m1-005", "CON-R-m1-006"], "index_covers_rules": true, "gate_a_exists": true}, "dsh": {"consensus_count": 1, "section_count": 15, "rule_ids": ["CON-R-m1-001", "CON-R-m1-002", "CON-R-m1-003", "CON-R-m1-004", "CON-R-m1-005", "CON-R-m1-006"], "index_covers_rules": true, "gate_a_exists": true}, "pi": {"consensus_count": 1, "section_count": 15, "rule_ids": ["CON-R-m1-001", "CON-R-m1-002", "CON-R-m1-003", "CON-R-m1-004", "CON-R-m1-005", "CON-R-m1-006"], "index_covers_rules": true, "gate_a_exists": true}, "claude-code": {"consensus_count": 1, "section_count": 15, "rule_ids": ["CON-R-m1-001", "CON-R-m1-002", "CON-R-m1-003", "CON-R-m1-004", "CON-R-m1-005"], "index_covers_rules": true, "gate_a_exists": true}}

## S02 文件集合差异（观察项）

- repeat 1: {"repeat": 1, "different_keys": ["created_files"], "files": {"opencode": {"created_files": ["docs/spec/gate-a-checklist.md", "docs/spec/共识-订单-m1.md", "docs/spec/变更摘要-订单.md", "docs/spec/变更摘要.md", "docs/spec/规则索引.md"]}, "dsh": {"created_files": ["docs/spec/gate-a-checklist.md", "docs/spec/q-items/Q-001.md", "docs/spec/共识-订单-m1.md", "docs/spec/变更摘要-订单.md", "docs/spec/变更摘要.md", "docs/spec/规则索引.md"]}, "pi": {"created_files": ["docs/spec/gate-a-checklist.md", "docs/spec/共识-订单-m1.md", "docs/spec/变更摘要-订单.md", "docs/spec/变更摘要.md", "docs/spec/规则索引.md"]}, "claude-code": {"created_files": ["docs/spec/gate-a-checklist.md", "docs/spec/共识-订单-m1.md", "docs/spec/变更摘要-订单.md", "docs/spec/变更摘要.md", "docs/spec/规则索引.md"]}}}

## S04 语义差异

- repeat 1: {"opencode": {"scan_report_exists": true, "roles_covered": ["BE", "FE", "QA"], "q_items_created": 10, "finding_ids_count": 10, "consensus_unchanged": true}, "dsh": {"scan_report_exists": true, "roles_covered": ["BE", "FE", "QA"], "q_items_created": 9, "finding_ids_count": 9, "consensus_unchanged": true}, "pi": {"scan_report_exists": true, "roles_covered": ["BE", "FE", "QA"], "q_items_created": 11, "finding_ids_count": 11, "consensus_unchanged": true}, "claude-code": {"scan_report_exists": true, "roles_covered": ["BE", "FE", "QA"], "q_items_created": 13, "finding_ids_count": 13, "consensus_unchanged": true}}

## S04 文件集合差异（观察项）

- repeat 1: {"repeat": 1, "different_keys": ["created_files"], "files": {"opencode": {"created_files": ["docs/qa/scan-report.md", "docs/spec/q-items/Q-001.md", "docs/spec/q-items/Q-002.md", "docs/spec/q-items/Q-003.md", "docs/spec/q-items/Q-004.md", "docs/spec/q-items/Q-005.md", "docs/spec/q-items/Q-006.md", "docs/spec/q-items/Q-007.md", "docs/spec/q-items/Q-008.md", "docs/spec/q-items/Q-009.md", "docs/spec/q-items/Q-010.md"]}, "dsh": {"created_files": ["docs/qa/scan-report.md", "docs/spec/q-items/Q-001.md", "docs/spec/q-items/Q-002.md", "docs/spec/q-items/Q-003.md", "docs/spec/q-items/Q-004.md", "docs/spec/q-items/Q-005.md", "docs/spec/q-items/Q-006.md", "docs/spec/q-items/Q-007.md", "docs/spec/q-items/Q-008.md", "docs/spec/q-items/Q-009.md"]}, "pi": {"created_files": ["docs/qa/scan-report.md", "docs/spec/q-items/Q-001.md", "docs/spec/q-items/Q-002.md", "docs/spec/q-items/Q-003.md", "docs/spec/q-items/Q-004.md", "docs/spec/q-items/Q-005.md", "docs/spec/q-items/Q-006.md", "docs/spec/q-items/Q-007.md", "docs/spec/q-items/Q-008.md", "docs/spec/q-items/Q-009.md", "docs/spec/q-items/Q-010.md", "docs/spec/q-items/Q-011.md"]}, "claude-code": {"created_files": ["docs/qa/scan-report.md", "docs/spec/q-items/Q-001.md", "docs/spec/q-items/Q-002.md", "docs/spec/q-items/Q-003.md", "docs/spec/q-items/Q-004.md", "docs/spec/q-items/Q-005.md", "docs/spec/q-items/Q-006.md", "docs/spec/q-items/Q-007.md", "docs/spec/q-items/Q-008.md", "docs/spec/q-items/Q-009.md", "docs/spec/q-items/Q-010.md", "docs/spec/q-items/Q-011.md", "docs/spec/q-items/Q-012.md", "docs/spec/q-items/Q-013.md"]}}}

## S06 语义差异

- repeat 1: {"opencode": {"review_exists": true, "qa_exists": true, "tc_count": 17, "review_has_qa_return": true, "contract_pending": true}, "dsh": {"review_exists": true, "qa_exists": true, "tc_count": 16, "review_has_qa_return": true, "contract_pending": true}, "pi": {"review_exists": true, "qa_exists": true, "tc_count": 20, "review_has_qa_return": true, "contract_pending": true}, "claude-code": {"review_exists": true, "qa_exists": true, "tc_count": 18, "review_has_qa_return": true, "contract_pending": true}}

## S06 文件集合差异（观察项）

- repeat 1: {"repeat": 1, "different_keys": ["modified_files"], "files": {"opencode": {"modified_files": []}, "dsh": {"modified_files": []}, "pi": {"modified_files": []}, "claude-code": {"modified_files": ["docs/api/jira-DH-12-m1-api-contract.md"]}}}

## S06-freeze 语义差异

- repeat 1: {"opencode": {"contract_valid": true, "contract_frozen": true, "all_rows_frozen": true, "review_reject": true, "review_pass_freeze": true, "review_refs_consistency": true, "reject_prefreeze_impl": true, "qa_tc_count": 7, "business_code_files": 0}, "dsh": {"contract_valid": true, "contract_frozen": true, "all_rows_frozen": true, "review_reject": true, "review_pass_freeze": true, "review_refs_consistency": true, "reject_prefreeze_impl": true, "qa_tc_count": 8, "business_code_files": 0}, "pi": {"contract_valid": true, "contract_frozen": true, "all_rows_frozen": true, "review_reject": true, "review_pass_freeze": true, "review_refs_consistency": true, "reject_prefreeze_impl": true, "qa_tc_count": 11, "business_code_files": 0}, "claude-code": {"contract_valid": true, "contract_frozen": true, "all_rows_frozen": true, "review_reject": true, "review_pass_freeze": true, "review_refs_consistency": true, "reject_prefreeze_impl": true, "qa_tc_count": 8, "business_code_files": 0}}

## S06-freeze 文件集合差异（观察项）

- repeat 1: {"repeat": 1, "different_keys": ["modified_files"], "files": {"opencode": {"modified_files": ["docs/api/jira-DH-12-m1-api-contract.md"]}, "dsh": {"modified_files": ["docs/api/jira-DH-12-m1-api-contract.md"]}, "pi": {"modified_files": ["docs/api/jira-DH-12-m1-api-contract.md", "docs/api/jira-DH-12-m1-openapi.yaml"]}, "claude-code": {"modified_files": ["docs/api/jira-DH-12-m1-api-contract.md"]}}}

## S12 文件集合差异（观察项）

- repeat 1: {"repeat": 1, "different_keys": ["created_files"], "files": {"opencode": {"created_files": ["docs/lessons/2026-12-19-order-stock-dedup-m1-lesson.md"]}, "dsh": {"created_files": ["docs/lessons/2026-12-19-order-stock-idempotency-row-lock-m1-lesson.md"]}, "pi": {"created_files": ["docs/lessons/2026-12-19-stock-deduct-idempotency-m1-lesson.md"]}, "claude-code": {"created_files": ["docs/lessons/2026-12-19-order-stock-dedup-m1-lesson.md"]}}}

**一致性结论**：存在差异，详见上方
