# 通用只读 Command Adapter 契约（可选）

用于飞书、Confluence、Notion、墨刀、即时设计、蓝湖、Axure 或其他平台：由一个**外部只读命令**把来源导出/读取到 staging 目录，并返回 JSON 清单。核心流程不内置这些平台连接器，避免运行时依赖。

## 调用方式

```bash
python3 scripts/intake-source.py fetch \
  --tool feishu \
  --url "<PRD 或原型来源链接>" \
  --slug m1 \
  --out /tmp/m1-source-staging \
  --adapter-command "python3 /path/to/readonly-adapter.py"
```

或刷新基线差异：

```bash
python3 scripts/intake-source.py refresh --repo . --slug m1 \
  --adapter-command "python3 /path/to/readonly-adapter.py"
```

## 请求（stdin JSON）

```json
{
  "schema": 1,
  "action": "fetch",
  "tool": "feishu",
  "source_url": "https://...",
  "out_dir": "/tmp/m1-source-staging",
  "slug": "m1"
}
```

## 响应（stdout JSON）

成功（exit 0）：

```json
{
  "ok": true,
  "tool": "feishu",
  "source_url": "https://...",
  "title": "订单取消 PRD",
  "source_version": "v1.2",
  "source_fingerprint": "sha256-or-platform-version",
  "fetched_at": "2026-12-25T12:00:00Z",
  "prd_file": "prd.md",
  "prototype_dir": "prototype",
  "screens": [
    {
      "id": "S-01",
      "name": "订单取消弹窗",
      "file": "screens/S-01-cancel.png",
      "flows": ["取消订单"],
      "acceptance": ["ACC-m1-01"]
    }
  ],
  "warnings": []
}
```

失败：非 0 退出，或 stdout 返回 `{"ok": false, "error": "..."}`；stderr 可放诊断信息（禁止 token）。

## 契约规则

- 只读：不得修改来源平台；不得拉取/写入凭据到仓库。
- 所有输出文件必须写在 `out_dir` 内（相对路径，禁止 `..` 与绝对路径）；`intake-source.py` 会校验。
- `prd_file` 与 `prototype_dir` 至少一个存在；`prd_file` 是规范化 PRD Markdown；`prototype_dir` 至少包含 `README.md`（屏幕映射可沿用 `prototype-readme-template.md`）。
- `screens[].file` 为相对 `prototype_dir` 的路径，且文件存在。
- `source_fingerprint` 应是来源内容/版本/选中页面的稳定摘要（例如平台 version + 页面/frame id 列表的 sha256）；不要包含每次拉取时间，否则无法判断变化。
- `source_version` / `source_fingerprint` 可在接受基线时写入 `docs/spec/inputs/<slug>.json`；没有它们时 `refresh --adapter-command` 只能报告未知，不猜测变化。
- 不在 stdout/日志输出 token；token 通过环境变量传入。
- 无 adapter/无权限/失败时：回退到导出文件/截图或只记来源链接 + 当前基线哈希，不阻断流程。
