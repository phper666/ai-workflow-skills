---
id: L-0020
title: "长列表空态与加载态不要混淆"
summary: "空数据、加载中、加载失败是三种不同 UI 状态；状态机区分 skeleton/empty/error，避免一直转圈"
type: pattern
module: ui
tags: ["ui", "state-machine"]
keywords: ["空态", "加载态", "loading", "empty", "骨架屏", "转圈", "列表", "状态"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: []
anchors:
  files: ["src/ui/list-state.ts"]
  symbols: ["ListState"]
  deps: []
  errors: []
---
# 长列表空态与加载态不要混淆

## 背景
空数据、加载中、加载失败是三种不同 UI 状态；状态机区分 skeleton/empty/error，避免一直转圈

## 决策或坑
空数据、加载中、加载失败是三种不同 UI 状态；状态机区分 skeleton/empty/error，避免一直转圈

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

