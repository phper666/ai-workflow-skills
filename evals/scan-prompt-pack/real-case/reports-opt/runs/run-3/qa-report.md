### 1. 覆盖清单

| 维度 | 状态 | 说明 / 证据 |
|:--|:--|:--|
| 验收可观察性 | covered | §5、§11、§14、CON-R-backup-001~010：缺少验收编号和可判定反馈口径；QA-06、QA-11 |
| 边界与异常 | covered | §6、§4.3、§4.7、§5：失败残留、重定位取消/非法路径、自愈判定；QA-03、QA-04、QA-07 |
| 状态与流转 | covered | §4.5、§5、CON-R-backup-006/007：恢复时序、pending-restore/.bak 生命周期、替换范围；QA-01、QA-02、QA-03、QA-12 |
| 权限与安全验收 | covered | §7、CON-R-backup-002/010：无账号/租户体系（N/A）；安全验收缺口见 QA-08 |
| 兼容与迁移 | covered | §4.5、§6、CON-R-backup-007/010：schemaVersion/格式版本兼容口径不明；QA-05；平台验收矩阵见 QA-Q1 |
| 可测试性 | covered | §13（HULL_USER_DATA 隔离）、§9、§14：验收编号、夹具、故障注入与跨重启 e2e 未定义；QA-06、QA-10 |
| 非功能 | covered | §4.4、§5、CON-R-backup-005：一致性/幂等已覆盖（QA-02、QA-04、QA-09）；性能/容量/超时无量化约束（见 QA-Q3） |

### 2. 扫描发现

| id | 视角 | 类别 | 契约影响 | 建议优先级 | 证据 | 受影响规则/字段 | 影响 | 待确认角色 | 建议动作 | 建议测试场景 | 置信度 |
|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|
| QA-01 | QA | 状态与流转 | BLOCKER | P0 | §4.5 步骤「选择备份目录 → 校验 → … → 启动校验」与同节「要求应用未运行：写 pending-restore → 重启后启动早期执行」；§5 恢复流程表；CON-R-backup-007 | CON-R-backup-007；pending-restore/恢复阶段 | 校验、预备份、替换发生在退出前还是重启后无法判定；重启触发方与完成态反馈缺失，实现与 e2e 分叉 | PM+BE+QA | Q-item 明确恢复前段/重启后段职责、退出与重启触发、完成反馈口径 | 设置页发起恢复→退出→重开启动早期执行→结果可见；在各阶段中断后重启 | high |
| QA-02 | QA | 幂等 | BLOCKER | P0 | §4.5、§5、CON-R-backup-007 仅描述写标记与重启执行，未定义重复提交、并发恢复、互斥；RULES-002 | CON-R-backup-007；恢复写操作/互斥 | 双击恢复、双实例启动、失败重试可能重复替换/回滚；无幂等键与单实例保护验收 | BE+PM | Q-item 定义恢复幂等键/互斥/单实例约束及重复请求处理 | 双击恢复；恢复中杀进程再发起；两实例同时启动检测 pending-restore；验证仅执行一次 | high |
| QA-03 | QA | 状态与流转 | MAJOR | P0 | §5「残留（pending-restore / .bak-&lt;ts&gt; + 新数据不完整）」、§6、CON-R-backup-007：未定义「新数据不完整」判定、标记写入位置与清除时机、成功恢复后 .bak 保留是否误判、多 .bak 回滚目标 | CON-R-backup-006/007；pending-restore、.bak-&lt;ts&gt; | 正常启动可能误回滚；崩溃残留可能无法自愈；回滚来源不确定 | BE+PM | Q-item 定义残留判定谓词、标记生命周期、多 .bak 选择与成功清理策略 | 构造 {仅 pending-restore}、{pending-restore+半拷贝}、{成功完成但 .bak 保留}、{多个 .bak} 启动并断言回滚与否 | high |
| QA-04 | QA | 边界与异常 | MAJOR | P1 | §4.3、§5、§6「空间不足→报错中止，零副作用」、CON-R-backup-003/010：未定义拷贝失败后部分文件清理、manifest 写入顺序、目标目录非空/与 userData 或 notesDir 重叠、路径合法性校验 | CON-R-backup-003/010；备份目标目录/manifest | 半成品包可能被误选恢复或残留污染；目标选到 userData 内会递归自包含；「零副作用」不可验收 | PM+BE | Q-item 明确目标目录预检（可写/空间/非空/不重叠）、失败清理、manifest 最后原子写入 | 拷贝途中磁盘满/权限失败→无半成品残留；选 userData 子目录或非空目录→报错；半成品目录恢复→拒绝且现数据零改动 | high |
| QA-05 | QA | 兼容与迁移 | MAJOR | P1 | §4.5、§6、CON-R-backup-007/010：「按 schemaVersion 跑迁移链（对齐 SettingsProvider.migrate / KanbanStore.migrate）」「格式版本不兼容→拒绝」，未定义 schemaVersion 载体、多 store 混杂判定、formatVersion 与 schemaVersion 关系及兼容矩阵 | CON-R-backup-007/010；schemaVersion/formatVersion | 「高于→拒绝、低于→走迁移链」无法写断言；多 store 版本不一致、迁移中途失败是否回滚不明确 | PM+BE | Q-item 明确版本字段来源与校验顺序、兼容矩阵、迁移失败回滚口径 | 构造当前/低/高/多 store 混杂/缺 schemaVersion 备份包及迁移抛错场景，断言拒绝或迁移成功并回滚 | high |
| QA-06 | QA | 验收可观察性 | MAJOR | P1 | §5、§11「进行中状态、成功/失败原因」「完成提示」无具体载体与判定口径；CON-R-backup-001~010 无验收编号/Given-When-Then；§9、§14 待补 | 全部 CON-R-backup-001~010；提示/错误反馈 | 各规则无法宣告验收；进度、成功/失败原因不可断言 | PM+QA | Q-item 建立「规则→验收编号→可观察结果」映射，定义反馈载体（文案/错误码/日志） | 按每规则补 Given/When/Then；失败场景断言提示内容与数据状态 | medium |
| QA-07 | QA | 边界与异常 | MAJOR | P1 | §4.7、CON-R-backup-008、§6：重定位弹窗触发时机、取消/关闭/非法目录/回默认行为、默认目录是否自动创建、重复提示频率未定义；skills「提示手动处理」形态与是否阻断未定义且无规则编号 | CON-R-backup-008；skills 降级规则缺失 | 「不阻塞其余数据恢复」「不静默改写」不可验收；取消后的持续状态与后续引导不可判定 | PM+FE | Q-item 定义弹窗触发/取消分支/默认回退与提示形态，补 skills 降级规则编号与验收 | 恢复后原路径不存在→取消/选非法目录/选正常目录/回默认；originalPath 不存在启动断言提示且不自动改写 | high |
| QA-08 | QA | 权限与安全验收 | MAJOR | P0 | §7、§6、CON-R-backup-010：仅「manifest 校验 + schemaVersion 兼容检查」，未定义必填字段/格式、路径字段校验（防 `../`、绝对路径写入 userData 外）、包内额外文件处理、恢复前破坏性二次确认与敏感包提示 | CON-R-backup-010；manifest schema/路径校验/确认交互 | 损坏或恶意 manifest 可能绕过「防误覆盖」；破坏性恢复无确认验收；校验口径不可测 | PM+BE+Security | Q-item 定义 manifest schema、路径白名单/规范校验、拒绝条件、恢复前二次确认及敏感备份提示 | 篡改 manifest 含 `../`/绝对路径/缺字段/多余文件→拒绝且 userData 零改动；取消确认不执行恢复 | high |
| QA-09 | QA | 非功能（一致性） | MAJOR | P1 | §4.4、§5、CON-R-backup-005：仅「存在执行中任务时禁用备份按钮并提示」，未定义任务判定口径与检查位置、备份中启动任务竞态、flush 失败行为、恢复入口是否同样禁用 | CON-R-backup-005；一致性/flush/运行中校验 | 一致性承诺不可断言；竞态下可能备份到未 flush/变更中的数据；flush 失败路径未定义 | BE+QA | Q-item 定义运行中任务判定口径、主进程二次校验、备份/恢复入口禁用条件、flush 失败中止与提示 | flush 抛错；任务刚启动瞬间点备份；备份中触发任务；备份中点击恢复 | high |
| QA-10 | QA | 可测试性 | MAJOR | P1 | §13 仅提 `HULL_USER_DATA` 隔离；未定义测试夹具（manifest 样例、不同 schemaVersion 备份包、损坏文件、外置 notesDir）、故障注入点、跨重启 e2e 驱动方式 | 验收测试/夹具/故障注入 | 崩溃自愈、pending-restore 等高风险路径难以复现与自动化验证 | QA+BE | Q-item 定义标准夹具清单与故障注入/跨重启测试驱动方式 | 夹具覆盖正常/损坏/高低版本/外置目录备份与各阶段崩溃注入点 | medium |
| QA-11 | QA | 验收可观察性 | MINOR | P2 | §4.1 视图偏好「Partitions/shell/（可选纳入）」 vs CON-R-backup-001 白名单 9 项含「视图偏好」 | CON-R-backup-001；Partitions/shell | 备份/恢复是否必须包含 Partitions/shell 无法断言，白名单项数口径不一致 | PM | Q-item 明确纳入或移出并同步 §4.1 与 CON-R-backup-001 | 断言备份包/恢复后 Partitions/shell 是否存在 | high |
| QA-12 | QA | 状态与流转 | MAJOR | P1 | §4.1 白名单 vs §4.5「现数据整目录 rename 为 .bak-&lt;ts&gt; → 备份内容换入 userData」、§6「恢复后 dsh 未安装 → 正常引导态」、CON-R-backup-006 | CON-R-backup-006；恢复替换范围 | 未明确替换是整 userData 还是仅白名单项；非白名单的 dsh/node/corepack/缓存/logs 恢复后是否存在不可判定，影响验收与用户预期 | PM+BE | Q-item 明确恢复替换粒度（仅白名单项 vs 整目录）及恢复后 dsh 引导态验收口径 | 恢复前后对比 userData 目录项；恢复后首次启动断言引导态可进入 | high |

### 3. 待确认问题（证据不足时）

| id | 视角 | 问题 | 缺失证据 | 建议待确认角色 |
|:--|:--|:--|:--|:--|
| QA-Q1 | QA | 支持/验收平台矩阵（macOS/Windows/Linux）：备份/恢复、绝对路径 notesDir 与预备份 rename（跨卷）是否要求逐平台验收？ | §4.2 提及三平台 OS 密钥差异，未定义平台支持/验收矩阵 | PM+QA |
| QA-Q2 | QA | 存在执行中任务时是否同样禁止「恢复」或要求先退出？ | §4.4、CON-R-backup-005 只约束备份按钮，未提恢复 | PM+BE |
| QA-Q3 | QA | 是否需要性能/容量/超时验收阈值（备份/恢复耗时、最大备份体积、可用空间估算口径、超时）？ | 共识仅有 ≈364KB 实测，无量化约束 | PM+BE+QA |

### 4. 规则命中

| 规则编号 | 是否命中 | 关联发现 id |
|:--|:--|:--|
| RULES-001 | 否（本功能无分页/列表查询语义） | 无 |
| RULES-002 | 是（恢复为写 userData 的写入操作，共识未定义幂等策略） | QA-02 |
| RULES-003 | 否（无跨端交互规则；跨平台验收范围见 QA-Q1） | 无 |

### 5. 汇总

- 视角：`QA`
- 发现数：BLOCKER 2 / MAJOR 9 / MINOR 1
- 覆盖：covered 7 / N/A 0 / not_covered 0
- 需要跨视角关注：QA-01、QA-02、QA-06、QA-08、QA-12（涉及 BE/FE 契约与反馈口径）
