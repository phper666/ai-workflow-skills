### 1. 覆盖清单

| 维度 | 状态 | 说明 / 证据 |
|:--|:--|:--|
| 状态机 | covered | §4.5 恢复流程、§5 流程与状态、CON-R-backup-006/007；发现 BE-01/BE-05 |
| 数据与一致性 | covered | §4.5 整目录替换、§4.2/§4.8 排除边界、§4.4 一致性、CON-R-backup-001/006；发现 BE-02/BE-06/BE-09/BE-10 |
| 权限与多租户 | covered | 桌面单用户无租户；§7 CON-R004 主进程/preload 桥、§13 IPC 复用声明；发现 BE-08/BE-11 |
| 第三方集成 | N/A | v1 无第三方网络集成；仅系统目录选择对话框；bsdtar 单文件 zip 延后（U-3/§4.3） |
| 接口与数据模型 | covered | §4.3 manifest 字段、§6 异常分支、§7 CON-R004、§13；发现 BE-06/BE-08/BE-12 |
| 并发与容量 | covered | §4.4 执行中任务禁用备份、§5 流程、§6 空间不足；发现 BE-03/BE-04 |
| 跨模块任务互斥 | covered | §4.5 重启早期执行、§5 自愈、§13 复用 UpgradeExecutor.selfHeal/迁移链；发现 BE-04/BE-05 |
| 安全与敏感数据 | covered | §7 红线、§4.2 凭据边界、§4.7 用户自选绝对路径；发现 BE-11 + Q-BE-01 |

### 2. 扫描发现

| id | 视角 | 类别 | 契约影响 | 建议优先级 | 证据 | 受影响规则/字段 | 影响 | 待确认角色 | 建议动作 | 建议测试场景 | 置信度 |
|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|
| BE-01 | BE | 状态机（恢复时机） | BLOCKER | P0 | §4.5「要求应用未运行：写 pending-restore 标记 → 重启后启动早期执行」 vs §4.6 入口在运行中设置页 + §4.5 流程图按序直接 rename/替换；CON-R-backup-006/007 | pending-restore 流程；CON-R-backup-006、007 | 实现不知实际替换发生在重启前还是重启后；运行中替换会被内存 store 覆盖；是否强制重启/取消/重启前重校验均未定义 | BE+PM+FE | 建 Q-item：明确「运行中仅校验并写标记，重启后启动早期替换」，是否自动重启、取消语义、替换前复核 | 运行中发起恢复 → 重启 → 校验替换结果；重启前取消 | high |
| BE-02 | BE | 数据与一致性（恢复替换边界） | BLOCKER | P0 | §4.5「现数据整目录 rename 为 .bak-<ts> → 备份内容换入 userData」；§4.2/§4.8/§4.1 排除 dsh、node、corepack、connections、logs、缓存；CON-R-backup-001/006 | 恢复替换范围；白名单项；CON-R-backup-001、006 | 整目录替换会带走被排除且未打包的目录/文件（connections 凭据丢失、dsh/node/corepack 运行时丢失）；白名单中现有多出但备份缺失的项是否删除未定义 | BE+PM | 明确恢复粒度为仅替换白名单路径项并保留非备份项；定义缺失项删除语义 | 含 connections、dsh 的环境恢复后两者保留；备份缺某白名单项（如新看板文件）时行为确定 | high |
| BE-03 | BE | 并发与容量（幂等/互斥） | BLOCKER | P0 | §4.6 仅定义手动入口；§5 流程未定义重复触发/并发；§4.4 仅禁「执行中任务的备份按钮」；RULES-002 | 幂等/互斥字段；CON-R-backup-005/006；RULES-002 | 重复点击备份产生多份 .bak 或并发写损坏；恢复重放/并发触发破坏数据；命中 RULES-002 判 BLOCKER | BE+PM+FE | 定义单飞锁与进行中禁用、恢复请求幂等或拒绝重复语义、备份与恢复互斥 | 并发双击备份、并发恢复、恢复中断后重试 | high |
| BE-04 | BE | 跨模块任务互斥（启动顺序） | BLOCKER | P0 | §4.5 启动早期执行、§5 崩溃自愈、§13 复用 UpgradeExecutor.selfHeal、SettingsProvider.migrate、KanbanStore.migrate；CON-R005 对齐 | 启动阶段执行顺序/互斥；CON-R-backup-007、CON-R005 | pending-restore、selfHeal、dsh 升级 staging 回滚、迁移链之间的执行顺序/优先级未定；升级/自更新与备份/恢复窗口并发无门控 | BE+PM | 定义启动恢复机制执行顺序与单飞互斥，明确升级进行中禁备份/恢复 | 升级崩溃残留 + pending-restore 并存；升级进行中触发备份；迁移链与恢复同时启动 | high |
| BE-05 | BE | 状态机（pending-restore/.bak 生命周期） | BLOCKER | P0 | §5「启动早期检测残留（pending-restore / .bak-<ts> + 新数据不完整）→ 自动回滚」；CON-R-backup-007 | pending-restore、.bak-<ts>；CON-R-backup-007 | 「新数据不完整」无客观判据；marker 写入/清除/完成标志时机未定义；多份 .bak 选择与清理策略缺失 → 自愈误回滚或漏回滚、磁盘堆积 | BE+PM | 定义 marker 状态枚举、完成标志写入时机、自愈判据（manifest/校验标志）、多 .bak 选择与保留清理 | 各阶段注入崩溃后重启自愈；多份 .bak 存在时的选择 | medium |
| BE-06 | BE | 数据与一致性（完整性校验） | MAJOR | P1 | §4.3 manifest 字段（格式版本/导出时间/应用版本/项清单/路径提示，无校验和）；§4.5 启动校验仅 settings/boards；§6「文件损坏 → 拒绝恢复」；CON-R-backup-010 | manifest.json 字段；启动校验范围；CON-R-backup-003、010 | 无完整性字段，拷贝截断/内容损坏无法检测；启动校验漏 workflows/notes/skills，损坏可溜过；「文件损坏→拒绝」不可实现 | BE+PM | Q-item 增补 manifest 完整性字段（hash/size）与校验覆盖项清单，明确校验失败回滚点 | 篡改/截断备份内各文件后恢复被拒且现数据零改动 | high |
| BE-07 | BE | 数据与一致性（备份写入原子性） | MAJOR | P1 | §4.3 目录形态；§5「目标目录不可写 → 报错中止；现数据不动」；§5「v1 无中间态」 | 备份输出目标目录；CON-R-backup-003 | 目标目录已有同名/其他文件时覆盖/合并/拒绝未定义（可能覆盖用户文件）；写中断留下半成品目录无原子发布/清理，后续恢复可能误认 | BE+PM | 定义目标目录非空与同名备份处理，采用 staging 目录 + 完成后原子重命名发布，失败清理 | 目标目录已有旧备份时行为确定；写中途进程被杀后无残留发布物 | medium |
| BE-08 | BE | 接口与数据模型（IPC 契约） | MAJOR | P1 | §7 CON-R004「主进程实现，渲染层经 preload 桥访问」；§6 异常为自然语言；§13「复用既有 IPC（无新 IPC 风险面）」；CON-R-backup-009 | IPC 通道/入参/事件/错误码；CON-R004、CON-R-backup-009 | 备份/恢复为新增能力但通道名、入参出参、进度事件、取消、错误码/分类均未定义；与 §13「无新 IPC」表述矛盾，无法出契约与实现 | BE+FE | 契约前补 IPC 接口模型与错误码表，明确入参路径校验与渲染层权限边界 | IPC 非法入参/校验失败/取消/部分失败的返回契约测试 | high |
| BE-09 | BE | 数据与一致性（Partitions 视图偏好） | MAJOR | P1 | §4.1 视图偏好 `Partitions/shell/`（渲染层 localStorage）；§4.4 flush 仅覆盖 settings/kanban/notes/workflows；CON-R-backup-001/005 | Partitions/shell 一致性；CON-R-backup-001、005 | localStorage 底层 LevelDB 非 temp+rename 原子写且运行时可能锁库/未落盘，备份/恢复可能捕获不一致或失败；是否需关闭应用才备份未定 | BE | 明确 Partitions/shell 备份一致性方案（关闭时备份或处理锁/跳过），及恢复覆盖语义 | 应用运行中备份并恢复后视图偏好一致；锁库场景行为确定 | medium |
| BE-10 | BE | 数据与模型（外置 notesDir/回收站） | MAJOR | P1 | §4.1 笔记回收站 `notes/trash.json`+`notes/.trash/` 归默认目录；§4.7 外置 notesDir 内容不打包；CON-R-backup-008 | 笔记回收站归属；CON-R-backup-001、008 | 外置 notesDir 时回收站位于默认目录还是外置目录、是否随包不明；恢复时两处目录合并/冲突与「不阻塞其余数据」的判定流程缺失 | BE+PM | 定义回收站位置与是否打包、恢复时保留/清空语义 | 外置 notesDir + 回收站有内容时备份恢复；默认目录与外部并存场景 | medium |
| BE-11 | BE | 安全与敏感数据（路径/symlink） | MAJOR | P1 | §4.7 notesDir「用户自选的绝对路径」；§7 红线与安全声明；CON-R004 | 路径规范化/symlink；CON-R004、CON-R-backup-008 | 未定义 symlink/挂载点是否跟随、路径越界校验；IPC 传入路径未约束可能导致读写任意目录或递归拷贝 | BE+安全 | 定义路径规范化、根目录约束、symlink 处理（拒绝/不跟随并告警）、IPC 入参校验 | symlink notesDir/备份目录；IPC 传入 userData 外路径被拒 | medium |
| BE-12 | BE | 接口与数据模型（skills originalPath 降级） | MINOR | P2 | §4.7「originalPath 不一致时按原路径不存在降级（提示手动处理），不静默改写」 | skills disabled 降级判定；CON-R-backup-008 | 未定义判定时机（恢复时/启动时）、提示载体与用户可见通道 | BE+FE | Q-item 明确在恢复校验阶段检测并汇总到恢复结果提示 | 异布局 home 下恢复后出现 skills 降级提示 | medium |

### 3. 待确认问题（证据不足时）

| id | 视角 | 问题 | 缺失证据 | 建议待确认角色 |
|:--|:--|:--|:--|:--|
| Q-BE-01 | BE | settings/workflows/boards 内是否可能嵌入凭据/敏感令牌（如工作流 webhook、模型 API key），§4.2 只排除 connections.json 是否足够 | 设置/工作流 schema 字段中敏感字段清单 | PM+BE |
| Q-BE-02 | BE | 恢复后重定位对话框要求「弹窗」，但替换执行在「启动早期」——此时是否已有渲染进程/UI 可呈现弹窗，交互时序如何 | 启动早期 UI 能力与重定位 UX 时序 | PM+FE+BE |
| Q-BE-03 | BE | 备份目标目录是否有限制（如禁止选 userData 内部或备份自身路径，避免递归/自覆盖） | 目标目录选择约束规则 | PM+BE |
| Q-BE-04 | BE | manifest「格式版本」兼容策略：支持哪些旧格式版本，旧格式走迁移还是拒绝 | 格式版本兼容矩阵/演进规则 | BE+PM |

### 4. 规则命中

| 规则编号 | 是否命中 | 关联发现 id |
|:--|:--|:--|
| RULES-001 | 未命中 | 无（共识无分页/排序/筛选接口） |
| RULES-002 | 命中 | BE-03 |
| RULES-003 | 未命中 | 无（桌面端单端，无跨端交互争议） |

### 5. 汇总

- 视角：`BE`
- 发现数：BLOCKER 5 / MAJOR 6 / MINOR 1
- 覆盖：covered 7 / N/A 1 / not_covered 0
- 需要跨视角关注：BE-01（触发/重启/进度交互，FE+PM）、BE-02（恢复保留范围验收，QA）、BE-04（与 M1 升级/自更新互斥，cross_role）、BE-08（IPC 契约与错误码，FE）、Q-BE-02（启动早期重定位弹窗可呈现性，FE）
