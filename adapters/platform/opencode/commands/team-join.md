---
description: 新电脑/新开发切入已接入的团队工作流（写本机路径指针；代码仓可给本机目录或 remote，确认后 clone）
---
用户通过 `/team-join` 触发。参数：`$ARGUMENTS`

按以下步骤执行。**不重跑项目接入流程、不改任何共享文件、不自动 git commit/push。**

1. 若尚未加载 `phper666-teamflow-workflow-setup`，先加载它确认 join 规则；本命令只执行 join 子流程。
2. 从参数解析（自然语言也可）：文档仓目录（默认当前目录）、角色（后端=be / 前端=fe）、代码仓本机目录**或**远程 URL、多业务标识（可选）。
   - 缺角色或代码仓位置时，只问缺的那一项，给可选项；不要猜路径，也不要从历史/目录名/账号猜 remote URL。
   - 文档仓不在当前目录时，把用户给的路径作为 `--repo`。
3. 定位脚本：`~/.agents/skills/phper666-teamflow-workflow-setup/scripts/layout_setup.py`（不存在时用已加载 skill 的目录）。
4. 先不带 `--confirm-clone` 执行：
   ```bash
   python3 <skill>/scripts/layout_setup.py join --repo <文档仓目录> --role <be|fe> --local <本机目录> [--business <业务标识>]
   # 或本机没有代码仓，用户给了 remote：
   python3 <skill>/scripts/layout_setup.py join --repo <文档仓目录> --role <be|fe> --remote <远程 URL> [--local <clone 目标目录>] [--business <业务标识>]
   ```
5. 按 JSON 结果处理：
   - `CLONE_CONFIRMATION_REQUIRED`：把 `clone_target` 与 `remote` 展示给用户，问「确认 clone 到这个目录吗？」；用户确认后原命令加 `--confirm-clone` 重跑（可同时加 `--local <目标目录>` 改 clone 位置）。
   - `ok=true`：一句话说明已写入的本机路径（文档仓 `.workflow/local-repos.json`、代码仓 `.workflow/local-docs.json`）与 `warnings`；提示可以直接按团队流程开发；不要改共享文件、不要提交。
   - `REMOTE_MISMATCH`：展示 `local_remote` 与 `expected_remote`，问用户是否确认这个代码仓/URL 就是对的；确认后加 `--force` 重跑。
   - `NOT_ONBOARDED`：告知文档仓尚未接入，需要先走正常接入（提示「给 <项目> 接入研发工作流」），不要自行 apply。
   - `LOCAL_OR_REMOTE_REQUIRED`：向用户要代码仓本机目录或远程 URL。
   - `LOCAL_NOT_FOUND` / `BUSINESS_REQUIRED` / `UNKNOWN_BUSINESS` / `CLONE_FAILED`：按错误信息向用户要正确目录、业务标识或修 remote 后重跑。
6. 中文简洁汇报，不输出整段 JSON。
