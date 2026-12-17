---
id: L-0026
title: "旧 Electron 6 rename 无锁问题（已废弃）"
summary: "旧版本 Electron 6 的 rename 问题已不适用"
type: pitfall
module: updater
tags: ["windows", "electron"]
keywords: ["rename", "覆盖安装", "Electron 6", "旧版"]
applies_to: ""
not_applicable: ""
status: archived
born_req: m0
born_prd: 2025-01-01-m0-prd.md
promoted_to: []
anchors:
  files: ["src/main/updater.ts"]
  symbols: []
  deps: []
  errors: []
---
# 旧 Electron 6 rename 无锁问题（已废弃）

## 背景
旧版本 Electron 6 的 rename 问题已不适用

## 决策或坑
旧版本 Electron 6 的 rename 问题已不适用

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m0；2025-01-01-m0-prd.md；证据：见实现记录/测试

