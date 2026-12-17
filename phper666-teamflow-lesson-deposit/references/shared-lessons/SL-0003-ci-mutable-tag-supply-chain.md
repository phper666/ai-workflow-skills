---
id: SL-0003
title: "发布流水线禁止依赖 mutable tag（供应链风险）"
summary: "GitHub Actions 等 CI 引用可变 tag 时，tag 被移动会悄悄换掉构建内容；发布/构建应固定 commit SHA 或不可变 release 版本，并记录可追溯证据"
type: pitfall
module: platform
tags: ["security", "integration", "config"]
keywords: ["GitHub Actions", "mutable tag", "供应链", "supply chain", "pin commit", "固定 SHA", "发布", "CI"]
applies_to: "GitHub Actions 及支持 tag 引用的 CI/CD"
not_applicable: "仅在本地运行、不依赖远程 action/镜像 tag 的脚本"
status: active
scope: shared
born_req: ""
born_prd: ""
promoted_to: []
anchors:
  files: []
  symbols: []
  deps: []
  errors: []
---
# 发布流水线禁止依赖 mutable tag

## 背景
CI 使用第三方 action/镜像的 mutable tag（如 `@v4`）时，上游移动 tag 会改变下一次构建实际执行的内容，存在供应链风险且无法复现。

## 决策或坑
- 构建/发布流水线对第三方 action、容器镜像、工具版本使用 commit SHA 或不可变版本，并记录来源。
- 升级依赖走显式变更 + 审计，不依赖 tag 自动漂移。

## 影响
同一 commit 两次构建产物不一致，最坏情况引入未审查代码；发布审计无法定位实际执行版本。

## 适用范围
适用：GitHub Actions 及其他基于可变 tag 的 CI/CD。
不适用：完全本地、无远程第三方引用的脚本。

## 来源
来自 dsh-hull-desktop 项目经验（去项目化）。
