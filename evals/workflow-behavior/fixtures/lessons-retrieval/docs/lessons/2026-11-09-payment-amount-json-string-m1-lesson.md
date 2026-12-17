---
id: L-0009
title: "支付金额 JSON 用字符串/整数分，不用 float"
summary: "支付接口金额字段用字符串或整数分，避免 JSON number float 精度丢失；前后端统一单位"
type: code-pitfall
module: payment
tags: ["api-contract", "money", "validation"]
keywords: ["支付金额", "金额", "小数", "精度", "decimal", "float", "字符串", "支付接口"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: []
anchors:
  files: ["src/payment/dto.ts"]
  symbols: []
  deps: []
  errors: []
---
# 支付金额 JSON 用字符串/整数分，不用 float

## 背景
支付接口金额字段用字符串或整数分，避免 JSON number float 精度丢失；前后端统一单位

## 决策或坑
支付接口金额字段用字符串或整数分，避免 JSON number float 精度丢失；前后端统一单位

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

