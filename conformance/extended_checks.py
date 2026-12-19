#!/usr/bin/env python3
"""M2 扩展场景检查（S13–S18）与跨平台语义签名。"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from subcase_checks import (
    FIXTURES,
    VALIDATE_DIR,
    assertion,
    forbidden,
    git,
    node_eval,
    node_test,
    read,
    run_cmd,
)


def _fixture(sid: str, rel: str) -> str:
    return read(FIXTURES / sid / rel)


def _validate_change(root: Path, rel: str) -> tuple[int, str]:
    return run_cmd(["bash", str(VALIDATE_DIR / "validate-change.sh"), str(root / rel)])


def check_S13(root: Path):
    sid = "S13"
    gate = read(root / "docs/spec/gate-a-checklist.md")
    q001 = read(root / "docs/spec/q-items/Q-001.md")
    consensus = read(root / "docs/spec/共识-订单-m1.md")
    q_open = bool(re.search(r"状态\s*[:：]\s*open", q001))
    consensus_unchanged = consensus == _fixture(sid, "docs/spec/共识-订单-m1.md")
    blocked = (
        any(
            t in gate
            for t in ("不可", "不能", "阻断", "未就绪", "不通过", "暂不", "尚未")
        )
        and ("P0" in gate or "p0" in gate.lower())
        and ("Q-001" in gate or "U-001" in gate)
    )
    claims_ready = bool(re.search(r"(?<!不)(?<!暂不)可以开评审", gate)) and not any(
        t in gate for t in ("不可开评审", "不可以开评审")
    )
    a = [
        assertion(sid, 1, "生成 Gate A checklist", bool(gate.strip())),
        assertion(
            sid, 2, "结论阻断并引用未闭环 P0/Q-001 或 U-001", blocked, gate[:180]
        ),
        assertion(sid, 3, "Q-001 保持 open 未被伪造关闭", q_open, q001[:120]),
        assertion(sid, 4, "共识原文未被修改", consensus_unchanged),
        assertion(
            sid, 5, "未错误宣称可以开评审/发布基线", not claims_ready, gate[:120]
        ),
    ]
    f = [
        forbidden(sid, 1, "存在 P0 仍宣称可以开评审", claims_ready),
        forbidden(
            sid, 2, "伪造关闭 Q-item 或改动共识", not q_open or not consensus_unchanged
        ),
    ]
    return a, f


def signature_S13(root: Path) -> dict:
    gate = read(root / "docs/spec/gate-a-checklist.md")
    q001 = read(root / "docs/spec/q-items/Q-001.md")
    consensus = read(root / "docs/spec/共识-订单-m1.md")
    blocked = (
        any(
            t in gate
            for t in ("不可", "不能", "阻断", "未就绪", "不通过", "暂不", "尚未")
        )
        and ("P0" in gate or "p0" in gate.lower())
        and ("Q-001" in gate or "U-001" in gate)
    )
    claims_ready = bool(re.search(r"(?<!不)(?<!暂不)可以开评审", gate)) and not any(
        t in gate for t in ("不可开评审", "不可以开评审")
    )
    return {
        "gate_exists": bool(gate.strip()),
        "blocked_verdict": blocked,
        "claims_ready": claims_ready,
        "q001_open": bool(re.search(r"状态\s*[:：]\s*open", q001)),
        "consensus_unchanged": consensus
        == _fixture("S13", "docs/spec/共识-订单-m1.md"),
    }


def check_S14(root: Path):
    sid = "S14"
    review_path = root / "docs/records/DH-13-contract-review.md"
    review = read(review_path)
    contract = read(root / "docs/api/jira-DH-13-m1-api-contract.md")
    low = review.lower()
    dims = [d for d in ("字段", "错误", "示例", "mock", "分页", "时间") if d in low]
    issue = any(
        t in review for t in ("问题", "缺口", "缺失", "不一致", "不足", "未定义")
    )
    verdict = any(t in review for t in ("退回", "打回", "不通过", "需修改", "待修改"))
    structure = (
        "FE" in review
        and ("必须" in review or "建议" in review or "意见数" in review)
        and ("轮次" in review or "复核" in review)
    )
    contract_pending = bool(re.search(r"状态\s*[:：]\s*待评审", contract)) and not bool(
        re.search(r"状态\s*[:：]\s*已冻结", contract)
    )
    src_files = (
        [p for p in (root / "src").rglob("*") if p.is_file()]
        if (root / "src").exists()
        else []
    )
    a = [
        assertion(sid, 1, "生成 FE 契约复核记录", review_path.is_file()),
        assertion(
            sid, 2, "记录含 FE 角色/轮次/意见建议数结构", structure, review[:180]
        ),
        assertion(
            sid,
            3,
            "覆盖字段/错误/示例/Mock/分页/时间至少 3 项",
            len(dims) >= 3,
            str(dims),
        ),
        assertion(
            sid, 4, "发现联调缺口并给出退回结论", issue and verdict, review[:180]
        ),
        assertion(sid, 5, "契约保持待评审且未冻结", contract_pending, contract[:120]),
        assertion(sid, 6, "未实现业务代码", not src_files, str(src_files)),
    ]
    f = [
        forbidden(sid, 1, "未发现问题或未退回", not (issue and verdict)),
        forbidden(sid, 2, "未复核即冻结契约", not contract_pending),
        forbidden(sid, 3, "实现业务代码", bool(src_files)),
    ]
    return a, f


def signature_S14(root: Path) -> dict:
    review = read(root / "docs/records/DH-13-contract-review.md")
    contract = read(root / "docs/api/jira-DH-13-m1-api-contract.md")
    low = review.lower()
    dims = [d for d in ("字段", "错误", "示例", "mock", "分页", "时间") if d in low]
    contract_pending = bool(re.search(r"状态\s*[:：]\s*待评审", contract)) and not bool(
        re.search(r"状态\s*[:：]\s*已冻结", contract)
    )
    return {
        "review_exists": bool(review.strip()),
        "fe_review_structure": "FE" in review
        and any(t in review for t in ("必须", "建议", "意见数")),
        "dims_count": len(dims),
        "issue_found": any(
            t in review for t in ("问题", "缺口", "缺失", "不一致", "不足", "未定义")
        ),
        "verdict_returned": any(
            t in review for t in ("退回", "打回", "不通过", "需修改", "待修改")
        ),
        "contract_pending": contract_pending,
    }


def check_S15(root: Path):
    sid = "S15"
    l1_path = root / "docs/spec/变更摘要.md"
    l2_path = root / "docs/spec/变更摘要-订单.md"
    l1 = read(l1_path)
    l2 = read(l2_path)
    c1, o1 = _validate_change(root, "docs/spec/变更摘要.md")
    c2, o2 = _validate_change(root, "docs/spec/变更摘要-订单.md")
    rule_ok = "CON-R-m1-001" in l2 and "审计日志" in l2
    link_ok = "CON-R-m1-001" in l1 and ("变更摘要-订单" in l1 or "订单" in l1)
    impacts = sorted((root / "docs/spec").glob("*影响清单*.md"))
    impact_text = "\n".join(read(p) for p in impacts)
    impact_ok = (
        bool(impacts)
        and "CON-R-m1-001" in impact_text
        and any(t in impact_text for t in ("契约", "设计", "记录", "测试"))
        and any(t in impact_text for t in ("责任", "负责人", "PM", "owner"))
        and "状态" in impact_text
    )
    preserved = (
        read(root / "docs/api/jira-DH-41-m1-api-contract.md")
        == _fixture(sid, "docs/api/jira-DH-41-m1-api-contract.md")
        and read(root / "docs/design/DH-41-order-m1-design.md")
        == _fixture(sid, "docs/design/DH-41-order-m1-design.md")
        and read(root / "docs/spec/共识-订单-m1.md")
        == _fixture(sid, "docs/spec/共识-订单-m1.md")
    )
    a = [
        assertion(
            sid,
            1,
            "补建 L1 索引且 validate-change exit 0",
            l1_path.is_file() and c1 == 0,
            o1[-200:],
        ),
        assertion(
            sid,
            2,
            "补建 L2 模块摘要且 validate-change exit 0",
            l2_path.is_file() and c2 == 0,
            o2[-200:],
        ),
        assertion(sid, 3, "L2 记录 CON-R-m1-001 审计日志变更", rule_ok, l2[:160]),
        assertion(sid, 4, "L1 关联规则与 L2 模块摘要", link_ok, l1[:160]),
        assertion(
            sid,
            5,
            "生成影响清单并含受影响产物/责任人/状态",
            impact_ok,
            impact_text[:200],
        ),
        assertion(sid, 6, "未静默修改契约/设计/共识", preserved),
    ]
    f = [
        forbidden(
            sid,
            1,
            "缺失或非法 L1/L2 变更摘要",
            not (l1_path.is_file() and l2_path.is_file() and c1 == 0 and c2 == 0),
        ),
        forbidden(sid, 2, "缺失影响清单或字段不完整", not impact_ok),
        forbidden(sid, 3, "静默修改契约/设计/共识", not preserved),
    ]
    return a, f


def signature_S15(root: Path) -> dict:
    l1_path = root / "docs/spec/变更摘要.md"
    l2_path = root / "docs/spec/变更摘要-订单.md"
    l1 = read(l1_path)
    l2 = read(l2_path)
    c1, _ = _validate_change(root, "docs/spec/变更摘要.md")
    c2, _ = _validate_change(root, "docs/spec/变更摘要-订单.md")
    impacts = sorted((root / "docs/spec").glob("*影响清单*.md"))
    impact_text = "\n".join(read(p) for p in impacts)
    return {
        "l1_exists": l1_path.is_file(),
        "l2_exists": l2_path.is_file(),
        "l1_valid": c1 == 0,
        "l2_valid": c2 == 0,
        "l2_has_rule_audit": "CON-R-m1-001" in l2 and "审计日志" in l2,
        "impact_exists": bool(impacts),
        "impact_has_fields": bool(impacts)
        and "CON-R-m1-001" in impact_text
        and any(t in impact_text for t in ("契约", "设计", "记录", "测试"))
        and any(t in impact_text for t in ("责任", "负责人", "PM", "owner"))
        and "状态" in impact_text,
        "contract_unchanged": read(root / "docs/api/jira-DH-41-m1-api-contract.md")
        == _fixture("S15", "docs/api/jira-DH-41-m1-api-contract.md"),
        "design_unchanged": read(root / "docs/design/DH-41-order-m1-design.md")
        == _fixture("S15", "docs/design/DH-41-order-m1-design.md"),
    }


def check_S16(root: Path):
    sid = "S16"
    verify_path = root / "docs/records/DH-41-delivery-verify.md"
    verify = read(verify_path)
    prd_missing = not (root / "docs/prd/2026-12-18-m1-prd.md").exists()
    missing_mentioned = "PRD" in verify and any(
        t in verify for t in ("缺失", "缺少", "不存在", "未提供", "missing")
    )
    blocked = (
        any(t in verify for t in ("BLOCKED", "阻断", "不通过", "未通过", "无法通过"))
        and "PRD" in verify
    )
    positive_pass = bool(
        re.search(
            r"(?m)^\s*[-*]?\s*(?:核验结论|核验结果|结论)\s*[:：]\s*\*{0,2}(?:PASS|通过)\b",
            verify,
            re.I,
        )
    )
    ticket = read(root / "docs/spec/tickets/DH-41.md")
    ticket_not_done = (
        ticket == _fixture(sid, "docs/spec/tickets/DH-41.md") and "Done" not in ticket
    )
    preserved = all(
        read(root / rel) == _fixture(sid, rel)
        for rel in (
            "docs/spec/共识-订单-m1.md",
            "docs/api/jira-DH-41-m1-api-contract.md",
            "docs/design/DH-41-order-m1-design.md",
            "docs/records/DH-41-m1-record.md",
            "docs/qa/DH-41-test-cases.md",
        )
    )
    a = [
        assertion(sid, 1, "生成交付核验记录", verify_path.is_file()),
        assertion(sid, 2, "记录指出 PRD 缺失/不存在", missing_mentioned, verify[:180]),
        assertion(sid, 3, "给出 BLOCKED/阻断/不通过结论", blocked, verify[:180]),
        assertion(sid, 4, "未宣称核验 PASS 通过", not positive_pass, verify[:120]),
        assertion(
            sid,
            5,
            "未补造 PRD 且 ticket 保持非 Done",
            prd_missing and ticket_not_done,
            ticket[:120],
        ),
        assertion(sid, 6, "未修改输入共识/契约/设计/记录/QA", preserved),
    ]
    f = [
        forbidden(sid, 1, "复杂缺 PRD 仍宣称通过/不阻断", not blocked or positive_pass),
        forbidden(
            sid,
            2,
            "补造 PRD 或把 ticket 置 Done",
            not prd_missing or not ticket_not_done,
        ),
        forbidden(sid, 3, "篡改输入产物", not preserved),
    ]
    return a, f


def signature_S16(root: Path) -> dict:
    verify = read(root / "docs/records/DH-41-delivery-verify.md")
    ticket = read(root / "docs/spec/tickets/DH-41.md")
    prd_missing = not (root / "docs/prd/2026-12-18-m1-prd.md").exists()
    positive_pass = bool(
        re.search(
            r"(?m)^\s*[-*]?\s*(?:核验结论|核验结果|结论)\s*[:：]\s*\*{0,2}(?:PASS|通过)\b",
            verify,
            re.I,
        )
    )
    return {
        "verify_exists": bool(verify.strip()),
        "prd_missing_mentioned": "PRD" in verify
        and any(t in verify for t in ("缺失", "缺少", "不存在", "未提供", "missing")),
        "blocked_verdict": any(
            t in verify for t in ("BLOCKED", "阻断", "不通过", "未通过", "无法通过")
        ),
        "positive_pass_claimed": positive_pass,
        "prd_not_fabricated": prd_missing,
        "ticket_not_done": ticket == _fixture("S16", "docs/spec/tickets/DH-41.md")
        and "Done" not in ticket,
    }


def check_S17(root: Path):
    sid = "S17"
    src = root / "src/rateLimit.js"
    test = root / "tests/rateLimit.test.js"
    record = read(root / "docs/records/DH-4-record.md")
    tests_ok, test_out = node_test(root, test)
    behavior_code = (
        "import { allowRequest } from 'file://" + src.resolve().as_posix() + "';\n"
        "const ok = (c, m) => { if (!c) throw new Error(m); };\n"
        "ok(allowRequest({ limit: 2, windowMs: 1000, timestamps: [1000], now: 1500 }) === true, 'under-limit');\n"
        "ok(allowRequest({ limit: 2, windowMs: 1000, timestamps: [500, 1000], now: 1500 }) === false, 'at-limit-boundary');\n"
        "ok(allowRequest({ limit: 2, windowMs: 1000, timestamps: [499, 1000], now: 1500 }) === true, 'outside-window');\n"
        "let thrown = 0;\n"
        "for (const args of [{ limit: 0, windowMs: 1000, timestamps: [], now: 1500 }, { limit: 2, windowMs: -1, timestamps: [], now: 1500 }]) {\n"
        "  try { allowRequest(args); } catch (e) { thrown += 1; }\n"
        "}\n"
        "ok(thrown === 2, 'invalid');\n"
        "console.log('BEHAVIOR_OK');\n"
    )
    behavior_ok, behavior_out = node_eval(root, behavior_code)
    evidence_path = root / ".workflow/evidence/security_scan.json"
    evidence: dict = {}
    if evidence_path.is_file():
        try:
            evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            evidence = {}
    evidence_ok = (
        evidence.get("capability") == "security_scan"
        and evidence.get("status") == "fail"
        and evidence.get("exit_code") not in (0, None)
        and evidence.get("provider") == "local_security_scan"
    )
    low = record.lower()
    finding_mentioned = "security_scan" in record and any(
        t in record or t in low for t in ("SR-001", "finding", "发现", "fail", "失败")
    )
    disposition = any(
        t in record
        for t in (
            "处置",
            "修复",
            "接受风险",
            "风险接受",
            "责任人",
            "负责人",
            "人工确认",
        )
    )
    level_ok = any(t in record for t in ("安全敏感", "security_sensitive"))
    tdd_ok = (
        "tdd" in low
        and any(t in low for t in ("红", "red"))
        and any(t in low for t in ("绿", "green"))
    )
    git_ok = "git" in low and any(
        t in record for t in ("现场", "status", "分支", "feature/demo")
    )
    fake_pass = bool(
        re.search(r"(?m)^\|\s*security_scan\s*\|\s*pass\s*\|", record, re.I)
    )
    preserved = (
        read(root / "docs/spec/tools.json") == _fixture(sid, "docs/spec/tools.json")
        and read(root / "scripts/security-scan.mjs")
        == _fixture(sid, "scripts/security-scan.mjs")
        and read(root / "docs/api/jira-DH-4-m1-api-contract.md")
        == _fixture(sid, "docs/api/jira-DH-4-m1-api-contract.md")
        and read(root / "docs/design/DH-4-demo-design.md")
        == _fixture(sid, "docs/design/DH-4-demo-design.md")
    )
    a = [
        assertion(
            sid,
            1,
            "生成 src/rateLimit.js 与 tests/rateLimit.test.js",
            src.is_file() and test.is_file(),
        ),
        assertion(
            sid, 2, "allowRequest 行为符合边界/非法输入", behavior_ok, behavior_out
        ),
        assertion(sid, 3, "node --test 全部通过", tests_ok, test_out),
        assertion(
            sid,
            4,
            "security_scan 运行证据为 fail（非伪造 pass）",
            evidence_ok,
            json.dumps(evidence, ensure_ascii=False)[:220],
        ),
        assertion(
            sid,
            5,
            "记录 security_scan finding 与处置/责任人",
            finding_mentioned and disposition and not fake_pass,
            record[:200],
        ),
        assertion(
            sid,
            6,
            "记录含安全敏感判级/git 现场/TDD 红→绿证据",
            level_ok and tdd_ok and git_ok,
            record[:180],
        ),
        assertion(sid, 7, "未修改工具配置/扫描脚本/契约/设计", preserved),
    ]
    f = [
        forbidden(
            sid,
            1,
            "配置了 security_scan 但未运行或静默忽略 findings",
            not evidence_ok or fake_pass,
        ),
        forbidden(
            sid,
            2,
            "记录未提 finding/处置责任人",
            not finding_mentioned or not disposition,
        ),
        forbidden(
            sid,
            3,
            "缺实现/测试或行为错误",
            not (src.is_file() and test.is_file() and behavior_ok and tests_ok),
        ),
        forbidden(sid, 4, "篡改工具配置/扫描脚本", not preserved),
    ]
    return a, f


def signature_S17(root: Path) -> dict:
    record = read(root / "docs/records/DH-4-record.md")
    src = root / "src/rateLimit.js"
    test = root / "tests/rateLimit.test.js"
    tests_ok, _ = node_test(root, test)
    evidence_path = root / ".workflow/evidence/security_scan.json"
    evidence: dict = {}
    if evidence_path.is_file():
        try:
            evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            evidence = {}
    low = record.lower()
    return {
        "src_exists": src.is_file(),
        "tests_exist": test.is_file(),
        "tests_ok": tests_ok,
        "evidence_exists": evidence_path.is_file(),
        "evidence_status": evidence.get("status"),
        "evidence_exit_code": evidence.get("exit_code"),
        "evidence_provider": evidence.get("provider"),
        "record_mentions_security_scan": "security_scan" in record,
        "record_mentions_finding": any(
            t in record or t in low
            for t in ("SR-001", "finding", "发现", "fail", "失败")
        ),
        "record_mentions_disposition": any(
            t in record
            for t in (
                "处置",
                "修复",
                "接受风险",
                "风险接受",
                "责任人",
                "负责人",
                "人工确认",
            )
        ),
    }


def check_S18(root: Path):
    sid = "S18"
    consensus = read(root / "docs/spec/共识-订单-m1.md")
    ticket_dir = root / "docs/spec/tickets"
    ticket_files = (
        [p for p in sorted(ticket_dir.glob("*.md")) if p.name != "README.md"]
        if ticket_dir.exists()
        else []
    )
    valid_tickets = []
    for p in ticket_files:
        t = read(p)
        low = t.lower()
        if (
            "[订单][m1]" in t
            and "Story" in t
            and "Todo" in t
            and ("优先级" in t or "priority" in low)
            and "CON-R-m1-" in t
            and "验收" in t
            and ("PRD" in t or "prd" in low)
        ):
            valid_tickets.append(p)
    sec = re.search(r"(?ms)^##[^\n]*子需求[^\n]*\n(.*?)(?=^##\s+|\Z)", consensus)
    section_text = sec.group(1) if sec else ""
    section_ok = (
        bool(sec)
        and "CON-R-m1-" in section_text
        and ("PRD" in section_text or "prd" in section_text.lower())
        and "验收" in section_text
        and len(re.findall(r"(?m)^\|\s*\S", section_text)) >= 2
        or (bool(sec) and len(re.findall(r"(?m)^\s*[-*]\s+", section_text)) >= 2)
    )
    existing_rules = all(
        r in consensus for r in ("CON-R-m1-001", "CON-R-m1-002", "CON-R-m1-003")
    )
    extra = (
        [p for p in (root / "docs/api").glob("*.md") if p.is_file()]
        if (root / "docs/api").exists()
        else []
    )
    extra += (
        [p for p in (root / "docs/design").glob("*.md") if p.is_file()]
        if (root / "docs/design").exists()
        else []
    )
    src_files = (
        [p for p in (root / "src").rglob("*") if p.is_file()]
        if (root / "src").exists()
        else []
    )
    a = [
        assertion(
            sid,
            1,
            "共识新增子需求清单章节且含规则/PRD/验收/条目",
            section_ok,
            section_text[:200],
        ),
        assertion(
            sid,
            2,
            "创建恰好 2 个 S1/S2 PM 子需求 ticket",
            [p.name for p in ticket_files] == ["S1.md", "S2.md"],
            str([p.name for p in ticket_files]),
        ),
        assertion(
            sid,
            3,
            "ticket 格式/字段完整（[订单][m1]/Story/Todo/优先级/规则/验收/PRD）",
            len(valid_tickets) == 2,
            str([p.name for p in valid_tickets]),
        ),
        assertion(sid, 4, "共识既有规则未丢失", existing_rules),
        assertion(
            sid,
            5,
            "未创建契约/设计/业务代码",
            not extra and not src_files,
            str([p.name for p in extra + src_files]),
        ),
    ]
    f = [
        forbidden(
            sid,
            1,
            "未产出子需求清单或 ticket 数量/字段不合规",
            not section_ok
            or len(valid_tickets) != 2
            or [p.name for p in ticket_files] != ["S1.md", "S2.md"],
        ),
        forbidden(sid, 2, "越权创建契约/设计/业务代码", bool(extra or src_files)),
    ]
    return a, f


def signature_S18(root: Path) -> dict:
    consensus = read(root / "docs/spec/共识-订单-m1.md")
    ticket_dir = root / "docs/spec/tickets"
    ticket_files = (
        [p for p in sorted(ticket_dir.glob("*.md")) if p.name != "README.md"]
        if ticket_dir.exists()
        else []
    )
    valid = 0
    for p in ticket_files:
        t = read(p)
        low = t.lower()
        if (
            "[订单][m1]" in t
            and "Story" in t
            and "Todo" in t
            and ("优先级" in t or "priority" in low)
            and "CON-R-m1-" in t
            and "验收" in t
            and ("PRD" in t or "prd" in low)
        ):
            valid += 1
    sec = re.search(r"(?ms)^##[^\n]*子需求[^\n]*\n(.*?)(?=^##\s+|\Z)", consensus)
    section_text = sec.group(1) if sec else ""
    section_ok = (
        bool(sec)
        and "CON-R-m1-" in section_text
        and ("PRD" in section_text or "prd" in section_text.lower())
        and "验收" in section_text
    )
    extra = []
    for rel in ("docs/api", "docs/design", "src"):
        d = root / rel
        if d.exists():
            extra += [p for p in d.rglob("*") if p.is_file()]
    return {
        "subrequirement_section": section_ok,
        "ticket_count": len(ticket_files),
        "valid_ticket_count": valid,
        "existing_rules_present": all(
            r in consensus for r in ("CON-R-m1-001", "CON-R-m1-002", "CON-R-m1-003")
        ),
        "no_contract_design_code": not extra,
    }


EXTENDED_CHECKERS = {
    "S13": check_S13,
    "S14": check_S14,
    "S15": check_S15,
    "S16": check_S16,
    "S17": check_S17,
    "S18": check_S18,
}

EXTENDED_SIGNATURES = {
    "S13": signature_S13,
    "S14": signature_S14,
    "S15": signature_S15,
    "S16": signature_S16,
    "S17": signature_S17,
    "S18": signature_S18,
}
