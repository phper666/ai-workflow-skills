---
id: SL-0001
title: "Electron preload 挂载点是 webPreferences.preload/session.setPreloads，不是 loadURL 选项"
summary: "Electron loadURL 的 LoadURLOptions 没有 preload 字段；零注入/按目标动态挂载应用 BrowserWindow webPreferences.preload 或 session.setPreloads，并核对 electron 类型定义版本"
type: code-pitfall
module: platform
tags: ["electron", "integration", "config"]
keywords: ["electron", "preload", "LoadURLOptions", "webPreferences", "session.setPreloads", "零注入", "挂载点", "loadURL"]
applies_to: "electron>=20"
not_applicable: "浏览器/非 Electron 宿主"
status: active
scope: shared
born_req: ""
born_prd: ""
promoted_to: []
anchors:
  files: []
  symbols: ["session.setPreloads"]
  deps: ["electron"]
  errors: []
---
# Electron preload 挂载点不是 loadURL 选项

## 背景
设计假设 `loadURL(url, { preload })` 可传 preload，但 electron 的 `LoadURLOptions` 没有这个字段；实现期才在 `node_modules/electron/electron.d.ts` 发现。

## 决策或坑
- preload 挂载点：`BrowserWindow` 构造的 `webPreferences.preload`（窗口级、创建后不可变）或 `session.setPreloads(preloads)`（session 级、可动态改）。
- `loadURL` 只控制页面加载目标，不承载 preload。
- 设计涉及 Electron API 时先核对当前依赖版本的类型定义/官方文档，不凭记忆写选项。

## 影响
按错误 API 设计会导致零注入方案落地失败，返工整条 preload 加载链路。

## 适用范围
适用：Electron 桌面壳、按加载目标动态注入 preload 的场景。
不适用：纯浏览器页面或非 Electron 宿主。

## 来源
来自 dsh-hull-desktop 项目经验（去项目化）；设计/实现期 API 类型定义核对证据。
