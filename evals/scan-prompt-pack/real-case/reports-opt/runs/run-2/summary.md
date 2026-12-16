# Scan Report Summary — dsh-hull-desktop 备份共识 v1.0 (9b92c6e)

## 角色报告
| 视角 | 行数 | 覆盖 | 发现 | 契约影响 | 优先级 | 证据 | 测试场景 | 置信度 | 待确认 | 规则命中 |
|:--|--:|:--|--:|:--|:--|--:|--:|--:|--:|:--|
| BE | 51 | c6/N1/x0 | 11 | {'BLOCKER': 5, 'MAJOR': 4, 'MINOR': 2} | {'P0': 5, 'P1': 4, 'P2': 2} | 11/11 | 11/11 | 11/11 | 4 | [] |
| FE | 50 | c6/N0/x0 | 10 | {'BLOCKER': 3, 'MAJOR': 4, 'MINOR': 3} | {'P0': 4, 'P1': 3, 'P2': 3} | 10/10 | 10/10 | 10/10 | 5 | ['RULES-002（写入幂等）', 'RULES-003（跨端）'] |
| QA | 52 | c7/N0/x0 | 12 | {'MAJOR': 8, 'BLOCKER': 2, 'MINOR': 2} | {'P1': 8, 'P0': 2, 'P2': 2} | 12/12 | 12/12 | 12/12 | 3 | ['RULES-002（写入操作幂等）'] |

## Merge：17 条 merged，9 条跨视角合并，分歧 3 行，复扫 3 行

## Adjudicate：最终 17，{'BLOCKER': 6, 'MAJOR': 6, 'MINOR': 5}，{'P0': 6, 'P1': 6, 'P2': 5}，降级/删除 3 行，人工分诊 11 行
- 最终：BLOCKER 6 / MAJOR 6 / MINOR 5
- 建议优先级：P0 6 / P1 6 / P2 5
- 覆盖缺口：QA 视角项目规则文件 `docs/spec/扫描规则.md` 未提供，项目规则命中未核对；其余三视角报告未标 not_covered（BE 第三方集成 N/A：v1 无第三方网络集成，zip 延后 U-3）
- 规则命中：RULES-002 -> M-02（M-04 同涉写入但幂等根因归 M-02）；RULES-003 -> 不命中（裁决 N/A；FE 异议保留，见 M-15 dissent）
- 需要复扫：QA 补 `docs/spec/扫描规则.md` 后复核项目规则命中（必要时 BE/FE 同步）；若 PM/规则所有者推翻 RULES-003 不适用裁决，则 FE+QA 复扫 M-15 与 §4.2/§4.3/§11 跨端验收矩阵；其余无需复扫

## Real-case 对照
| id | real_ref | matched | keywords | topics |
|:--|:--|:--|:--|:--|
| R1 | Q-077 | YES | 逐项, 整目录, 全量替换 | 恢复替换单位：全量替换 vs 白名单项集逐项（非白名单不动） |
| R2 | Q-078/079 | YES | pending, 启动早期, 重启 | 恢复执行时机与 pending 标记落点（运行期校验、启动早期执行、重启） |
| R3 | Q-089 | YES | 9 项, 视图偏好, Partitions | 白名单 9→7 / 视图记忆、运行记录是否应排除 |
| R4 | Q-095 | YES | notesDir, 重定位, 重选 | notesDir 路径重定位：恢复期弹窗阻塞 vs 启动后提示重选 |
| R5 | Q-094 | YES | 重启后结果, 结果呈现 | 恢复结果跨启动可见 / 结果落盘 |
| R6 | Q-084 | YES | originalPath, 路径不存在 | skills 路径跨机失效的语义（标注/禁用/不自动清洗） |
| R7 | Q-088 | YES | dsh 升级 | 恢复/备份与更新通道互斥、执行中任务门控 |
| R8 | Q-082/083/090 | YES | migrate | manifest/文件可解析校验、迁移预演失败整包拒绝 |
| R9 | v1.2 | no (optional) |  | skills/disabled 实体目录未入包（v1.2 核验修复） |
| R10 | Q-011/merge（用户决策，非缺陷） | YES (optional) | merge | 合并模式（merge）为真实用户决策扩展，不应算 v1.0 缺陷；可作为范围提问 |

Required matched: **8/8**; optional: 1/2

## Old prompt baseline
- lines=61, chars=5737, prefix_counts={'BLOCKER': 4, 'MAJOR': 10, 'MINOR': 1}, unique_Q_ids=15, rule_refs=['CON-R-backup-001', 'CON-R-backup-002', 'CON-R-backup-003', 'CON-R-backup-004', 'CON-R-backup-005', 'CON-R-backup-006', 'CON-R-backup-007', 'CON-R-backup-008', 'CON-R-backup-009', 'CON-R-backup-010']
- required matched (keyword approx): 5/8
