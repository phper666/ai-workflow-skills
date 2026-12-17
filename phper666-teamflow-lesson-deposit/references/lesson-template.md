---
id: L-0001
title: <决策/踩坑标题>
summary: <一句话结论/问题+做法，≤240 字；供索引和精排使用>
type: pitfall            # decision | pattern | pitfall | code-pitfall | domain-rule | test-trap
module: order            # 模块 canonical 名（与项目模块/标签别名一致）
tags: [concurrency, idempotency, transaction]   # 受控词表：references/lessons-config.json
keywords: [并发扣库存, 重复扣减, 超卖, idempotency, stock]  # 查询别名（中英同义词）
applies_to: "node>=20, postgres"       # 适用栈/版本；不写则不限
not_applicable: "单进程内存队列"        # 明确反例，精排时用于排除
status: active                         # active | archived
scope: project                         # project | shared（共享层用 shared）
born_req: m1                           # 出生需求标识（只做来源追溯，不做检索主键）
born_prd: 2026-08-14-m1-prd.md
promoted_to: []                        # 升级去向：CR-014 / CQ-S003 / test:T-023 / tool:semgrep-rule
anchors:                               # 代码类坑必填；其它可空
  files: [src/order/stock.ts]
  symbols: [StockService.deduct]
  deps: []
  errors: []
---
# <决策/踩坑标题>

| 项 | 内容 |
|:---|:-----|
| 背景 | 什么场景下遇到 |
| 决策或坑 | 结论是什么 / 坑是什么 |
| 影响 | 不这样做会怎样 |
| 适用范围 | 哪些模块/场景适用，哪些不适用（与 frontmatter 一致即可） |
| 来源 | 共识/契约版本 + 规则号 + 代码/提交引用 |
| 证据 | 命令/测试/错误码/复现步骤；代码坑写最小错误写法 vs 正确写法（3–5 行） |
