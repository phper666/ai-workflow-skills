---
id: L-0013
title: "overlay 原子替换必须同盘 rename"
summary: "同盘 rename 才原子；跨盘会 EXDEV 降级为复制+替换，需处理半成品与回滚"
type: decision
module: updater
tags: ["file-io", "electron", "windows"]
keywords: ["原子替换", "rename", "跨盘", "EXDEV", "overlay", "复制", "原子"]
applies_to: "electron"
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: []
anchors:
  files: ["src/main/updater.ts"]
  symbols: ["Updater.atomicSwap"]
  deps: []
  errors: ["EXDEV"]
---
# overlay 原子替换必须同盘 rename

## 背景
同盘 rename 才原子；跨盘会 EXDEV 降级为复制+替换，需处理半成品与回滚

## 决策或坑
同盘 rename 才原子；跨盘会 EXDEV 降级为复制+替换，需处理半成品与回滚

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：electron；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

