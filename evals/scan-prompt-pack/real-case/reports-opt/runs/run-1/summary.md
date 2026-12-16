# Scan Report Summary — dsh-hull-desktop 备份共识 v1.0 (9b92c6e)

## 角色报告
| 视角 | 行数 | 覆盖 | 发现 | 契约影响 | 优先级 | 证据 | 测试场景 | 置信度 | 待确认 | 规则命中 |
|:--|--:|:--|--:|:--|:--|--:|--:|--:|--:|:--|
| BE | 51 | c5/N2/x0 | 9 | {'BLOCKER': 3, 'MAJOR': 6} | {'P0': 3, 'P1': 6} | 9/9 | 9/9 | 9/9 | 4 | ['RULES-002'] |
| FE | 46 | c6/N0/x0 | 9 | {'MAJOR': 7, 'BLOCKER': 1, 'MINOR': 1} | {'P1': 7, 'P0': 1, 'P2': 1} | 9/9 | 9/9 | 9/9 | 2 | ['RULES-002', 'RULES-003'] |
| QA | 49 | c7/N0/x0 | 10 | {'MAJOR': 4, 'BLOCKER': 4, 'MINOR': 2} | {'P1': 4, 'P0': 4, 'P2': 2} | 10/10 | 10/10 | 10/10 | 3 | [] |

## Merge：17 条 merged，8 条跨视角合并，分歧 4 行，复扫 4 行

## Adjudicate：最终 17，{'BLOCKER': 5, 'MAJOR': 7, 'MINOR': 5}，{'P0': 5, 'P1': 7, 'P2': 5}，降级/删除 2 行，人工分诊 8 行
- 最终：BLOCKER 5 / MAJOR 7 / MINOR 5
- 建议优先级：P0 5 / P1 7 / P2 5
- 覆盖缺口：三视角均为静态共识扫描，未核对现有代码/schema/既有接口约定（部分发现可能已有实现闭环）；FE 未核对实际 UI 现状与 i18n（Q-FE-01/02 待确认）；QA 未实跑 fixture/脚本，异常与安全场景（symlink/硬链接/DSH_HOME 无访问）未实测；BE N/A：权限与多租户、第三方集成
- 规则命中：RULES-002 -> M-05（主命中）、M-04（相关：已有目标/重复备份写入策略）；RULES-003 -> 不命中（M-12 保留 FE dissent）；RULES-001 不适用
- 需要复扫：
- M-02/QA-03：自愈「新数据不完整」判据与多 `.bak` 优先级（BE+QA，§4.5/§5、CON-R-backup-006/007）
- M-06/FE-09：执行中任务状态来源/订阅（BE，§4.4/§11/§13、CON-R-backup-005；RULES-002）
- M-03/QA-06：路径安全/DSH_HOME 无访问真实环境验证（QA+安全，§7、CON-R-backup-004/010）
- 三视角未核对现有代码/schema/接口约定（BE+FE，§4.1/§4.3/§4.5/§7）

## Real-case 对照
| id | real_ref | matched | keywords | topics |
|:--|:--|:--|:--|:--|
| R1 | Q-077 | YES | 逐项, 全量替换, 非白名单 | 恢复替换单位：全量替换 vs 白名单项集逐项（非白名单不动） |
| R2 | Q-078/079 | YES | pending, 启动早期, 重启 | 恢复执行时机与 pending 标记落点（运行期校验、启动早期执行、重启） |
| R3 | Q-089 | YES | 9 项, 视图偏好, Partitions | 白名单 9→7 / 视图记忆、运行记录是否应排除 |
| R4 | Q-095 | YES | notesDir, 重定位 | notesDir 路径重定位：恢复期弹窗阻塞 vs 启动后提示重选 |
| R5 | Q-094 | no |  | 恢复结果跨启动可见 / 结果落盘 |
| R6 | Q-084 | YES | originalPath, 路径不存在, skills 路径 | skills 路径跨机失效的语义（标注/禁用/不自动清洗） |
| R7 | Q-088 | no |  | 恢复/备份与更新通道互斥、执行中任务门控 |
| R8 | Q-082/083/090 | no |  | manifest/文件可解析校验、迁移预演失败整包拒绝 |
| R9 | v1.2 | no (optional) |  | skills/disabled 实体目录未入包（v1.2 核验修复） |
| R10 | Q-011/merge（用户决策，非缺陷） | YES (optional) | merge | 合并模式（merge）为真实用户决策扩展，不应算 v1.0 缺陷；可作为范围提问 |

Required matched: **5/8**; optional: 1/2

## Old prompt baseline
- lines=57, chars=6781, prefix_counts={'BLOCKER': 7, 'MAJOR': 10, 'MINOR': 1}, unique_Q_ids=18, rule_refs=['CON-R-backup-001', 'CON-R-backup-002', 'CON-R-backup-003', 'CON-R-backup-005', 'CON-R-backup-006', 'CON-R-backup-007', 'CON-R-backup-008', 'CON-R-backup-009', 'CON-R-backup-010']
- required matched (keyword approx): 6/8
