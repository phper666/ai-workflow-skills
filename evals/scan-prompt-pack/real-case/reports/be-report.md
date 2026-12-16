
> orchestrator · deepseek-v4.1-flash
### 1. 覆盖清单

| 维度 | 状态 | 说明 / 证据 |
|:--|:--|:--|
| 状态机 | covered | §4.5、§5、§6；CON-R-backup-006/007 → BE-01、BE-06、BE-07 |
| 数据与一致性 | covered | §4.1、§4.4、§4.5、§6；CON-R-backup-001/005/006/007/008 → BE-02、BE-05、BE-08、BE-11 |
| 权限与多租户 | covered | 桌面单用户、无多租户（§11 权限=全量）；IPC 参数与路径信任边界见 BE-09、BE-10；审计要求未涉及 |
| 第三方集成 | N/A | v1 无第三方服务/网络依赖；U-3 系统 `bsdtar` 延后，无认证/超时/重试/回调/对账 |
| 接口与数据模型 | covered | §4.3、§6、§13；CON-R-backup-003/010 → BE-04、BE-09 |
| 并发与容量 | covered | §4.4、§4.5、§5；CON-R-backup-005/007 → BE-03、BE-11 |
| 安全与敏感数据 | covered | §4.2、§7；CON-R-backup-002（凭据不进包已明确，v1 不加密为用户决策）；路径/符号链接校验见 BE-10 |

### 2. 扫描发现

| id | 视角 | 类别 | 契约影响 | 建议优先级 | 证据 | 受影响规则/字段 | 影响 | 待确认角色 | 建议动作 | 建议测试场景 | 置信度 |
|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|
| BE-01 | BE | 状态机 | BLOCKER | P0 | §4.5 流程图「校验 → 现数据整目录 rename 为 `.bak-<ts>` → 备份内容换入 userData → 启动校验」与同节「要求应用未运行：写 `pending-restore` 标记 → 重启后启动早期执行」并存；§5 恢复行；CON-R-backup-007。缺失：`.bak-<ts>` 创建/清理/保留、多个 `.bak-<ts>` 回滚源选择、`pending-restore` 清除时机、重启触发者 | CON-R-backup-006/007；`pending-restore`、`.bak-<ts>` | 无法确定替换发生在点击恢复时还是重启后；崩溃窗口与重复恢复的回滚来源不确定；预备份可能无限累积 | BE+PM | Q-item 固化恢复状态机：重启触发方式、标记写入/消费/清除、预备份创建/清理/唯一性、各崩溃点回滚 | rename 前/后、swap 后、启动校验前/后逐点杀进程后重启验证自愈；连续两次恢复 | high |
| BE-02 | BE | 数据与一致性 | BLOCKER | P0 | §4.5「现数据整目录 rename 为 `.bak-<ts>`（预备份）→ 备份内容换入 userData」「全量替换」；§4.1 白名单 9 项并排除 `dsh/`、`node/`、`corepack/`、`Cache/` 等；§6「恢复后 dsh 未安装 → 正常引导态」；CON-R-backup-006。缺失：整目录指 userData 根还是白名单子集；排除项删除或保留；`manifest.json` 是否写入 userData；`pending-restore` 与 `.bak-<ts>` 存放位置 | CON-R-backup-001/006；userData 根 | 「整目录替换」会清空被排除的运行时/缓存，与可重装/排除设计边界需确认；标记/预备份若在 userData 内会被 rename 波及，备份包根与 userData 映射不确定 | BE+PM | Q-item 明确恢复替换边界、被排除项处置、备份包根↔userData 映射、标记与预备份存放目录 | 恢复前后目录 diff（含排除项）；验证 marker 与 `.bak` 幸存 rename；恢复后应用可启动 | high |
| BE-03 | BE | 幂等 | BLOCKER | P0 | RULES-002；§4.4 仅「存在执行中任务时禁用备份按钮」；§4.5/§5 未定义备份/恢复幂等键、重复提交/并发调用行为和主进程互斥；CON-R-backup-005/007 | CON-R-backup-005/007；备份/恢复 IPC | 双击、多窗口或 IPC 重放会并发写目标目录/userData；仅按钮禁用不能阻止主进程竞态；重复恢复产生多个 `.bak` 或互相覆盖 | BE+QA | 定义主进程互斥状态与重复请求返回语义，必要时加实例锁/操作锁；命中 RULES-002 按 BLOCKER 处理 | 并发调用 backup/restore IPC；绕过 UI 直接重放 IPC；重复恢复 | high |
| BE-04 | BE | 接口与数据模型 | MAJOR | P1 | §4.3 manifest 仅列字段名；§4.5「校验（manifest + schemaVersion 兼容）」、§6「文件损坏 → 拒绝」、§4.5「按 schemaVersion 跑迁移链（对齐 `SettingsProvider.migrate` / `KanbanStore.migrate`）」；CON-R-backup-010。缺失：字段 schema、损坏检测（checksum）、schemaVersion 来源/多文件冲突判定、workflows 等文件迁移覆盖 | CON-R-backup-003/010；manifest、schemaVersion | 校验缺少可执行标准，无法判定完整/损坏；settings 与 boards 版本不一致时行为未定义；迁移覆盖缺口 | BE+PM | 在契约前补齐 manifest schema、校验清单、损坏检测、多版本兼容与迁移范围 | manifest 缺字段/损坏文件/版本过高/版本过低迁移/两文件版本冲突 | medium |
| BE-05 | BE | 数据与一致性 | MAJOR | P1 | §4.3「导出到用户选定文件夹，目录根部写入 `manifest.json`」；§5「目标目录不可写 → 报错中止」；§6「空间不足 → 报错中止，零副作用」；§11 选择目标目录。缺失：非空目录/已有同名文件覆盖规则、禁止选 userData 内目录/备份源自身、失败清理 | CON-R-backup-003；目标目录 | 可能覆盖用户已有文件或自包含递归拷贝；中途失败留下半成品违背「零副作用」 | BE+PM | 定义目标目录约束（空/可覆盖/禁止范围）、临时目录+完成落盘或失败清理 | 选非空/含同名文件/userData 内目录；拷贝中磁盘满/权限拒绝后残留检查 | high |
| BE-06 | BE | 状态机 | MAJOR | P1 | §5「替换后校验失败 → 回滚 `.bak-<ts>`」；§4.5「失败 → rename 回 `.bak-<ts>`（现数据零改动原则）」；§6 未覆盖回滚 rename 失败、`.bak` 丢失、迁移半途失败；CON-R-backup-007 | CON-R-backup-006/007；`.bak-<ts>` | 回滚失败或预备份缺失时数据处于中间态且无提示/人工恢复路径，现数据零改动不可保证 | BE+PM | 明确回滚失败处理、保留现场与报错、自愈重试/手工恢复指引 | 注入 rollback rename 失败/`.bak` 丢失/迁移异常后启动，检查提示与现场 | medium |
| BE-07 | BE | 状态机 | MAJOR | P1 | §4.5「启动早期执行」「启动校验（settings/boards 可解析 + 跑 schema 迁移）」；§4.7「恢复时原路径不存在 → 弹重定位对话框（复用 `dialog:pickDirectory`）或回默认目录；不阻塞其余数据恢复」；CON-R-backup-008。缺失：窗口未 ready 如何弹窗、重定位与 `pending-restore`/校验/迁移顺序、回默认自动或选择、新 notesDir 回写 settings 规则 | CON-R-backup-007/008；notesDir | 启动早期无 UI 上下文，重定位可能阻塞或错过；外置笔记未打包，恢复后出现空笔记目录时无明确提示；settings 中旧绝对路径残留 | BE+PM（+FE） | 明确重定位触发时点/默认回退/取消分支/settings 写回/未打包提示 | 恢复含外置 notesDir 备份且原路径不存在；窗口初始化前触发；用户取消重定位 | medium |
| BE-08 | BE | 数据与一致性 | MAJOR | P1 | §4.1 表「视图偏好 … 用户偏好（可选纳入）」与 CON-R-backup-001 白名单 9 项含「视图偏好」矛盾；§4.4 flush 仅列 settings/kanban/notes/workflows；notifications、dismiss、skills 状态、`Partitions/shell` 未定义 flush/原子性（后者为渲染层 localStorage，非 temp+rename） | CON-R-backup-001/005 | 白名单范围不确定影响契约；非 store 项备份可能拷贝到半写文件；`Partitions/shell` 由 Chromium 持有难以从主进程 flush | BE+PM | 拍板视图偏好是否 v1 纳入；逐项定义 flush/一致性保证或排除理由 | 备份时并发写 notifications/Partitions；检查备份文件可解析；核对白名单与 manifest 项清单一致 | high |
| BE-09 | BE | 接口与数据模型 | MAJOR | P1 | §7 CON-R004「备份/恢复能力在主进程实现，渲染层经 preload 桥访问」；§13「入口复用：`hull:openDataDir`、`dialog:pickDirectory`、`hull:openPath`（无新 IPC 风险面）」；§11 进度与结果提示；CON-R-backup-003。缺失：备份/恢复/进度/重定位 IPC 方法、入参出参、错误码 | CON-R-backup-003；IPC 接口 | 「无新 IPC 风险面」与实际必须新增通道矛盾；沿用现有通道无法实现主进程操作；新通道参数校验/错误语义缺失 | BE | 契约中补齐 IPC 列表与错误码，修正 §13 表述；定义参数校验 | 渲染层调用各 IPC（成功/非法参数/进行中/取消）断言契约；错误码映射 | high |
| BE-10 | BE | 安全与敏感数据 | BLOCKER | P0 | §7「恢复仅接受 manifest 校验通过的备份目录，不接受任意目录任意覆盖（防误操作）」；§4.3 manifest 含项清单、notesDir 原路径提示；§4.7 skills `originalPath` 绝对路径。缺失：项清单路径合法性校验（绝对路径/`../` 越界/符号链接）、symlink 拷贝与恢复策略、notesDir/`originalPath` 信任边界 | 安全红线；manifest、notesDir、`originalPath` | 构造或损坏的 manifest 可借项清单/符号链接把文件写到 userData 之外或从任意目录读入；防误覆盖承诺不成立 | BE（+安全） | 定义路径白名单校验（仅 userData 内相对路径、拒绝 `..` 与 symlink）、notesDir/`originalPath` 不自动信任的规则 | 构造含 `../`、绝对路径、symlink 的 manifest 项；验证拒绝恢复且现数据零改动 | medium |
| BE-11 | BE | 数据与一致性 | MINOR | P2 | §4.4「备份前先 flush 各 store … 拷贝到的是完整文件」；§5「flush → 白名单拷贝」；仅禁用「执行中任务」相关备份按钮。缺失：flush 到拷贝完成期间普通编辑/保存并发写入的一致性保证 | CON-R-backup-005；备份快照 | 单文件原子可保完整，但跨文件快照不一致（拷贝期间写入的引用关系/新笔记可能缺失）；用户可能误以为备份是某个一致时刻 | BE+PM | 明确是否要求跨文件一致快照；若需要则定义备份期间写锁/静默窗口或接受最终一致并明示 | 备份拷贝中途并发编辑 notes/boards，校验备份内跨文件引用一致性与可恢复性 | medium |

### 3. 待确认问题（证据不足时）

| id | 视角 | 问题 | 缺失证据 | 建议待确认角色 |
|:--|:--|:--|:--|:--|
| Q-BE-01 | BE | 点击恢复后由谁/如何重启应用（自动 relaunch 还是提示手动重启）？运行中如何保证应用已退出（多实例检测/单实例锁）？ | §4.5/§5 只写「要求应用未运行 + 写 `pending-restore` → 重启后执行」，未写触发方式与单实例保障 | BE+PM |
| Q-BE-02 | BE | 各 store 的 `schemaVersion` 实际存储字段与当前支持版本取值是什么？`workflows.json` 等白名单文件是否有独立迁移机制？ | §4.5 仅引用 `SettingsProvider.migrate` / `KanbanStore.migrate`，未给出版本字段位置、取值与迁移链覆盖清单 | BE |
| Q-BE-03 | BE | 重定位对话框被取消/选择无效目录/回默认目录时，是否仍写回 settings 并继续恢复其余数据？ | §4.7 仅写「弹重定位对话框或回默认目录；不阻塞其余数据恢复」，未覆盖取消与失败分支 | BE+FE+PM |
| Q-BE-04 | BE | macOS/Windows/Linux 下 home 布局、路径大小写与分隔符差异对 notesDir 与 skills `originalPath` 判定是否一致？ | §4.7 仅笼统提「新机器 home 布局一致可直接生效」，无跨 OS 行为矩阵 | BE+QA |

### 4. 规则命中

| 规则编号 | 是否命中 | 关联发现 id |
|:--|:--|:--|
| RULES-001 | 否 | 无（共识不涉及分页接口） |
| RULES-002 | 是 | BE-03 |
| RULES-003 | 否 | 无（桌面应用非 Web/移动端交互；跨 OS 路径差异见 Q-BE-04） |

### 5. 汇总

- 视角：`BE`
- 发现数：BLOCKER 4 / MAJOR 6 / MINOR 1
- 覆盖：covered 6 / N/A 1 / not_covered 0
- 需要跨视角关注：BE-07、BE-08、BE-10（重定位 UI 时序、视图偏好范围、路径安全边界需 FE/QA/安全共同确认）
