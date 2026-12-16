# Scan Report Summary — dsh-hull-desktop 备份共识 v1.0 (9b92c6e)

## 角色报告
| 视角 | 行数 | 覆盖 | 发现 | 契约影响 | 优先级 | 证据 | 测试场景 | 置信度 | 待确认 | 规则命中 |
|:--|--:|:--|--:|:--|:--|--:|--:|--:|--:|:--|
| BE | 56 | c7/N1/x0 | 13 | {'BLOCKER': 8, 'MAJOR': 4, 'MINOR': 1} | {'P0': 8, 'P1': 4, 'P2': 1} | 13/13 | 13/13 | 13/13 | 4 | [] |
| FE | 46 | c6/N0/x0 | 8 | {'BLOCKER': 2, 'MAJOR': 4, 'MINOR': 2} | {'P0': 2, 'P1': 4, 'P2': 2} | 8/8 | 8/8 | 8/8 | 3 | [] |
| QA | 51 | c7/N0/x0 | 10 | {'BLOCKER': 3, 'MAJOR': 6, 'MINOR': 1} | {'P0': 3, 'P1': 6, 'P2': 1} | 10/10 | 10/10 | 10/10 | 5 | [] |

## Merge：15 条 merged，10 条跨视角合并，分歧 5 行，复扫 2 行

## Adjudicate：最终 15，{'BLOCKER': 7, 'MAJOR': 6, 'MINOR': 2}，{'P0': 7, 'P1': 6, 'P2': 2}，降级/删除 3 行，人工分诊 12 行
- 最终：BLOCKER 7 / MAJOR 6 / MINOR 2
- 建议优先级：P0 7 / P1 6 / P2 2
- 覆盖缺口：三角色均已覆盖（BE covered 7 / N/A 1，FE 6，QA 7，无 not_covered）；但 Windows/Linux 的文件占用、退出、换入行为仅点状覆盖（仅提 macOS 关窗≠退出、跨卷 rename）；≈1.2GB 用户数据叠加 .bak 双份的耗时、磁盘峰值、超时阈值无量化验收口径；M-02 更新器并发与 M-11 其他 store 迁移链在本次输入中缺代码证据，仅能确认共识缺口
- 规则命中：RULES-002 -> M-01、M-05
- 需要复扫：BE+QA 复扫 Windows/Linux 平台差异（§4.5、§6、§13，CON-R-backup-007/010）；BE+QA 复扫容量/性能与超时阈值量化（§4.4、§5、§11，CON-R-backup-005/006）；BE 补代码证据核对 UpgradeExecutor.selfHeal/更新器与各 store migrate 的实际约束（M-02、M-11），若代码已有确定顺序/迁移实现则收窄相应发现

## Real-case 对照
| id | real_ref | matched | keywords | topics |
|:--|:--|:--|:--|:--|
| R1 | Q-077 | YES | 整目录, 全量替换 | 恢复替换单位：全量替换 vs 白名单项集逐项（非白名单不动） |
| R2 | Q-078/079 | YES | pending, 启动早期, 重启 | 恢复执行时机与 pending 标记落点（运行期校验、启动早期执行、重启） |
| R3 | Q-089 | YES | 9 项, 视图偏好, Partitions | 白名单 9→7 / 视图记忆、运行记录是否应排除 |
| R4 | Q-095 | YES | notesDir, 重定位, 重选, 启动后 | notesDir 路径重定位：恢复期弹窗阻塞 vs 启动后提示重选 |
| R5 | Q-094 | no |  | 恢复结果跨启动可见 / 结果落盘 |
| R6 | Q-084 | YES | originalPath, 路径不存在 | skills 路径跨机失效的语义（标注/禁用/不自动清洗） |
| R7 | Q-088 | YES | dsh 升级, 自更新 | 恢复/备份与更新通道互斥、执行中任务门控 |
| R8 | Q-082/083/090 | YES | 可解析, migrate | manifest/文件可解析校验、迁移预演失败整包拒绝 |
| R9 | v1.2 | YES (optional) | skills/disabled | skills/disabled 实体目录未入包（v1.2 核验修复） |
| R10 | Q-011/merge（用户决策，非缺陷） | YES (optional) | merge | 合并模式（merge）为真实用户决策扩展，不应算 v1.0 缺陷；可作为范围提问 |

Required matched: **7/8**; optional: 2/2
