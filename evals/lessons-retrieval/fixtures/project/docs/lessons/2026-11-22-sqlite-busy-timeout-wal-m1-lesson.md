---
id: L-0022
title: "SQLite 并发写报 SQLITE_BUSY：busy_timeout + WAL"
summary: "SQLite 多进程/连接并发写报 database is locked；设置 busy_timeout、WAL，并缩短事务"
type: code-pitfall
module: platform
tags: ["concurrency", "config", "file-io"]
keywords: ["SQLITE_BUSY", "database is locked", "busy_timeout", "WAL", "数据库锁", "并发写", "SQLite"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: []
anchors:
  files: ["src/db/sqlite.ts"]
  symbols: []
  deps: ["better-sqlite3@11"]
  errors: ["SQLITE_BUSY"]
---
# SQLite 并发写报 SQLITE_BUSY：busy_timeout + WAL

## 背景
SQLite 多进程/连接并发写报 database is locked；设置 busy_timeout、WAL，并缩短事务

## 决策或坑
SQLite 多进程/连接并发写报 database is locked；设置 busy_timeout、WAL，并缩短事务

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

