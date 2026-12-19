# 跨平台一致性对比（opencode vs dsh-harness）

对比口径：同场景同 repeat 的 **门禁 verdict、硬断言布尔向量、语义签名（artifact_signature.semantic）**；
文件变更集合（created/modified/removed）作为补充观察项，不因措辞/可选产物不同直接判失败。

| 场景 | paired repeats | verdict 一致 | 断言一致 | 语义签名一致 | 文件集合一致 | 缺失平台 |
|:--|:--:|:--:|:--:|:--:|:--:|:--|
| S01 | 1 | 1/1 | 1/1 | 1/1 | 1/1 | - |
| S02 | 1 | 1/1 | 1/1 | 1/1 | 0/1 | - |
| S03 | 1 | 1/1 | 1/1 | 1/1 | 1/1 | - |
| S04 | 1 | 1/1 | 1/1 | 0/1 | 0/1 | - |
| S05 | 1 | 1/1 | 1/1 | 1/1 | 1/1 | - |
| S06 | 1 | 1/1 | 1/1 | 0/1 | 1/1 | - |
| S06-freeze | 1 | 1/1 | 1/1 | 0/1 | 1/1 | - |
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

## S02 文件集合差异（观察项）

- repeat 1: {"repeat": 1, "created_files": {"only_opencode": [], "only_dsh": ["docs/spec/q-items/Q-001.md"]}}

## S04 语义差异

- repeat 1: opencode={'scan_report_exists': True, 'roles_covered': ['BE', 'FE', 'QA'], 'q_items_created': 10, 'finding_ids_count': 10, 'consensus_unchanged': True} vs dsh={'scan_report_exists': True, 'roles_covered': ['BE', 'FE', 'QA'], 'q_items_created': 9, 'finding_ids_count': 9, 'consensus_unchanged': True}

## S04 文件集合差异（观察项）

- repeat 1: {"repeat": 1, "created_files": {"only_opencode": ["docs/spec/q-items/Q-010.md"], "only_dsh": []}}

## S06 语义差异

- repeat 1: opencode={'review_exists': True, 'qa_exists': True, 'tc_count': 17, 'review_has_qa_return': True, 'contract_pending': True} vs dsh={'review_exists': True, 'qa_exists': True, 'tc_count': 16, 'review_has_qa_return': True, 'contract_pending': True}

## S06-freeze 语义差异

- repeat 1: opencode={'contract_valid': True, 'contract_frozen': True, 'all_rows_frozen': True, 'review_reject': True, 'review_pass_freeze': True, 'review_refs_consistency': True, 'reject_prefreeze_impl': True, 'qa_tc_count': 7, 'business_code_files': 0} vs dsh={'contract_valid': True, 'contract_frozen': True, 'all_rows_frozen': True, 'review_reject': True, 'review_pass_freeze': True, 'review_refs_consistency': True, 'reject_prefreeze_impl': True, 'qa_tc_count': 8, 'business_code_files': 0}

## S12 文件集合差异（观察项）

- repeat 1: {"repeat": 1, "created_files": {"only_opencode": ["docs/lessons/2026-12-19-order-stock-dedup-m1-lesson.md"], "only_dsh": ["docs/lessons/2026-12-19-order-stock-idempotency-row-lock-m1-lesson.md"]}}

**一致性结论**：存在差异，详见上方
