---
id: L-0003
title: "订单金额计算只用整数分，禁止 float"
summary: "金额以整数分存储和计算，避免 float 造成精度偏差；展示层再格式化"
type: pitfall
module: order
tags: ["money", "validation", "api-contract"]
keywords: ["订单金额", "金额", "浮点", "精度", "float", "decimal", "分", "元"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: ["CQ-S008"]
anchors:
  files: ["src/order/amount.ts"]
  symbols: ["Amount.fromYuan"]
  deps: []
  errors: []
---
# 订单金额计算只用整数分，禁止 float

## 背景
金额以整数分存储和计算，避免 float 造成精度偏差；展示层再格式化

## 决策或坑
金额以整数分存储和计算，避免 float 造成精度偏差；展示层再格式化

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

