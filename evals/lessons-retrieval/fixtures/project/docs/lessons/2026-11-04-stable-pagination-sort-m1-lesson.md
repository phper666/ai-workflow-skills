---
id: L-0004
title: "订单列表分页必须使用稳定排序（created_at,id）"
summary: "仅按 created_at 排序翻页会重复数据或漏数据；排序键必须追加唯一 id 形成稳定 keyset/offset"
type: code-pitfall
module: order
tags: ["api-contract", "performance"]
keywords: ["订单分页", "分页", "翻页", "重复数据", "漏数据", "稳定排序", "offset", "keyset", "page"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: []
anchors:
  files: ["src/order/repository.ts"]
  symbols: ["OrderRepository.list"]
  deps: []
  errors: []
---
# 订单列表分页必须使用稳定排序（created_at,id）

## 背景
仅按 created_at 排序翻页会重复数据或漏数据；排序键必须追加唯一 id 形成稳定 keyset/offset

## 决策或坑
仅按 created_at 排序翻页会重复数据或漏数据；排序键必须追加唯一 id 形成稳定 keyset/offset

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

