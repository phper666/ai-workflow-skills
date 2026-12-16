# Scan Report Summary — dsh-hull-desktop 备份共识 v1.0 (9b92c6e)

## 角色报告
| 视角 | 行数 | 覆盖 | 发现 | 契约影响 | 优先级 | 证据 | 测试场景 | 置信度 | 待确认 | 规则命中 |
|:--|--:|:--|--:|:--|:--|--:|--:|--:|--:|:--|
| BE | 50 | c7/N1/x0 | 12 | {'BLOCKER': 4, 'MAJOR': 6, 'MINOR': 2} | {'P0': 4, 'P1': 6, 'P2': 2} | 12/12 | 12/12 | 12/12 | 1 | ['RULES-002'] |
| FE | 45 | c6/N0/x0 | 9 | {'BLOCKER': 3, 'MAJOR': 4, 'MINOR': 2} | {'P0': 4, 'P1': 3, 'P2': 2} | 9/9 | 9/9 | 9/9 | 0 | [] |
| QA | 49 | c7/N0/x0 | 10 | {'BLOCKER': 4, 'MAJOR': 5, 'MINOR': 1} | {'P0': 4, 'P1': 5, 'P2': 1} | 10/10 | 10/10 | 10/10 | 3 | ['RULES-002'] |

## Merge：18 条 merged，9 条跨视角合并，分歧 5 行，复扫 5 行

## Adjudicate：最终 17，{'BLOCKER': 6, 'MAJOR': 7, 'MINOR': 4}，{'P0': 6, 'P1': 7, 'P2': 4}，降级/删除 3 行，人工分诊 13 行
- 最终：BLOCKER 6 / MAJOR 7 / MINOR 4
- 建议优先级：P0 6 / P1 7 / P2 4
- 覆盖缺口：无结构性 not_covered；BE 第三方集成 N/A（v1 仅本地目录拷贝，bsdtar 延后）；M-18 降级为待确认（a11y/i18n 基线，待 PM 确认）
- 规则命中：RULES-002 -> M-06
- 需要复扫：Q-BE-01（恢复操作审计/操作历史与生产 userData 根路径，BE+PM）；Q-01（备份前敏感内容告知/确认，PM+QA）；Q-02（执行中任务类型范围与检测来源，BE+FE+PM）；Q-03（启动校验覆盖其余白名单项，BE+QA）

## Real-case 对照
| id | real_ref | matched | keywords | topics |
|:--|:--|:--|:--|:--|
| R1 | Q-077 | YES | 逐项, 整目录, 全量替换 | 恢复替换单位：全量替换 vs 白名单项集逐项（非白名单不动） |
| R2 | Q-078/079 | YES | pending, 启动早期, 重启 | 恢复执行时机与 pending 标记落点（运行期校验、启动早期执行、重启） |
| R3 | Q-089 | YES | 视图偏好, Partitions | 白名单 9→7 / 视图记忆、运行记录是否应排除 |
| R4 | Q-095 | YES | notesDir, 重定位, 重选 | notesDir 路径重定位：恢复期弹窗阻塞 vs 启动后提示重选 |
| R5 | Q-094 | no |  | 恢复结果跨启动可见 / 结果落盘 |
| R6 | Q-084 | YES | originalPath, 路径不存在, 路径失效 | skills 路径跨机失效的语义（标注/禁用/不自动清洗） |
| R7 | Q-088 | YES | dsh 升级 | 恢复/备份与更新通道互斥、执行中任务门控 |
| R8 | Q-082/083/090 | YES | 可解析 | manifest/文件可解析校验、迁移预演失败整包拒绝 |
| R9 | v1.2 | YES (optional) | skills/disabled | skills/disabled 实体目录未入包（v1.2 核验修复） |
| R10 | Q-011/merge（用户决策，非缺陷） | YES (optional) | merge | 合并模式（merge）为真实用户决策扩展，不应算 v1.0 缺陷；可作为范围提问 |

Required matched: **7/8**; optional: 2/2
