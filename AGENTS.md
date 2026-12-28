# ai-workflow-skills — 仓库导航（给 AI 代理）

本仓库是 **15 个 phper666-\* skills 的源码与分发仓库**（团队 AI 研发工作流 + git 工具规范）：
consensus-doc / consensus-scan / story-to-contract / tech-design / implement-discipline / change-propagation / lesson-deposit / workflow-setup / project-overview / bugfix / git-commit / git-worktree / git-rollback / git-pr / git-resolve-conflicts

## 当用户要求「安装 / 接入 / 弄到我的 agent 里」时

执行：`bash install.sh`

脚本自动完成：克隆（若已在仓库内则跳过，直接使用当前目录）→ 链接 15 个 skill 到 canonical `~/.agents/skills/`（无 agents-sync 时按平台 manifest 目录或 `SKILLS_DIR`）→ 把 `core/templates/AGENTS.global.md` 的 `team-workflow` 导航段幂等写入全局 `~/.agents/AGENTS.md`（无标记追加，有标记替换）→ 冲突检测（`scripts/detect-git-conflicts.sh` 扫描 git 同类 skill）→ 仓库内置 `scripts/agents-sync --fix` 镜像各平台（含 Pi `~/.pi/agent/AGENTS.md`；`AGENTS_SYNC_BIN=none` 可禁用回退 legacy）。

安装后在**目标业务项目**里对 AI 说「给这个项目接入研发工作流」（运行 `phper666-teamflow-workflow-setup`）；首次使用可让 AI 按 `docs/快速上手.md` 带跑。

## 其他

- 本项目文件是 skill 源码，**不要**把仓库本身当作普通应用项目去改业务代码
- 修改 skill 后提交回本仓库即可（平台侧只是符号链接，pull 即同步）
- 配套文档在 `docs/`（落地手册 / skill 规格 / 角色使用手册 / 流程可视化 HTML）
- 本仓库自身不依赖外部 skills
