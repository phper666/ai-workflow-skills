### 1. 覆盖清单

| 维度 | 状态 | 说明 / 证据 |
|:--|:--|:--|
| 状态机 | covered | §4.5 / §5 / §6、CON-R-backup-006/007；发现 BE-01、BE-06 |
| 数据与一致性 | covered | §4.1 / §4.4 / §4.7 / §10 CON-R-backup-001/005/006/008/010；发现 BE-04、BE-05、BE-07、BE-08、BE-09 |
| 权限与多租户 | covered | §7（CON-R004 主进程实现 + preload 桥）、§11、§13；桌面单用户无多租户隔离，已查资源级路径边界与 IPC 鉴权，发现 BE-03 |
| 第三方集成 | N/A | v1 无第三方网络集成；仅本机文件系统操作，归入数据一致性与安全维度，无认证/超时/重试/回调面 |
| 接口与数据模型 | covered | §4.3 manifest、§10 CON-R-backup-003/010、§13 复用入口；发现 BE-09、BE-11、BE-13 |
| 并发与容量 | covered | §4.4 / §5 / §6、CON-R-backup-005；发现 BE-02、BE-10 |
| 安全与敏感数据 | covered | §7、§4.2、§13；发现 BE-03、BE-12 |

### 2. 扫描发现

| id | 视角 | 类别 | 契约影响 | 建议优先级 | 证据 | 受影响规则/字段 | 影响 | 待确认角色 | 建议动作 | 建议测试场景 | 置信度 |
|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|
| BE-01 | BE | 状态机 | BLOCKER | P0 | §4.5 + §5 + §6 + CON-R-backup-007：恢复顺序为 rename→换入→校验→失败回滚，另写 `pending-restore`，但未定义标记写入/清除时序、成功校验后清除失败时的自愈判定、`pending-restore` 与多个 `.bak-<ts>` 并存时的优先级、回滚本身失败的行为 | `pending-restore`、`.bak-<ts>`、CON-R-backup-006/007 | 崩溃窗口可能把已成功恢复判为失败并回滚；多次恢复遗留多个预备份导致恢复目标不确定；回滚失败无兜底 | BE+PM | 明确两阶段状态机的标记内容、写入点、清除点、自愈判定优先级；定义多次恢复的 `.bak` 命名与处置、回滚失败的处理 | 在 rename 后/拷贝中/换入后/校验成功后各点注入崩溃，重启验证最终数据与回滚行为；模拟回滚失败 | high |
| BE-02 | BE | 幂等 | BLOCKER | P0 | §5 + §7 + §11 + RULES-002：备份/恢复仅描述单次流程，未定义重复点击、并发 IPC 调用、连续两次恢复、同目标目录重复备份的幂等键/锁/去重；备份按钮禁用只写 UI 层 | 备份/恢复 IPC 入口、目标目录、`pending-restore` | 并发拷贝互相覆盖；重复恢复生成多个 `.bak` 或覆盖写入中的备份；仅 UI 禁用可被直接调用绕过 | BE | 定义主进程互斥锁/单例、运行中重复请求的返回语义，明确是否主进程强制拦截 | 同时发起两次 backup/restore IPC、双击按钮、`pending-restore` 未消费时再次触发恢复 | high |
| BE-03 | BE | 安全 | BLOCKER | P0 | §6 + §7 + §13：仅说“仅接受 manifest 校验通过的备份目录”，未定义路径来源校验；新 IPC 复用 `hull:openDataDir` / `dialog:pickDirectory` 模式但未定义参数校验、目标目录范围、符号链接与路径穿越防护 | IPC 参数、备份目标目录、恢复来源目录 | 渲染层传入任意路径可越界读写；目标选到 userData 自身/子目录导致自拷贝；恶意备份目录借符号链接或相对路径覆盖外部文件 | BE+FE | 定义路径校验规则（禁止 userData 内部及系统目录、规范化、真实路径解析、拒绝符号链接）、IPC sender 校验与确认机制 | 传入 userData 自身/子目录、含 `../` 与 symlink 的目录、系统目录路径执行备份/恢复 | high |
| BE-04 | BE | 数据与一致性 | BLOCKER | P0 | §4.3 + §4.5 + §6 + §10 CON-R-backup-010：manifest 仅含格式版本/导出时间/应用版本/项清单/notes 原路径提示；§6 要求“文件损坏→拒绝恢复”但无校验和/大小/项完整性校验；启动校验仅覆盖 settings/boards 可解析 | `manifest.json` 字段、备份校验、启动校验 | 截断或损坏（workflows/notifications/skills JSON 等）的备份可通过 manifest 校验并整目录替换现数据，启动仅校验 settings/boards 无法检出 | BE | 为 manifest 定义每项完整性元信息（大小/校验和或哈希）与全量项校验范围；明确“文件损坏”检测口径；补充启动校验范围 | 对备份包内文件截断/改字节/删项后恢复，验证替换现数据前被拒绝 | high |
| BE-05 | BE | 数据与一致性 | MAJOR | P1 | §4.4 + §5 + CON-R-backup-005：仅要求“flush 各 store”并对执行中任务提示；未定义 flush 的 store 清单与等待对象，未定义拷贝期间用户编辑/并发写时的一致性保证 | flush 接口、拷贝一致性、“执行中任务”判定 | boards/notes/workflows 跨文件拷贝可能来自不同时点；无静止窗口或锁，一致性无法验收 | BE+PM | 列出需 flush 的 store 与等待方式；定义拷贝期间禁写/加锁/先快照策略；明确“执行中任务”的数据来源 | 拷贝过程中并发修改 notes/boards，验证备份包为同一时点一致快照或被拒绝 | high |
| BE-06 | BE | 状态机 | MAJOR | P1 | §4.5 要求“应用未运行：写 pending-restore → 重启后启动早期执行”，与 §5 流程、§11“进行中状态”冲突；未定义 pending 期间继续编辑的后果、取消/不重启的标记清理、有执行中任务时能否发起恢复 | `pending-restore`、UI 恢复流程、运行中任务判断 | pending 到重启之间编辑的数据被静默覆盖；取消重启后标记状态不确定；与 FE 交互流程不一致（cross_role） | BE+PM+FE | 明确恢复是否强制立即重启、pending 期间是否禁写/提示、取消后标记清除规则、执行中任务是否阻断恢复 | 写 pending-restore 后继续编辑再重启；取消重启后再打开应用；有任务运行时发起恢复 | medium |
| BE-07 | BE | 数据与一致性 | MAJOR | P1 | §4.7 + CON-R-backup-008 + §4.1：外置 notesDir 内容不打包，manifest 只记原路径提示；未定义原路径存在但内容不同/为空、settings.json 中 notesDir 与新机既有目录组合时如何取舍 | `notesDir`、`settings.json`、notes 数据 | 恢复后 settings 指向旧 notesDir 而包内 notes 落入默认目录，笔记看似丢失；新机原路径已有数据时取舍不明 | BE+PM | 定义原路径存在/不存在/内容差异各分支的恢复行为（采用/重定位/提示）与默认目录 notes 放置规则 | 外置 notesDir 备份恢复到空机、已配置不同 notesDir、同路径已有内容三种环境 | high |
| BE-08 | BE | 数据与一致性 | MAJOR | P1 | §4.7：Skills `disabled.json` 的 `originalPath` 为绝对路径，布局不一致时“按原路径不存在降级（提示手动处理），不静默改写”；未定义判定时机、提示载体、降级后的状态表达 | `skills/disabled.json`、`skills/trash.json`、提示 | BE 无法确定恢复时校验还是加载时校验；提示与状态存储无契约，可能错误禁用或静默丢失删除状态 | BE+PM | 定义 `originalPath` 存在性判定时机、降级的状态表达、提示方式与对应 IPC 返回 | 恢复含不存在 `originalPath` 的 disabled/trash 状态后打开 Skills 管理页 | medium |
| BE-09 | BE | 接口与数据模型 | MAJOR | P1 | §4.5 + §6 + §10 CON-R-backup-010：校验“manifest + schemaVersion 兼容”，但 manifest 未定义记录各 store 的 `schemaVersion`（settings/boards 各自 `migrate`）；未定义“高于/低于”按哪个版本判定、部分 store 不兼容是否整包拒绝、迁移链中途失败的回滚边界 | manifest `schemaVersion`、`SettingsProvider.migrate`、`KanbanStore.migrate` | 仅一个 store 版本过高时整包拒绝逻辑无法实现；迁移中途失败与回滚先后不明 | BE | 在 manifest 明确各数据项 `schemaVersion` 字段与兼容判定公式；定义迁移失败即回滚及其调用链 | 构造 settings 低/boards 高、低版本多级迁移失败、当前应用低于备份版本等场景 | high |
| BE-10 | BE | 并发与容量 | MAJOR | P1 | §4.3 + §5 + §6：仅定义目标不可写/空间不足报错中止；未定义目标目录已有内容的处理（覆盖/合并/拒绝）、拷贝中途失败或崩溃后的目标目录残留清理 | 导出目标目录、临时目录与清理 | 失败残留可能被误当完整备份；已有备份被半覆盖；重复备份行为不一致 | BE+PM | 定义先写隐藏临时目录、完成后原子 rename、失败清理；明确目标已有内容与同名备份策略、空间预检 | 目标已有旧备份、拷贝中拔盘/进程被杀、目标空间不足 | high |
| BE-11 | BE | 接口与数据模型 | MAJOR | P1 | §3 + §4.3 + §4.7：manifest 记录“notes 原路径提示”，被备份文件内含绝对路径（`settings.json` notesDir、`disabled.json` originalPath）；未定义跨机/跨 OS 路径分隔符、大小写与路径标准化规则 | manifest 路径字段、`settings.json`、`disabled.json` | 跨 OS 恢复后路径提示无法匹配；分隔符或大小写差异导致外置目录误判不存在并错误重定位/降级 | BE+PM | 定义 manifest 路径存储格式（相对/统一分隔符/归一化）及跨 OS 比较规则 | Windows 生成的备份在 macOS/Linux 恢复，验证路径提示与重定位/降级触发 | medium |
| BE-12 | BE | 安全与敏感数据 | MINOR | P2 | §4.5 + §7：恢复产生 `.bak-<ts>` 兜底副本，未定义成功恢复后的保留/清理策略与留存期限；备份含设置/看板敏感文本且不加密 | `.bak-<ts>` 生命周期 | 敏感数据副本长期滞留 userData；多次恢复累积占空间 | PM+BE | 明确成功/失败恢复后 `.bak` 的保留数量、清理时机与提示 | 连续恢复两次后检查 `.bak-*` 数量与内容 | medium |
| BE-13 | BE | 接口与数据模型 | MINOR | P2 | §5 + §6 + §11 + §13：枚举不可写/空间不足/manifest 缺失/格式版本不兼容/文件损坏/schemaVersion 高于当前/路径不存在/恢复崩溃等分支，但未定义新 IPC 通道、请求/响应字段、错误码枚举与 UI 提示映射 | 备份/恢复 IPC 契约、错误码 | 契约阶段需补造接口；失败原因不可区分，提示与自动化测试难对齐 | BE | 在契约阶段产出 IPC 通道、字段与错误码清单及提示映射 | 逐类失败分支注入，断言 IPC 错误码与提示映射 | high |

### 3. 待确认问题（证据不足时）

| id | 视角 | 问题 | 缺失证据 | 建议待确认角色 |
|:--|:--|:--|:--|:--|
| BE-Q1 | BE | 备份目标目录已有同名旧备份时用户期望覆盖、拒绝还是另存新目录 | PRD/调研未提供该边界场景，共识 §5 仅覆盖不可写/空间不足 | PM+BE |
| BE-Q2 | BE | “flush 各 store”具体覆盖哪些 store、是否存在异步写队列或防抖写 | 未提供实现代码/调研原文中的 store 写入模型，仅有 CON-R-backup-005 一句引用 | BE |
| BE-Q3 | BE | 外置 notesDir 在新机原路径存在且内容与备份时不同时，是保留现有、覆盖还是合并 | PRD/调研未提供该分支，共识 §4.7 仅覆盖原路径不存在 | PM+FE |

### 4. 规则命中

| 规则编号 | 是否命中 | 关联发现 id |
|:--|:--|:--|
| RULES-001 | 否 | —（本需求无分页接口） |
| RULES-002 | 是 | BE-02（备份/恢复写入操作未定义幂等策略） |
| RULES-003 | 否 | —（桌面单端，不涉 Web/移动端跨端交互） |

### 5. 汇总

- 视角：`BE`
- 发现数：BLOCKER 4 / MAJOR 7 / MINOR 2
- 覆盖：covered 6 / N/A 1 / not_covered 0
- 需要跨视角关注：BE-06（FE：§11 UI 流程与 §4.5 未运行要求冲突）、BE-07（PM/FE：外置 notesDir 恢复交互与数据语义）
