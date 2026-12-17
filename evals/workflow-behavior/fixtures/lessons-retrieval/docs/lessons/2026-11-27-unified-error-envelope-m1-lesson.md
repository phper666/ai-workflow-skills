---
id: L-0027
title: "HTTP 错误码统一 envelope"
summary: "接口错误响应统一 {code,message,details} envelope，错误码表集中管理，避免各接口自定义结构"
type: decision
module: platform
tags: ["api-contract", "error-handling"]
keywords: ["错误码", "envelope", "统一响应", "错误格式", "error code"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: ["CQ-S003", "CR-007"]
anchors:
  files: []
  symbols: []
  deps: []
  errors: []
---
# HTTP 错误码统一 envelope

## 背景
接口错误响应统一 {code,message,details} envelope，错误码表集中管理，避免各接口自定义结构

## 决策或坑
接口错误响应统一 {code,message,details} envelope，错误码表集中管理，避免各接口自定义结构

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

