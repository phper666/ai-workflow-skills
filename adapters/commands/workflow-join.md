---
description: 加入团队研发流程（绑定代码仓、写本机路径指针并补 docs/development 开发规范与 AGENTS 文档指针，不重跑接入；缺信息逐项询问；代码仓可给本机目录或 remote，确认后 clone）
---
用户通过 `/workflow-join` 命令或自然语言「加入团队研发流程 / 加入 xxx 项目」触发（作用：加入团队研发流程——把本机代码仓绑定到已接入的文档仓，写入本机路径指针，并在代码仓 `docs/development/` 补 Phase 0.9 开发规范与 `AGENTS.md` 文档仓指针；本机没有代码仓时可确认后 clone 再绑定）。参数：`$ARGUMENTS`

按以下步骤执行。**不重跑项目接入流程、不自动 git commit/push；共享文件仅在代码仓尚未登记 remote 时补写 remote。**

1. 若尚未加载 `phper666-teamflow-workflow-setup`，先加载它确认 join 规则；本命令只执行 join 子流程。
2. 解析参数（自然语言也可，例如「加入 xxx 项目」「后端」「/path/to/repo」「https://...」）：
   - **文档仓目录**：默认当前目录。若当前目录不是已接入文档仓（没有 `workflow.config.json` 或 `docs/spec/团队配置.md`），问用户「文档仓在哪个目录？」并给选项「当前目录 —— 如果就是这里」「其他目录 —— 用户输入路径」，不要猜。
   - **项目/业务**：若用户说了项目名（如「加入 xxx 项目」），在文档仓 `workflow.config.json` 的 `businesses`（`name` / `display_name` / `aliases`）匹配：
     - 唯一命中 → 用 `--business <命中 key>`；
     - 匹配不到或多个候选 → 提问「是哪个业务/项目？」列出候选（label 用 `中文名 —— 说明`），或让用户输入；
     - 文档仓未配置 `businesses` 或只有 1 个业务 → 不需要 `--business`，项目名仅作称呼，直接按默认业务继续。
   - **角色**：参数没写后端/前端时，必须问用户：「你负责哪一侧？」选项：`后端 —— 只接后端代码仓`、`前端 —— 只接前端代码仓`（用户明确说前后端都接时，依次对 be、fe 各跑一次 join，不再重复问角色）。不要猜。
   - **代码仓位置**：参数里没有本机目录也没有 remote URL 时，必须问用户：「代码仓本机目录或远程 URL？」选项：`本机已有目录 —— 用户输入代码仓路径`、`远程仓库 —— 用户输入 remote URL，确认后 clone`。**不得猜路径，不得从 git 历史/旧配置/目录名/账号猜测或拼接 remote URL；也不要直接拿文档仓登记的 remote 替用户决定 clone**（用户明确给出 remote 才算给出）。
3. 提问要求：用平台的提问工具；选项 label 用「中文含义 —— 一句话作用/结果」；每题最多 4 项，其余候选写进题干；只问缺的那一项，用户已给的不要重复问；用户拒绝提供某侧信息则说明该侧无法 join（可 N/A 跳过），不编造。
4. 定位脚本：`~/.agents/skills/phper666-teamflow-workflow-setup/scripts/layout_setup.py`（不存在时用已加载 skill 的目录）。
5. 先不带 `--confirm-clone` 执行：
   ```bash
   python3 <skill>/scripts/layout_setup.py join --repo <文档仓目录> --role <be|fe> --local <本机目录> [--business <业务标识>]
   # 或本机没有代码仓，用户给了 remote：
   python3 <skill>/scripts/layout_setup.py join --repo <文档仓目录> --role <be|fe> --remote <远程 URL> [--local <clone 目标目录>] [--business <业务标识>]
   ```
6. 按 JSON 结果处理：
   - `CLONE_CONFIRMATION_REQUIRED`：把 `clone_target` 与 `remote` 展示给用户，问「确认 clone 到这个目录吗？」（选项：`确认 clone —— 拉取代码仓到该目录`、`换个目录 —— 用户输入其他 clone 目标`、`取消 —— 不 clone 不写入`）；用户确认后原命令加 `--confirm-clone` 重跑（换目录加 `--local <目标目录>`）。
   - `ok=true`：确认开发规范已生成（`dev_convention` 指向代码仓 `docs/development/`）与 `AGENTS.md` 文档指针已写入；若 `changed` 含 `seed-dev-convention`（本次新建），读取该文件并参考代码仓构建文件（如 `pom.xml`/`build.gradle`/`package.json`）把技术栈、构建/测试/lint 命令等占位补全（保留 provenance，已有定制不覆盖，不确定的命令写「待确认」并问用户）；若 `shared_config_updated` 非空，说明已补写共享配置中的代码仓 remote（未 commit），请用户确认是否提交；汇报本机指针路径、`dev_convention` 与 `warnings`。
   - `REMOTE_MISMATCH`：展示 `local_remote` 与 `expected_remote`，问用户是否确认这个代码仓/URL 就是对的；确认后加 `--force` 重跑。
   - `NOT_ONBOARDED`：告知文档仓尚未接入，需要先走正常接入（提示「给 <项目> 接入研发工作流」），不要自行 apply。
   - `LOCAL_OR_REMOTE_REQUIRED`：向用户要代码仓本机目录或远程 URL。
   - `LOCAL_NOT_FOUND` / `BUSINESS_REQUIRED` / `UNKNOWN_BUSINESS` / `CLONE_FAILED`：按错误信息向用户要正确目录、业务标识或修 remote 后重跑。
   - **幂等/边界自动判断**：同一 `--local`/同一 `--remote` 重跑是幂等的（`changed=[]` 无需重复操作）；`--remote` 的默认 clone 目标已存在且是 git 仓时脚本自动复用不重复 clone；只有 `CLONE_CONFIRMATION_REQUIRED`（首次 clone 前）与 `REMOTE_MISMATCH`（需用户确认后 `--force`）必须问用户；成功输出的 `local` 路径记下来，后续重跑优先传 `--local <该路径>`。
7. 中文简洁汇报，不输出整段 JSON。
