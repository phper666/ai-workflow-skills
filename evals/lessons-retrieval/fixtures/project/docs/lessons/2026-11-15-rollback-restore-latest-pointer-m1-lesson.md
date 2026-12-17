---
id: L-0015
title: "更新失败回滚后要恢复 latest 指针"
summary: "更新失败回滚只恢复文件不够，还要恢复版本指针/状态文件，否则下次仍认为已更新"
type: pattern
module: updater
tags: ["rollback", "state-machine", "electron"]
keywords: ["回滚", "latest", "指针", "恢复", "状态文件", "失败恢复", "rollback"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: []
anchors:
  files: ["src/main/updater.ts"]
  symbols: ["Updater.rollback"]
  deps: []
  errors: []
---
# 更新失败回滚后要恢复 latest 指针

## 背景
更新失败回滚只恢复文件不够，还要恢复版本指针/状态文件，否则下次仍认为已更新

## 决策或坑
更新失败回滚只恢复文件不够，还要恢复版本指针/状态文件，否则下次仍认为已更新

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

