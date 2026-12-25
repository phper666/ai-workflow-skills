# adapters/

平台差异适配层，与 `core/` 流程资产分离：

- `adapters/platform/`：agent 平台适配（opencode / dsh-harness / claude-code / cursor / codex）；平台清单在 `platforms/<name>/manifest.yml`。
- `adapters/carrier/`：PM/SCM 载体适配（Jira / TAPD / 飞书任务 / GitHub Issues / Linear / OpenProject）；接口定义见 `carrier/interface.md`。
- `adapters/source/`：Phase 2/3 可选只读需求来源与转换辅助（Figma 内建只读 + 通用 command adapter + 内置 PDF/Word/PPT/图片转换 + 截图 OCR/取色/组件候选）；不写回平台、不阻断核心 intake，见 `source/README.md`。

兼容路径：各 `core/skills/*/adapters` 仍指向 `adapters/carrier/`（若存在）；仓库根不再保留 `phper666-*`、`templates/` 旧 symlink。opencode+slim 的 orchestrator append 直接维护在 `adapters/platform/opencode/orchestrator-append.md`，不再提供 `core/templates/` symlink。
