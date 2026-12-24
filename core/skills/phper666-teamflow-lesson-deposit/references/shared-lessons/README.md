# shared-lessons（团队共享经验层）

**实体已导入**（4 条去项目化通用 lessons，随 `lesson-deposit` skill 分发）：

| ID | 主题 | 来源 |
|:--|:--|:--|
| `SL-0001` | Electron preload 挂载点（webPreferences/session，不是 loadURL 选项） | dsh-hull-desktop（去项目化） |
| `SL-0002` | 多模块全局 CSS 类名前缀撞车/样式泄漏 | dsh-hull-desktop（去项目化） |
| `SL-0003` | 发布流水线禁止 mutable tag（供应链风险） | dsh-hull-desktop（去项目化） |
| `SL-0004` | 多 spawn 通道 node 路径漂移 + spawn error 未监听 | dsh-hull-desktop（去项目化） |

## 规则

- 进入条件：至少两个项目/模块真正复用，或明确的通用栈/平台坑；过三硬标准（可复用/非显而易见/有代价）。
- 去项目化：去业务名/私有路径/内部代号；保留问题类型、等价错误码/包名/版本、反例、适用边界。
- frontmatter 必填：`id`（`SL-xxxx`）、`scope: shared`、`module`、`tags`、`keywords`、`applies_to`、`not_applicable`、`status`、`promoted_to`；`born_req/born_prd` 可空（共享层无出生需求）。
- 检索：`lessons_tool.py find` 默认合并项目 `docs/lessons/` + 本目录（结果 `scope=shared`；`--no-shared` 只查项目）。
- 维护：`lessons_tool.py lint --shared` / `index --shared`（生成本目录 `INDEX.md`）。
- 升级：重复/高风险条目升级到 `core/templates/` 的 CQ/CR、工具规则（`tools.json`）或测试模板并回填 `promoted_to`；共享库本身也维护 `INDEX.md`。
