# Figma 只读适配器（可选）

使用 `scripts/intake-source.py fetch --tool figma`。仅只读访问 Figma REST API，不写回 Figma、不修改文件/评论/变量。

## 前置

- 环境变量 `FIGMA_TOKEN` 或 `FIGMA_ACCESS_TOKEN`：只读 token（最小权限；不要写入仓库或命令行参数）。
- 可选环境变量 `FIGMA_API_BASE`（默认 `https://api.figma.com`；测试/代理可用）。
- 外部依赖：仅 Python 3.10+ 标准库。

## 用法

```bash
# 拉取文件元数据 + 默认前 12 个 frame 的 PNG 到 staging（out 目录必须为空）
python3 scripts/intake-source.py fetch --tool figma \
  --url "https://www.figma.com/file/<file-key>/<name>" \
  --slug m1 --out /tmp/m1-figma-staging

# 只拉指定 frame（推荐：避免整份设计稿）
python3 scripts/intake-source.py fetch --tool figma \
  --url "https://www.figma.com/file/<file-key>/<name>" \
  --slug m1 --frames "1:2,1:5" --out /tmp/m1-figma-staging
```

## 输出 staging

```text
/tmp/m1-figma-staging/
  manifest.json        # source_url/title/source_version/source_fingerprint/fetched_at/screens/warnings
  prototype/
    README.md          # 草稿：来源、版本、屏幕映射（流程/ACC 待补）
    screens/
      S-01-<name>.png
```

- `manifest.json` 返回 `source_version`（Figma version/lastModified）和 `source_fingerprint`（文件元数据 + 选中 frame 列表的 sha256）。
- `source_fingerprint` 可在接受基线时写入 `docs/spec/inputs/<slug>.json` 对应 `prototype.source_fingerprint`（可选字段），供后续 `intake-source.py refresh --fetch-source` 判断来源是否更新。
- 读取失败/无 token/无权限/未发现 frame：明确报错或 warning；回退产品导出 PNG/PDF/截图，不阻断 intake。

## 边界

- 不自动接受为基线；staging 内容仍需产品/PM 审查确认，再由 `consensus-doc` 写入当前 accepted 基线。
- 只下载所选 frame 的 PNG 和元数据，不抓取评论/私有变量；不在日志中输出 token。
- 如果 Figma API 响应或 frame 层级因平台更新不兼容，先手工导出；适配器失败不影响流程主线。
