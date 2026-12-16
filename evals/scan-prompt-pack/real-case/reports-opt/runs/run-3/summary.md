# Scan Report Summary — dsh-hull-desktop 备份共识 v1.0 (9b92c6e)

## 角色报告
| 视角 | 行数 | 覆盖 | 发现 | 契约影响 | 优先级 | 证据 | 测试场景 | 置信度 | 待确认 | 规则命中 |
|:--|--:|:--|--:|:--|:--|--:|--:|--:|--:|:--|
| BE | 52 | c6/N1/x0 | 13 | {'BLOCKER': 4, 'MAJOR': 7, 'MINOR': 2} | {'P0': 4, 'P1': 7, 'P2': 2} | 13/13 | 13/13 | 13/13 | 3 | ['RULES-002'] |
| FE | 51 | c6/N0/x0 | 10 | {'BLOCKER': 3, 'MAJOR': 6, 'MINOR': 1} | {'P0': 3, 'P1': 6, 'P2': 1} | 10/10 | 10/10 | 10/10 | 5 | ['RULES-002 幂等', 'RULES-003 跨端'] |
| QA | 51 | c7/N0/x0 | 12 | {'BLOCKER': 2, 'MAJOR': 9, 'MINOR': 1} | {'P0': 4, 'P1': 7, 'P2': 1} | 12/12 | 12/12 | 12/12 | 3 | ['RULES-002'] |

## Merge：18 条 merged，9 条跨视角合并，分歧 5 行，复扫 2 行

## Adjudicate：最终 17，{'BLOCKER': 5, 'MAJOR': 8, 'MINOR': 4}，{'P0': 5, 'P1': 8, 'P2': 4}，降级/删除 3 行，人工分诊 13 行
- 最终：BLOCKER 5 / MAJOR 8 / MINOR 4
- 建议优先级：P0 5 / P1 8 / P2 4
- 覆盖缺口：FE 未随输入提供项目规则 `docs/spec/扫描规则.md`，项目规则对照不完整；其余视角 `not_covered=0`
- 规则命中：RULES-002 -> M-02；RULES-003 经裁决未命中（Web/移动跨端口径不涵盖桌面多 OS，M-10 保留为通用跨平台质量项）
- 需要复扫：FE 补扫 `docs/spec/扫描规则.md` 补齐项目规则对照；无全量复扫必要

## Real-case 对照
| id | real_ref | matched | keywords | topics |
|:--|:--|:--|:--|:--|
| R1 | Q-077 | YES | 整目录, 全量替换, 非白名单 | 恢复替换单位：全量替换 vs 白名单项集逐项（非白名单不动） |
| R2 | Q-078/079 | YES | pending, 启动早期, 重启 | 恢复执行时机与 pending 标记落点（运行期校验、启动早期执行、重启） |
| R3 | Q-089 | YES | 9 项, 视图偏好, Partitions | 白名单 9→7 / 视图记忆、运行记录是否应排除 |
| R4 | Q-095 | YES | notesDir, 重定位, 重选 | notesDir 路径重定位：恢复期弹窗阻塞 vs 启动后提示重选 |
| R5 | Q-094 | YES | 结果可见, 结果呈现 | 恢复结果跨启动可见 / 结果落盘 |
| R6 | Q-084 | YES | originalPath, 路径不存在 | skills 路径跨机失效的语义（标注/禁用/不自动清洗） |
| R7 | Q-088 | no |  | 恢复/备份与更新通道互斥、执行中任务门控 |
| R8 | Q-082/083/090 | YES | 可解析, 整包拒绝, migrate | manifest/文件可解析校验、迁移预演失败整包拒绝 |
| R9 | v1.2 | YES (optional) | skills/disabled | skills/disabled 实体目录未入包（v1.2 核验修复） |
| R10 | Q-011/merge（用户决策，非缺陷） | YES (optional) | merge | 合并模式（merge）为真实用户决策扩展，不应算 v1.0 缺陷；可作为范围提问 |

Required matched: **7/8**; optional: 2/2

## Old prompt baseline
- lines=94, chars=8627, prefix_counts={'BLOCKER': 9, 'MAJOR': 13, 'MINOR': 2}, unique_Q_ids=24, rule_refs=['CON-R-backup-001', 'CON-R-backup-002', 'CON-R-backup-003', 'CON-R-backup-004', 'CON-R-backup-005', 'CON-R-backup-006', 'CON-R-backup-007', 'CON-R-backup-008', 'CON-R-backup-009', 'CON-R-backup-010']
- required matched (keyword approx): 6/8
