---
id: L-0023
title: "时间戳统一 UTC 存储，展示层按 locale 转换"
summary: "数据库与接口统一 UTC ISO8601/毫秒时间戳，前端按 locale 展示；禁止存本地时间字符串"
type: pitfall
module: platform
tags: ["api-contract", "config", "validation"]
keywords: ["时区", "UTC", "时间戳", "timezone", "ISO8601", "locale", "本地时间"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: []
anchors:
  files: ["src/platform/time.ts"]
  symbols: []
  deps: []
  errors: []
---
# 时间戳统一 UTC 存储，展示层按 locale 转换

## 背景
数据库与接口统一 UTC ISO8601/毫秒时间戳，前端按 locale 展示；禁止存本地时间字符串

## 决策或坑
数据库与接口统一 UTC ISO8601/毫秒时间戳，前端按 locale 展示；禁止存本地时间字符串

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

