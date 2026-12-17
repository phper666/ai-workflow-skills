---
id: L-0019
title: "权限判断必须用服务端角色，不信前端传参"
summary: "鉴权只信服务端会话角色与资源归属；前端传来的 role/userId 参数不能作为权限依据"
type: pitfall
module: auth
tags: ["auth", "security", "api-contract", "validation"]
keywords: ["权限", "越权", "role", "前端传参", "鉴权", "管理员", "服务端", "admin"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: []
anchors:
  files: ["src/auth/guard.ts"]
  symbols: []
  deps: []
  errors: []
---
# 权限判断必须用服务端角色，不信前端传参

## 背景
鉴权只信服务端会话角色与资源归属；前端传来的 role/userId 参数不能作为权限依据

## 决策或坑
鉴权只信服务端会话角色与资源归属；前端传来的 role/userId 参数不能作为权限依据

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

