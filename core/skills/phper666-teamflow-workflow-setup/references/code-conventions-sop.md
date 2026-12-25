# Phase 0.9：代码仓开发规范落地 SOP

> 由 `phper666-teamflow-workflow-setup` Phase 0.9 按需加载；接入/初始化时对每个 BE/FE 代码仓执行一次，**不是每个需求重复**。

## 本地仓路径确认（本地优先；远程 URL 需确认后 clone）

布局模式（Phase 0.8）：A 独立文档仓 + BE/FE 代码仓；B 文档放 BE 代码仓 + FE 独立仓；C 单项目仓（同仓）；用 `layout_setup.py` 统一执行（含 clone/路径写入/seed/AGENTS 指针）。

优先级：
1. `docs/spec/团队配置.md` 的 `## 代码仓本地路径` 中对应 `be/fe.local_path`（支持 `~`、`${ENV_VAR}` / `$ENV_VAR` 与相对 docs 仓根路径）。
2. `workflow.config.json` 的 `code_repos` 登记值（仅本机可访问目录才用）。
3. 只有远程 URL → `layout_setup.py plan` 展示 clone 目标并**询问用户确认**；确认后 `apply --confirm --confirm-clone` clone（默认同级目录或 `--be-local/--fe-local` 指定）并写 `local_path` 继续 Phase 0.9；拒绝用 `--skip-clone` 登记 remote metadata + 风险继续。
4. 缺失/不可访问且无远程 URL → 问用户本地 checkout 路径。

> 文档仓必须本地 checkout（不能只给 URL）；不自动 push/commit；不自动 sudo。

**团队配置字段（`docs/spec/团队配置.md` 新增/保留）**：

```yaml
## 代码仓本地路径
- be: { local_path: "${BE_REPO_PATH}", remote: "<可选 remote URL>" }
- fe: { local_path: "${FE_REPO_PATH}", remote: "<可选 remote URL>" }
```

- `local_path` 可为本机绝对路径、相对 docs 仓根路径或 `${ENV}` 占位；共享文档仓推荐环境变量/相对路径，避免提交个人机器绝对路径。
- 无该侧/未检出留空或省略；同仓两侧填同一路径。
- 初始化确认路径后可回填空字段，不覆盖已有非空/用户自定义值。
- `remote` 仅作仓库身份/后续 clone 线索；未 clone 不伪造 local_path。
- 布局脚本额外写 `## 文档仓布局`（mode/project/docs_root/docs_repo_remote）；代码仓（A 的 BE/FE、B 的 FE）`AGENTS.md` 写 `team-workflow-docs-pointer` 段指向文档仓。

## 按当前机器实际可用性处理

- 只检出/存在一侧仓（如前端机器无后端仓）时，另一侧缺失或目录不存在直接标 N/A 跳过，不报错、不阻断、不要求同机双仓。
- **同仓**（BE+FE 或代码+docs 同一仓）：同一个本地目录 → 在 `docs/development/` 同时/分别落适用侧的 `backend-development-conventions.md`、`frontend-development-conventions.md`，仓根 `AGENTS.md` 同时链接适用的一份或两份；只存在一侧则只落该侧，另一侧标 N/A。
- **分仓**：分别确认 BE、FE 本地目录 → 各仓只落对应规范并只建对应链接；不存在的一侧标 N/A。
- **仅远程 URL 且用户拒绝 clone/未 clone/无法提供本地路径**：记录“开发规范未建（缺本地路径/未 clone）”风险并继续，不阻断；保留 remote URL metadata，后续可 `layout_setup.py` 重新确认 clone 或手填本地路径重跑 Phase 0.9；不凭空写远程仓。

## 每仓落地

1. 从 `core/templates/后端开发规范模板.md` / `core/templates/前端开发规范模板.md` 用 `python3 <skill>/scripts/template_sync.py seed --template backend-development-conventions|frontend-development-conventions --dest <仓>/docs/development/<backend|frontend>-development-conventions.md --confirm` 复制到 `docs/development/`（写 provenance；已有不覆盖），按实际填技术栈/构建测试 lint/PR CI review 命令/目录边界/安全 DoD/已知坑，并附“代码质量/审查清单”链接（指向本仓 `docs/quality/` 或可访问 docs 仓路径；多仓用可访问相对路径/链接，不写死个人绝对路径）；已有增量更新不覆盖定制。后续用 `template_sync.py check --repo <仓>` 检查源模板漂移（`update --confirm` 只更新未改动副本，不覆盖定制；旧无 provenance 文件先 `adopt --repo <仓>` 预览、`--confirm` 迁入受管，保留定制正文）。
2. 仓根 `AGENTS.md` 增/改链接指向已落地的开发规范文件（不覆盖已有其它链接/约定），无则建最小导航；模式 A/B 拆分代码仓同时写 `team-workflow-docs-pointer` 文档仓指针（`layout_setup.py apply` 自动完成）。
3. 规范留代码仓，**不复制进共享 docs 仓**，通用质量规范仍放 `docs/quality/`。
4. 后续由 `phper666-teamflow-tech-design` §3.8 引用核对、`phper666-teamflow-implement-discipline` 读取执行；变化回 Phase 0.9 更新。
5. 可选：方案 A 将确认后的**仓库标识/相对信息**回填 `workflow.config.json` 的 `code_repos`（不要提交机器相关本地绝对路径）。
