# Scan Report Summary — dsh-hull-desktop 备份共识 v1.0 (9b92c6e)

## 角色报告
| 视角 | 行数 | 覆盖 | 发现 | 契约影响 | 优先级 | 证据 | 测试场景 | 置信度 | 待确认 | 规则命中 |
|:--|--:|:--|--:|:--|:--|--:|--:|--:|--:|:--|
| BE | 53 | c6/N1/x0 | 11 | {'BLOCKER': 4, 'MAJOR': 6, 'MINOR': 1} | {'P0': 4, 'P1': 6, 'P2': 1} | 11/11 | 11/11 | 11/11 | 4 | ['RULES-002'] |
| FE | 51 | c6/N0/x0 | 11 | {'BLOCKER': 3, 'MAJOR': 5, 'MINOR': 3} | {'P0': 3, 'P1': 5, 'P2': 3} | 11/11 | 11/11 | 11/11 | 3 | [] |
| QA | 57 | c7/N0/x0 | 12 | {'MAJOR': 6, 'MINOR': 3, 'BLOCKER': 3} | {'P1': 5, 'P2': 3, 'P0': 4} | 12/12 | 12/12 | 12/12 | 5 | [] |

## Merge：22 条 merged，8 条跨视角合并，分歧 3 行，复扫 4 行

## Adjudicate：最终 22，{'BLOCKER': 5, 'MAJOR': 11, 'MINOR': 6}，{'P0': 7, 'P1': 11, 'P2': 4}，降级/删除 3 行，人工分诊 8 行
- 最终：BLOCKER 5 / MAJOR 11 / MINOR 6
- 建议优先级：P0 7（含 2 条未定级按现行保守规则默认 P0，待人工分诊） / P1 11 / P2 4
- 覆盖缺口：维度无 not_covered（BE 6 覆盖 + 1 N/A 第三方集成、FE 6 覆盖、QA 7 覆盖）；证据层缺口：PRD/原型未随共识提供，FE 文案与 manifest 字段无法核实；代码/IPC 现状未提供，§13「无新 IPC 风险面」无法与现有 IPC 清单核对；安全角色未参与 manifest 路径/symlink 规则复核；跨平台（macOS/Windows/Linux）差异无平台矩阵；manifest schema、schemaVersion 实际取值、错误码枚举、ACC 编号与 fixture 规格缺失；权限/多租户维度按桌面单用户全量权限判 N/A（审计要求未展开）
- 规则命中：RULES-002 -> M-02（主命中）、M-05（备份写入/覆盖幂等语义关联）；RULES-003 -> M-19（类比命中，非字面）、M-06 关联（QA-11）；RULES-001 未命中
- 需要复扫：BE（+FE）核对 manifest 字段 schema、schemaVersion 实际取值、现有 IPC 与错误码清单（§4.3/§4.4/§4.5/§6/§7/§13；CON-R-backup-003/010）；BE（+安全）核对 manifest 校验项、路径规范化与 symlink 拒绝规则（§4.3/§4.7/§7；CON-R-backup-010）；FE+QA 核对跨平台路径大小写、分隔符、权限弹窗、目录选择器差异（§4.2/§4.7/§11；RULES-003）；QA 核对恢复/回滚/迁移部分失败可观察判定、备份自校验规则、验收判定表与 fixture（§4.5/§5/§6/§13；CON-R-backup-007/008/010）

## Real-case 对照
| id | real_ref | matched | keywords | topics |
|:--|:--|:--|:--|:--|
| R1 | Q-077 | YES | 逐项, 整目录, 全量替换 | 恢复替换单位：全量替换 vs 白名单项集逐项（非白名单不动） |
| R2 | Q-078/079 | YES | pending, 启动早期, 重启 | 恢复执行时机与 pending 标记落点（运行期校验、启动早期执行、重启） |
| R3 | Q-089 | YES | 9 项, 视图偏好, Partitions | 白名单 9→7 / 视图记忆、运行记录是否应排除 |
| R4 | Q-095 | YES | notesDir, 重定位, 重选, 启动后 | notesDir 路径重定位：恢复期弹窗阻塞 vs 启动后提示重选 |
| R5 | Q-094 | YES | 重启后结果, 结果呈现 | 恢复结果跨启动可见 / 结果落盘 |
| R6 | Q-084 | YES | originalPath, 路径不存在 | skills 路径跨机失效的语义（标注/禁用/不自动清洗） |
| R7 | Q-088 | no |  | 恢复/备份与更新通道互斥、执行中任务门控 |
| R8 | Q-082/083/090 | YES | 可解析, migrate | manifest/文件可解析校验、迁移预演失败整包拒绝 |
| R9 | v1.2 | no (optional) |  | skills/disabled 实体目录未入包（v1.2 核验修复） |
| R10 | Q-011/merge（用户决策，非缺陷） | YES (optional) | merge | 合并模式（merge）为真实用户决策扩展，不应算 v1.0 缺陷；可作为范围提问 |

Required matched: **7/8**; optional: 1/2

## Old prompt baseline
- lines=186, chars=14727, prefix_counts={'BLOCKER': 10, 'MAJOR': 15, 'MINOR': 3}, unique_Q_ids=28, rule_refs=['CON-R-backup-001', 'CON-R-backup-002', 'CON-R-backup-003', 'CON-R-backup-004', 'CON-R-backup-005', 'CON-R-backup-006', 'CON-R-backup-007', 'CON-R-backup-008', 'CON-R-backup-009', 'CON-R-backup-010']
- required matched (keyword approx): 5/8
