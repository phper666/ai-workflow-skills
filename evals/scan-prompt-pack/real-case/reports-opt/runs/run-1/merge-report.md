### 1. 合并发现集

| merged_id | 来源 id | 视角 | 类别 | 契约影响 | 建议优先级 | 证据 | 影响 | 待确认角色 | 建议动作 | 建议测试场景 | 置信度 | 备注(分歧/关联) |
|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|
| M-01 | BE-01 + QA-05 | BE+QA | 数据模型/兼容 | BLOCKER（QA-05 原 MAJOR） | P0（changed_by_merge：QA-05 原 P1） | §4.3 仅列 manifest 字段名；§6「文件损坏→拒绝恢复」；CON-R-backup-003/010 未定义 schema/校验方式；§4.3「格式版本」与 §4.5「schemaVersion」命名不一 | 无法一致解析 manifest 与检测损坏；字段/版本命名不统一致契约无法确定 | PM+BE | Q-item 冻结 manifest JSON schema、必填/可选字段、版本字段名、文件清单与完整性校验方式（checksum 等） | 字段缺失/损坏/截断 manifest；schemaVersion 过高拒绝、过低迁移；断言拒绝且零写入 | high | 优先级分歧见 §2；related M-07；schemaVersion 迁移部分见 M-07 |
| M-02 | BE-02 + QA-03 | BE+QA | 状态机 | BLOCKER | P0 | §4.5/§5、CON-R-backup-006/007：pending-restore 标记位置/写入时机、`.bak-<ts>` 命名与多个并存、自愈「新数据不完整」判据、成功后保留/清理、回滚失败均未定义；QA-03 标「保守按 P0，待人工分诊」 | 崩溃窗口误回滚、重复恢复或残留数据；回滚结果不可验证 | PM+BE（QA 分诊） | Q-item 补完整恢复状态机：标记存放位置、阶段切换顺序、自愈判据、`.bak` 保留/清理、回滚失败路径 | 写标记后、rename 后、换入中途、启动校验各阶段 kill 重启；多 `.bak` + 不完整新数据；回滚失败 | high（QA-03 medium） | related M-10、M-05；QA-03 标待人工分诊（复扫见 §4） |
| M-03 | BE-03 + QA-06 | BE+QA | 安全/红线验收 | BLOCKER | P0 | §4.5/§7、CON-R-backup-004/010：仅「manifest 校验通过」，未限定条目属 userData 白名单；无路径穿越/绝对路径/symlink/硬链接/指向 `.dsh` 的拒绝规则及 DSH_HOME 无访问断言 | 恶意或错误 manifest 写到 userData 外或覆盖非白名单/敏感目录；红线无法验收 | BE+安全+QA | Q-item 明确白名单路径边界与拒绝规则（绝对路径、`..`、symlink/hardlink、额外条目、指向 `.dsh`），校验失败整体拒绝零写入；补 DSH_HOME 未访问可观测断言 | 构造含 `../`、绝对路径、指向 userData 外 symlink、指向 `~/.dsh` 的包；断言拒绝且 DSH_HOME mtime/哈希无变化 | high（QA-06 medium） | related M-01；安全场景复扫见 §4 |
| M-04 | BE-06 + FE-03 + QA-02 | BE+FE+QA | 数据一致性/边界异常 | BLOCKER（BE-06/FE-03 原 MAJOR） | P0（changed_by_merge：BE-06、FE-03 原 P1） | §5/§6 仅目标不可写/空间不足中止；§11 未定义选择已有/非空备份目录、取消选择语义；未定义部分写入清理、manifest 最后原子落盘、是否原子提交 | 半成品残留/覆盖旧备份/目录混杂；「零副作用」不可断言；错误推迟到拷贝阶段暴露 | PM+BE+FE | Q-item 定已有备份目录策略（覆盖/新建子目录/拒绝）、备份前置校验（可写/空间/冲突）、临时目录+原子 rename、失败清理、manifest 最后写入、取消选择=中止 | 目标目录已有旧备份；连续两次备份；拷贝中途/空间不足/manifest 写入前崩溃；选不可写/已有目录；选后取消 | high | 优先级分歧见 §2；QA-02 命中 RULES-002 |
| M-05 | BE-05 + FE-02 + QA-07 | BE+FE+QA | 幂等/状态流转/防重复 | BLOCKER（BE-05 原 MAJOR） | P0（changed_by_merge：BE-05 原 P1） | §4.5/§5、CON-R-backup-005/006/007：未定义重复触发、并发 IPC 互斥、幂等键、按钮禁用矩阵、状态枚举；命中 RULES-002 | 双击/并发触发多恢复任务、多个 `.bak`、目标与 userData 并发写致数据损坏 | PM+BE+FE | Q-item 定单飞锁/互斥、重复请求返回码、状态枚举（idle/backing-up/restore-pending 等）、按钮禁用矩阵、恢复后退出/重启时序；命中 RULES-002 | 快速双击备份/恢复；备份中再备份/恢复；恢复中再恢复；pending-restore 再触发；绕过 UI 并发调用 IPC | high | 优先级分歧见 §2；related M-02、M-06、M-10 |
| M-06 | BE-04 + FE-09 | BE+FE | 并发一致性/状态来源 | MAJOR | P1 | §4.4/CON-R-backup-005 仅「flush 各 store」「存在执行中任务禁用备份」；未定义冻结写入/flush 失败、执行中任务定义与检测来源、主进程强制拦截；§13 未含状态查询、§11 未说明订阅来源 | 拷贝期间文件可变致跨文件不一致；禁用仅 UI 层可被 IPC 绕过；渲染层不知如何获取/订阅任务状态 | BE+PM+FE | Q-item 明确定义「执行中任务」清单与检测来源、IPC/事件订阅与初始化刷新时序、备份期间是否冻结写入、flush 失败行为、主进程强制拦截 | 备份中编辑 settings/boards；flush 抛错；任务起止时按钮状态变化；绕过 UI 直接调用备份 IPC | high（FE-09 medium） | related M-04、M-05；并入待确认 Q-02/QA-Q01；FE-09 复扫见 §4 |
| M-07 | BE-07 | BE | 接口数据模型/兼容迁移 | MAJOR | P1 | §4.5/§6、CON-R-backup-007/010 要求按 schemaVersion 跑迁移链、高于当前拒绝；未定义版本号来源文件、多文件版本如何判定、迁移中途失败是否回滚 | 迁移失败致半迁移状态；缺版本来源无法实现兼容判定 | BE+PM | Q-item 明确各数据文件 schemaVersion 读取规则、兼容判定入口、迁移失败回滚与错误返回 | 恢复高版本；迁移函数抛错；多文件 schemaVersion 不一致 | high | related M-01；QA-05 迁移失败回滚部分交叉引用 |
| M-08 | BE-08 + FE-07 + QA-04 | BE+FE+QA | 状态机/重定位/边界异常 | MAJOR | P1 | §4.7/CON-R-backup-008 仅「外置 notesDir 不打包、原路径不存在弹重定位或回默认、不阻塞其余」；未定义触发时机、取消/关闭语义、原路径展示、新目录不可写/同名冲突、设置迁移顺序、skills originalPath 降级 | 取消/关闭后 notesDir 状态不明；外置笔记归属不清；启动卡住或错误落盘；「不阻塞」时序无预期 | PM+BE+FE+QA | Q-item 定重定位触发时机（重启后早期 vs 恢复中）、按钮与默认动作、取消/关闭/回默认语义、原路径展示、不可写/冲突/外置笔记处理与弹窗时序、originalPath 降级判定 | 原 notesDir 不存在→选目录/取消/关闭/回默认；选不可写目录；选已有笔记目录；originalPath 不存在；与外置笔记并行恢复 | high（BE-08 medium） | related M-02、M-10；并入 Q-04、Q-FE-02?（注：Q-04 属取消路径） |
| M-09 | BE-09 + QA-10 | BE+QA | 数据模型/边界异常 | MAJOR | P1 | §4.1 表格 `Partitions/shell/` 标「可选纳入」但 CON-R-backup-001 计入 9 项白名单；未定义各项精确路径与缺失处理、外置 notesDir 时默认 notes 是否打包、非 `.md` 附件（U-5）、manifest 项清单对应 | 备份范围文档自相矛盾，实现/验收范围不一致；缺项/空包可能误判成功 | PM+QA+BE | Q-item 裁定 Partitions/shell 是否纳入 v1，固定每项精确相对路径、存在性/缺失策略、外置 notesDir 与默认 notes 关系、非 `.md` 处理、manifest 项清单断言规则 | 删除白名单某文件后备份；按白名单逐项存在/缺失；外置 notesDir；notes 放非 `.md`；断言 manifest 项清单 | high | 文档内部矛盾（§4.1 选项表 vs CON-R-backup-001） |
| M-10 | FE-01 | FE | 流程/状态门控 | MAJOR | P1 | §4.5/CON-R-backup-007 写 pending-restore→重启早期执行；§11 未定义重启提示、待重启态、按钮门控，未说明自动重启/引导 | 用户重复操作或误判失败；待重启期间按钮禁用范围未定 | PM+BE+FE | Q-item 定恢复触发→确认→写标记→重启（自动/引导）完整 UI 时序及 pending-restore 禁用范围 | 恢复后重启成功/失败/重启前再次点击恢复 | high | related M-02、M-08 |
| M-11 | FE-04 | FE | 二次确认/防误操作 | MAJOR | P1 | §7「不接受任意目录任意覆盖（防误操作）」、§12 全量替换；§11 未定义确认弹窗、文案与校验失败提示 | 误触即覆盖本机数据；「防误操作」无 UI 验收依据 | PM | Q-item 定恢复二次确认内容（覆盖范围、`.bak-<ts>` 说明）、默认焦点与取消行为 | 点击恢复→确认/取消；非法备份目录拒绝提示 | high | related M-04、M-10；Q-FE-01（是否展示备份摘要）可并入确认内容 |
| M-12 | FE-05 | FE | 跨端 | MAJOR | P1 | §4.3 mac/win10+/linux；§4.4「建议退出 Hull」、§4.5「应用未运行」；全文无平台差异说明；FE 命中 RULES-003 | macOS 关窗不退出进程，用户按「关闭窗口」后恢复可能不满足「应用未运行」；路径/对话框/快捷键差异未定 | PM+BE | Q-item 按 RULES-003 定三端交互差异（退出判定、路径展示、文件管理器/目录选择器、快捷键） | macOS 仅关窗后触发备份/恢复；Windows/Linux 退出后恢复 | high | RULES-003 适用性分歧见 §2 |
| M-13 | FE-06 | FE | 接口映射/错误码 | MAJOR | P1 | §6 列 8 类异常分支；CON-R-backup-004 仅「preload 桥」；§11 仅「成功/失败原因」 | 前端无法区分 manifest 缺失/格式不兼容/schemaVersion 过高/不可写/空间不足并给对应指引 | BE+PM | Q-item 补接口错误码/结构及每类对应提示与可重试动作 | 逐类触发失败验证提示准确且可操作 | high | related M-01、M-07 |
| M-14 | QA-01 | QA | 验收可观察性 | MAJOR | P1 | 全文无「验收标准」章节；§11 仅「进行中状态、成功/失败原因」；§6「dsh 未安装→正常引导态」无可判定描述 | 无法宣告验收，用例无通过/失败判据 | PM+QA | 增加验收标准章节，逐条 CON-R-backup-001~010 绑定可观察通过/失败条件 | 逐规则正反用例（成功/失败/边界） | high | 跨全部合并发现；QA-Q02（dsh 未安装表现）待确认 |
| M-15 | FE-08 | FE | 可访问性与体验 | MINOR | P2 | §11 仅 3 行功能表，未定义按钮/提示/错误文案、键盘与焦点、读屏播报、暗色主题适配 | 文案与无障碍无验收标准；暗色主题不一致 | PM | Q-item 补文案清单、焦点/键盘/读屏要求、主题遵循 | 键盘遍历操作、读屏播报进度与错误、暗色主题检查 | medium | Q-FE-02（i18n）待确认；related M-16 |
| M-16 | QA-08 | QA | 可测试性 | MINOR | P2 | §13 仅 `HULL_USER_DATA` 隔离；未给 manifest/最小备份包 fixture、崩溃窗口模拟、不可写/空间不足故障注入、执行中任务构造、进度/提示 UI 可断言点 | 关键异常路径依赖人工构造，难复现 | QA+BE | Q-item 定义 fixture、故障注入/崩溃模拟钩子及 UI 可观测点 | 最小备份包 fixture 与故障注入用例集 | medium | related M-02、M-04、M-15 |
| M-17 | QA-09 | QA | 非功能 | MINOR | P2 | §4.1 仅实测「≈364KB/1.2GB」；§6「空间不足→报错中止」未定义阈值/检查时机；无时长/包大小约束 | 「空间不足」与耗时无法验收 | PM+BE | Q-item 明确空间检查时机/阈值与包大小/耗时约束（或声明不约束） | 模拟剩余空间不足；大笔记集性能基线 | medium | related M-04（空间不足路径） |

### 2. 未合并的分歧

| 主题 | 各视角观点 | 分歧点 | 建议裁决 |
|:--|:--|:--|:--|
| M-05 重复触发/并发互斥优先级 | BE-05：MAJOR/P1；FE-02：BLOCKER/P0；QA-07：BLOCKER/P0 | 是否升至 P0 | 维持 P0（FE+QA 均 BLOCKER，RULES-002 命中，并发恢复可致目标与 userData 并发写）；交 adjudicate 终裁 |
| M-04 已有备份/失败清理优先级 | BE-06：MAJOR/P1；FE-03：MAJOR/P1；QA-02：BLOCKER/P0 | 备份失败清理与同名/已有备份是否 P0 | 交 adjudicate；倾向 P0（QA-02 含「半成品残留/零副作用」直接断言） |
| M-01 manifest schema 优先级 | BE-01：BLOCKER/P0；QA-05：MAJOR/P1 | manifest schema 缺失是否阻塞实现 | 维持 P0（BE-01：无 schema 无法实现一致解析与损坏检测）；QA-05 补充的版本命名与迁移问题按 M-01/M-07 拆分保留 |
| RULES-003 适用性 | FE：命中（FE-05 跨端差异）；BE：否（无跨端交互规则）；QA：未命中（Hull 桌面壳单端，无跨端交互规则） | 单应用 mac/win/linux 多平台是否适用跨端差异规则 | 交 adjudicate 裁定；FE-05 发现保留，规则命中标注三视角分歧 |

### 3. 视角覆盖汇总

| 视角 | 已跑? | covered | N/A | not_covered | 缺口 |
|:--|:--|:--|:--|:--|:--|
| BE | 是 | 5 | 2（权限与多租户、第三方集成） | 0 | 仅静态扫描共识（未核对现有代码/schema，部分发现可能已闭环，见 §4） |
| FE | 是 | 6 | 0 | 0 | 仅静态扫描共识；未核对实际 UI 现状与 i18n（Q-FE-01/02 待确认）；无 not_covered |
| QA | 是 | 7 | 0 | 0 | 仅静态扫描共识；无 fixture/脚本实跑，异常与安全场景未实测；无 not_covered |

### 4. 需要复扫

| 原因 | 建议复扫视角 | 章节/规则 |
|:--|:--|:--|
| QA-03 置信度 medium，且明确「保守按 P0，待人工分诊」（自愈「不完整」判据/多个 `.bak` 优先级待分诊） | BE+QA | §4.5、§5、CON-R-backup-006/007 |
| FE-09 置信度 medium，执行中任务状态来源/订阅需 BE 侧确认 | BE | §4.4、§11、§13、CON-R-backup-005；RULES-002 |
| QA-06 置信度 medium，安全场景未在真实环境验证（symlink/硬链接/指向 `.dsh` 拒绝 + DSH_HOME 无访问可观测断言） | QA+安全 | §7、CON-R-backup-004/010 |
| 三视角均基于共识静态扫描，未核对现有代码/既有 schema/接口约定（部分发现可能已闭环） | BE+FE | §4.1、§4.3、§4.5、§7 |
