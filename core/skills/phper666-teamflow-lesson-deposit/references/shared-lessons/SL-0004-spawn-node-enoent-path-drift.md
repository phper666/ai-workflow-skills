---
id: SL-0004
title: "多 spawn 通道 node 路径解析漂移 + spawn error 未监听导致打包版弹框"
summary: "打包版 Electron 中多个 spawn 通道各自解析 node/硬编码 node 会漂移并报 ENOENT；解析收敛到单一函数、禁用裸 node 字面量，并给所有 spawn 挂 error 监听"
type: code-pitfall
module: platform
tags: ["error-handling", "config", "electron", "integration"]
keywords: ["spawn", "ENOENT", "node 路径", "PATH", "多通道", "打包", "electron", "uncaughtException", "spawn error"]
applies_to: "Electron/Node 打包分发环境（PATH 非开发机 PATH）"
not_applicable: "纯浏览器应用或保证 PATH 一致的简单脚本"
status: active
scope: shared
born_req: ""
born_prd: ""
promoted_to: []
anchors:
  files: []
  symbols: ["resolveNodePath"]
  deps: ["electron"]
  errors: ["ENOENT"]
---
# 多通道 spawn node 路径漂移

## 背景
打包版应用中不同代码路径各自解析 node（或硬编码 `"node"`）：开发机能找到，打包后 PATH 不同导致 spawn `ENOENT`；未监听 spawn error 事件时冒泡成主进程 uncaughtException 弹框。

## 决策或坑
- node 路径解析收敛到单一函数（如 `resolveNodePath()`），所有 spawn node 通道必须接入。
- 禁止裸 `"node"` 字面量；不同通道（运行时、ACP、npx skills、升级器）统一走解析器。
- 每个 `spawn()` 必须挂 `error` 监听，转成可解释错误，不让主进程崩溃。

## 影响
用户看到「应用坏了」弹框；问题在开发环境不复现，排查成本高。

## 适用范围
适用：Electron/Node 打包分发、PATH 与开发机不一致的环境。
不适用：纯浏览器或简单脚本。

## 来源
来自 dsh-hull-desktop 项目经验（去项目化）。
