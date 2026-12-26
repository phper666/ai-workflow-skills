# WorkBuddy 平台适配（Tier 3 未验证）

WorkBuddy 是腾讯的全场景 AI 工作台（桌面端）；本仓库通过 `scripts/agents-sync` 统一同步：

| 内容 | 路径 | 说明 |
|:--|:--|:--|
| skills 镜像 | `~/.workbuddy/skills` | 已纳入 `agents-sync` MIRRORS；宿主目录存在时 `agents-sync --fix` 建立逐 skill symlink → `~/.agents/skills/<name>` |
| 全局指令（待实测） | `~/.workbuddy/AGENTS.md` | 已纳入 `agents-sync` INSTRUCTION_TARGETS（symlink → `~/.agents/AGENTS.md`）；WorkBuddy 桌面端是否加载该文件**尚未实测**，仅在确认后升级 Tier |
| 项目级指令（确定读取） | `<工作区>/AGENTS.md` | WorkBuddy 读取项目根 `AGENTS.md`（同目录 `CODEBUDDY.md` 存在时优先），团队工作流接入后即生效 |
| 旧版安装参数 | `install.sh --platform workbuddy` | manifest-driven：`skills_dir`/`instructions_file` 取自 `platforms/workbuddy/manifest.yml`；agents-sync 模式下写 canonical 并镜像 |

## 能力与降级

- 能力矩阵见 `platforms/workbuddy/manifest.yml`（未验证项均为 `unknown`，不得在验收报告中记为 PASS）。
- 6 项降级声明（`no_mcp`/`no_hooks`/`no_subagent`/`no_auto_trigger`/`no_tools`/`no_carrier`）同通用要求，见 `adapters/platform/README.md`。
- 当前证据：本机 `agents-sync` 只读报告 `[.workbuddy/skills] skills=170 ok=170`；未跑 live 触发/行为 eval，默认 **Tier 3**。

## 限制

- 桌面端全局 `~/.workbuddy/AGENTS.md` 读取行为未实测；在此之前以项目级 `<工作区>/AGENTS.md` 为准。
- 不依赖 `.agents/` 目录作为规则入口（与 Codex 等不同），不要把团队规则只放在 `.agents/` 下。
