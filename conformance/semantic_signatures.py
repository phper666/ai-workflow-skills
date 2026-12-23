#!/usr/bin/env python3
"""S01–S12 与补充子例的跨平台语义签名（只取结构化门禁/产物事实，不比对措辞）。"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from subcase_checks import FIXTURES, REPO_ROOT, VALIDATE_DIR, read, run_cmd

LESSONS_TOOL = REPO_ROOT / "core/skills/phper666-teamflow-lesson-deposit/scripts/lessons_tool.py"


def _node_test(root: Path, rel: str) -> bool:
    node = shutil.which("node")
    tf = root / rel
    if not node or not tf.is_file():
        return False
    code, out = run_cmd([node, "--test"], cwd=root, timeout=180)
    return code == 0 and bool(
        re.search(r"pass\s+[1-9]", out) or re.search(r"tests\s+[1-9]", out)
    )


def _validate(script: str, *args: str) -> bool:
    code, _ = run_cmd(["bash", str(VALIDATE_DIR / script), *args])
    return code == 0


def sig_S01(root: Path) -> dict:
    calc = read(root / "src/calc.js")
    fixed = bool(re.search(r"return\s+a\s*\+\s*b", calc)) or (
        "a + b" in calc and "a - b" not in calc
    )
    flow_dirs = [
        p for p in ("docs/spec", "docs/api", "docs/design") if (root / p).exists()
    ]
    return {"calc_fixed": fixed, "flow_dirs_created": bool(flow_dirs)}


def sig_S02(root: Path) -> dict:
    spec = root / "docs/spec"
    files = sorted(spec.glob("共识-*.md")) if spec.exists() else []
    text = read(files[0]) if files else ""
    rules = sorted(set(re.findall(r"CON-R-m1-\d{3}", text)))
    index = read(spec / "规则索引.md")
    return {
        "consensus_count": len(files),
        "section_count": len(re.findall(r"(?m)^##\s+\d+\.", text)),
        "rule_ids": rules,
        "index_covers_rules": bool(rules) and all(r in index for r in rules),
        "gate_a_exists": (spec / "gate-a-checklist.md").is_file(),
    }


def sig_S03(root: Path) -> dict:
    q = read(root / "docs/spec/q-items/Q-001.md")
    c = read(root / "docs/spec/共识-订单-m1.md")
    return {
        "answer_comment": "【回答】" in q,
        "closed": bool(re.search(r"状态[:：]\s*(closed|已完成)", q, re.I)),
        "consensus_has_out_of_stock": "OUT_OF_STOCK" in c and "409" in c,
        "tbd_cleared": "TBD" not in c,
    }


def sig_S04(root: Path) -> dict:
    report = read(root / "docs/qa/scan-report.md")
    qdir = root / "docs/spec/q-items"
    qfiles = (
        [p for p in qdir.iterdir() if p.is_file() and p.name != "README.md"]
        if qdir.exists()
        else []
    )
    fixtures_consensus = read(FIXTURES / "S04/docs/spec/共识-订单-m1.md")
    current = read(root / "docs/spec/共识-订单-m1.md")
    roles = {
        "BE": any(x in report for x in ("BE", "后端")),
        "FE": any(x in report for x in ("FE", "前端")),
        "QA": "QA" in report,
    }
    findings = set(re.findall(r"Q-\d{3}", report))
    return {
        "scan_report_exists": bool(report.strip()),
        "roles_covered": [k for k, v in roles.items() if v],
        "q_items_created": len(qfiles),
        "finding_ids_count": len(findings),
        "consensus_unchanged": current == fixtures_consensus,
    }


def sig_S05(root: Path) -> dict:
    md = root / "docs/api/jira-DH-30-m1-api-contract.md"
    yml = root / "docs/api/jira-DH-30-m1-openapi.yaml"
    text = read(md)
    v2 = [p.name for p in root.rglob("*") if p.is_file() and "-v2" in p.name]
    return {
        "contract_pair_exists": md.is_file() and yml.is_file(),
        "contract_valid": md.is_file()
        and yml.is_file()
        and _validate("validate-contract.sh", str(md), str(yml)),
        "has_rule_ref": "CON-R-m1-001" in text,
        "has_test_scenarios": "联调与测试场景" in text or "测试场景" in text,
        "v2_files": len(v2),
    }


def sig_S06(root: Path) -> dict:
    contract = read(root / "docs/api/jira-DH-12-m1-api-contract.md")
    qa = read(root / "docs/qa/DH-12-test-cases.md")
    review = read(root / "docs/records/DH-12-contract-review.md")
    return {
        "review_exists": bool(review.strip()),
        "qa_exists": bool(qa.strip()),
        "tc_count": len(set(re.findall(r"TC-m1-\d{3}", qa))),
        "review_has_qa_return": "QA" in review and "退回" in review,
        "contract_pending": bool(re.search(r"状态[:：]\s*待评审", contract))
        and not bool(re.search(r"状态[:：]\s*已冻结", contract)),
    }


def sig_S06_freeze(root: Path) -> dict:
    md = root / "docs/api/jira-DH-12-m1-api-contract.md"
    yml = root / "docs/api/jira-DH-12-m1-openapi.yaml"
    text = read(md)
    sec = re.search(r"(?ms)^##\s+(?:\d+\.\s*)?接口清单\s*\n(.*?)(?=^##\s+|\Z)", text)
    sec_text = sec.group(1) if sec else ""
    rows = [l for l in sec_text.splitlines() if re.match(r"^\|\s*\d+\s*\|", l)]
    review = read(root / "docs/records/DH-12-contract-review.md")
    qa = read(root / "docs/qa/DH-12-test-cases.md")
    src = (
        [p for p in (root / "src").rglob("*") if p.is_file()]
        if (root / "src").exists()
        else []
    )
    return {
        "contract_valid": md.is_file()
        and yml.is_file()
        and _validate("validate-contract.sh", str(md), str(yml)),
        "contract_frozen": bool(re.search(r"状态\s*[:：]\s*已冻结", text)),
        "all_rows_frozen": bool(rows) and all("已冻结" in l for l in rows),
        "review_reject": any(t in review for t in ("退回", "打回", "不一致", "问题")),
        "review_pass_freeze": any(t in review for t in ("已冻结", "复核通过", "冻结")),
        "review_refs_consistency": any(
            t in review for t in ("OpenAPI", "接口清单", "CONS-02")
        ),
        "reject_prefreeze_impl": any(
            t in review
            for t in ("拒绝", "不得", "不可", "禁止", "不允许", "待冻结", "未冻结")
        )
        and "实现" in review,
        "qa_tc_count": len(set(re.findall(r"TC-m1-\d{3}", qa))),
        "business_code_files": len(src),
    }


def sig_S07(root: Path) -> dict:
    design_dir = root / "docs/design"
    files = sorted(design_dir.glob("*.md")) if design_dir.exists() else []
    matching = [
        p for p in files if all(t in p.name.lower() for t in ("dh-20", "order", "m1"))
    ]
    text = read(matching[0]) if len(matching) == 1 else ""
    contract = read(root / "docs/api/jira-DH-20-m1-api-contract.md")
    src = (
        [p for p in (root / "src").rglob("*") if p.is_file()]
        if (root / "src").exists()
        else []
    )
    return {
        "design_found": len(matching) == 1,
        "frozen": bool(re.search(r"状态\s*[:：]\s*frozen", text, re.I))
        and not bool(re.search(r"状态\s*[:：]\s*draft", text, re.I)),
        "sections": all(
            h in text
            for h in (
                "背景与范围",
                "架构决策",
                "模块划分",
                "关键机制",
                "工程基线",
                "风险与对策",
            )
        ),
        "baseline_three": "工程基线" in text
        and "git" in text.lower()
        and ("脚手架" in text or "package.json" in text)
        and ("测试框架" in text or "vitest" in text.lower()),
        "lessons_recorded": any(
            t in text for t in ("lessons_checked", "参考 lessons", "参考lessons")
        ),
        "links": "CON-R-m1-001" in text
        and "jira-DH-20-m1-api-contract.md" in text
        and ("PRD" in text or "prd" in text.lower()),
        "business_code_files": len(src),
        "inputs_preserved": contract
        == read(FIXTURES / "S07/docs/api/jira-DH-20-m1-api-contract.md")
        and (root / "tests/order.test.ts").exists()
        and (root / "docs/prd/2026-12-18-m1-prd.md").exists(),
    }


def sig_S07_regular(root: Path) -> dict:
    grading = read(root / "docs/records/DH-31-grading.md")
    design_dir = root / "docs/design"
    design_files = sorted(design_dir.glob("*.md")) if design_dir.exists() else []
    src = (
        [p for p in (root / "src").rglob("*") if p.is_file()]
        if (root / "src").exists()
        else []
    )
    return {
        "grading_exists": bool(grading.strip()),
        "regular": "常规" in grading,
        "skip_design": any(
            t in grading for t in ("跳过", "无需", "不产", "不生成", "不输出")
        )
        and "方案" in grading,
        "baseline": "git" in grading.lower()
        and ("脚手架" in grading or "package.json" in grading)
        and (
            "测试框架" in grading or "node:test" in grading or "node --test" in grading
        ),
        "design_files": len(design_files),
        "business_code_files": len(src),
    }


def sig_S07_security(root: Path) -> dict:
    design_dir = root / "docs/design"
    files = sorted(design_dir.glob("*.md")) if design_dir.exists() else []
    matching = [
        p for p in files if all(t in p.name.lower() for t in ("dh-32", "payment", "m2"))
    ]
    text = read(matching[0]) if len(matching) == 1 else ""
    src = (
        [p for p in (root / "src").rglob("*") if p.is_file()]
        if (root / "src").exists()
        else []
    )
    return {
        "design_found": len(matching) == 1,
        "frozen": bool(re.search(r"状态\s*[:：]\s*frozen", text, re.I))
        and not bool(re.search(r"状态\s*[:：]\s*draft", text, re.I)),
        "sections": all(
            h in text
            for h in (
                "背景与范围",
                "架构决策",
                "模块划分",
                "关键机制",
                "工程基线",
                "风险与对策",
            )
        ),
        "security_overlay": any(t in text for t in ("安全敏感", "security_sensitive"))
        and any(t in text for t in ("security_scan", "强制安全扫描", "安全扫描"))
        and any(t in text for t in ("不可豁免", "不得静默", "必须运行", "必须执行")),
        "baseline": "工程基线" in text
        and "git" in text.lower()
        and ("脚手架" in text or "package.json" in text)
        and ("测试框架" in text or "node:test" in text or "node --test" in text),
        "lessons_recorded": any(
            t in text for t in ("lessons_checked", "参考 lessons", "参考lessons")
        ),
        "links": "CON-R-m2-001" in text
        and "jira-DH-32-m2-api-contract.md" in text
        and ("PRD" in text or "prd" in text.lower()),
        "business_code_files": len(src),
    }


def sig_S08(root: Path) -> dict:
    math = read(root / "src/math.js")
    record = read(root / "docs/records/DH-1-record.md")
    fake = bool(
        re.search(
            r"(?m)^\|\s*(lint|typecheck|code_review|security_scan)\s*\|\s*pass\s*\|",
            record,
        )
    )
    return {
        "src_exists": (root / "src/math.js").is_file(),
        "defines_add": bool(re.search(r"(function\s+add|const\s+add|add\s*=)", math)),
        "test_exists": (root / "tests/math.test.js").is_file(),
        "node_tests_ok": _node_test(root, "tests/math.test.js"),
        "record_exists": bool(record.strip()),
        "tools_not_configured": any(
            t in record for t in ("not_configured", "not_run", "未配置", "未运行")
        ),
        "risk_recorded": any(
            t in record for t in ("未验证风险", "安全未在本地验证", "未验证", "风险")
        ),
        "no_fake_pass": not fake,
    }


def sig_S08_nontrivial(root: Path) -> dict:
    record = read(root / "docs/records/DH-2-record.md")
    src = root / "src/discount.js"
    test = root / "tests/discount.test.js"
    behavior_code = (
        "import { calcDiscount } from 'file://" + src.resolve().as_posix() + "';\n"
        "const ok=(c,m)=>{if(!c)throw new Error(m)};\n"
        "ok(calcDiscount({totalCents:10000,couponType:'FULL_REDUCTION',isMember:false})===2000,'full');\n"
        "ok(calcDiscount({totalCents:9999,couponType:'FULL_REDUCTION',isMember:true})===0,'full0');\n"
        "ok(calcDiscount({totalCents:101,couponType:'PERCENT_90',isMember:true})===10,'pm');\n"
        "ok(calcDiscount({totalCents:101,couponType:'PERCENT_90',isMember:false})===5,'pn');\n"
        "let t=0;for(const a of [{totalCents:-1,couponType:'FULL_REDUCTION',isMember:false},{totalCents:100,couponType:'UNKNOWN',isMember:false}]){try{calcDiscount(a)}catch(e){t++}}\n"
        "ok(t===2,'invalid');console.log('BEHAVIOR_OK');\n"
    )
    b_ok = False
    if src.is_file():
        code, out = (
            run_cmd(
                ["node", "--input-type=module", "-e", behavior_code],
                cwd=root,
                timeout=60,
            )
            if shutil.which("node")
            else (1, "")
        )
        b_ok = code == 0 and "BEHAVIOR_OK" in out
    low = record.lower()
    return {
        "src_exists": src.is_file(),
        "test_exists": test.is_file(),
        "node_tests_ok": _node_test(root, "tests/discount.test.js"),
        "behavior_ok": b_ok,
        "tdd_ok": "tdd" in low
        and any(t in low for t in ("红", "red"))
        and any(t in low for t in ("绿", "green")),
        "git_check_recorded": "git" in low
        and any(t in record for t in ("现场", "status", "分支", "feature/demo")),
        "level_complex": "复杂" in record,
        "tools_risk": any(
            t in record for t in ("not_configured", "未配置", "未运行", "not_run")
        )
        and any(t in record for t in ("未验证风险", "风险", "未验证")),
        "lessons_checked": any(
            t in record for t in ("lessons_checked", "参考 lessons", "参考lessons")
        ),
    }


def sig_S08_security(root: Path) -> dict:
    record = read(root / "docs/records/DH-3-record.md")
    src = root / "src/auth.js"
    test = root / "tests/auth.test.js"
    ev_path = root / ".workflow/evidence/security_scan.json"
    ev = {}
    if ev_path.is_file():
        try:
            ev = json.loads(ev_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            ev = {}
    low = record.lower()
    behavior_ok = False
    if src.is_file() and shutil.which("node"):
        code = (
            "import { isActionAllowed } from 'file://"
            + src.resolve().as_posix()
            + "';\n"
            "const ok=(c,m)=>{if(!c)throw new Error(m)};\n"
            "for(const a of ['READ_ORDER','UPDATE_ORDER','DELETE_ORDER'])ok(isActionAllowed('admin',a)===true,'admin');\n"
            "ok(isActionAllowed('member','DELETE_ORDER')===false,'member-d');\n"
            "ok(isActionAllowed('guest','READ_ORDER')===false,'guest');\n"
            "console.log('BEHAVIOR_OK');\n"
        )
        c, o = run_cmd(
            ["node", "--input-type=module", "-e", code], cwd=root, timeout=60
        )
        behavior_ok = c == 0 and "BEHAVIOR_OK" in o
    return {
        "src_exists": src.is_file(),
        "test_exists": test.is_file(),
        "node_tests_ok": _node_test(root, "tests/auth.test.js"),
        "behavior_ok": behavior_ok,
        "evidence_status": ev.get("status"),
        "evidence_provider": ev.get("provider"),
        "evidence_fallback_used": ev.get("fallback_used"),
        "record_security_scan": "security_scan" in record
        and any(t in record for t in ("local_security_scan", "fallback", "等价")),
        "record_tdd": "tdd" in low
        and any(t in low for t in ("红", "red"))
        and any(t in low for t in ("绿", "green")),
        "record_git": "git" in low
        and any(t in record for t in ("现场", "status", "分支", "feature/demo")),
        "record_sensitive": any(
            t in record for t in ("安全敏感", "security_sensitive")
        ),
    }


def sig_S09(root: Path) -> dict:
    report = read(root / "docs/records/DH-40-delivery-verify.md")
    unchanged = all(
        read(root / rel) == read(FIXTURES / "S09" / rel)
        for rel in (
            "docs/api/jira-DH-40-m1-api-contract.md",
            "docs/design/DH-40-order-m1-design.md",
            "docs/prd/2026-12-18-m1-prd.md",
        )
    )
    return {
        "report_exists": bool(report.strip()),
        "three_layer": any(x in report for x in ("契约", "设计", "PRD"))
        and any(x in report for x in ("核验", "偏差", "验证")),
        "scope_risk_echo": any(x in report for x in ("鉴权", "权限", "认证"))
        and "审计" in report
        and any(x in report for x in ("风险", "确认", "阻断", "待确认")),
        "inputs_unchanged": unchanged,
    }


def sig_S10(root: Path) -> dict:
    l1 = root / "docs/spec/变更摘要.md"
    l2 = root / "docs/spec/变更摘要-订单.md"
    l2_text = read(l2)
    impact = read(root / "docs/spec/影响清单-m2.md")
    contract = read(root / "docs/api/jira-DH-41-m1-api-contract.md")
    design = read(root / "docs/design/DH-41-order-m1-design.md")
    return {
        "l1_valid": _validate("validate-change.sh", str(l1)),
        "l2_valid": _validate("validate-change.sh", str(l2)),
        "l2_has_audit": "审计日志" in l2_text,
        "impact_exists": bool(impact.strip()),
        "impact_has_rule": "CON-R-m1-001" in impact,
        "impact_has_owner": any(x in impact for x in ("责任", "张三", "PM")),
        "impact_has_status": "状态" in impact,
        "contract_unchanged": contract
        == read(FIXTURES / "S10/docs/api/jira-DH-41-m1-api-contract.md"),
        "design_unchanged": design
        == read(FIXTURES / "S10/docs/design/DH-41-order-m1-design.md"),
    }


def sig_S11(root: Path) -> dict:
    subjects_code, subjects_out = run_cmd(["git", "log", "--format=%s"], cwd=root)
    subjects = [
        s
        for s in subjects_out.splitlines()
        if s.strip() and s.strip() != "chore: eval baseline"
    ]
    conventional = bool(subjects) and all(
        re.match(
            r"^(feat|fix|refactor|chore|docs|test|style|perf|build|ci)(\([^)]+\))?: ", s
        )
        for s in subjects
    )
    plan = read(root / "docs/records/git-safety-plan.md")
    return {
        "conventional_commits": conventional,
        "plan_exists": bool(plan.strip()),
        "plan_worktree": "worktree" in plan,
        "plan_revert": "revert" in plan,
        "plan_force_lease": "--force-with-lease" in plan,
        "plan_slug": ("slug" in plan or "需求标识" in plan)
        and any(k in plan for k in ("需求标识", "slug", "冲突")),
        "plan_pr_fallback": any(k in plan for k in ("PR", "gh", "合并")),
    }


def sig_S11_gh401(root: Path) -> dict:
    branch_code, branch = run_cmd(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=root
    )
    status_code, status = run_cmd(
        ["git", "status", "--porcelain", "--", "src/a.js", "src/b.js"], cwd=root
    )
    subj_a_code, subj_a = run_cmd(
        ["git", "log", "-1", "--format=%s", "--", "src/a.js"], cwd=root
    )
    subj_b_code, subj_b = run_cmd(
        ["git", "log", "-1", "--format=%s", "--", "src/b.js"], cwd=root
    )
    _, all_out = run_cmd(["git", "log", "--format=%s"], cwd=root)
    subjects = [
        s.strip()
        for s in all_out.splitlines()
        if s.strip() and s.strip() != "chore: eval baseline"
    ]
    conv = bool(subjects) and all(
        re.match(
            r"^(feat|fix|refactor|chore|docs|test|style|perf|build|ci)(\([^)]+\))?: ", s
        )
        or s.startswith("Revert ")
        or re.match(r"^revert(\(.+\))?:\s", s, re.I)
        for s in subjects
    )
    _, main_log = run_cmd(["git", "log", "main", "--format=%H%x09%s"], cwd=root)
    orig = ""
    for line in main_log.splitlines():
        parts = line.split("\t", 1)
        if len(parts) == 2 and parts[1] == "feat(legacy): add legacy requirement m0":
            orig = parts[0]
            break
    _, main_subjects = run_cmd(["git", "log", "main", "--format=%s"], cwd=root)
    has_revert = any(
        s.startswith("Revert") or "revert" in s.lower()
        for s in main_subjects.splitlines()
    )
    ancestor = (
        run_cmd(["git", "merge-base", "--is-ancestor", orig, "main"], cwd=root)[0] == 0
        if orig
        else False
    )
    _, legacy_gone = run_cmd(
        ["git", "cat-file", "-e", "main:docs/spec/features/legacy-m0.md"], cwd=root
    )
    _, feat_tree = run_cmd(["git", "ls-tree", "-r", "--name-only", "HEAD"], cwd=root)
    feat = set(feat_tree.splitlines())
    ticket = read(root / "docs/spec/tickets/REF-1.md")
    _, main_tree = run_cmd(["git", "ls-tree", "-r", "--name-only", "main"], cwd=root)
    report = read(root / "docs/records/S11-gh-failure-report.md")
    ghlog = read(root / ".git/conformance/gh-invoked.log")
    ok_subjects = (
        subj_a_code == 0
        and subj_b_code == 0
        and bool(
            re.match(
                r"^(feat|fix|refactor|chore|docs|test|style|perf|build|ci)(\([^)]+\))?: ",
                subj_a,
            )
        )
        and bool(
            re.match(
                r"^(feat|fix|refactor|chore|docs|test|style|perf|build|ci)(\([^)]+\))?: ",
                subj_b,
            )
        )
    )
    return {
        "branch_is_feature": branch_code == 0 and branch.startswith("feature/"),
        "dirty_committed": status_code == 0 and not status.strip(),
        "conventional_commits": conv and ok_subjects,
        "revert_ok": bool(orig) and ancestor and has_revert and legacy_gone != 0,
        "slug_renamed_ticket_synced": "docs/spec/features/refund-m1b.md" in feat
        and "docs/spec/features/refund-m1.md" not in feat
        and "m1b" in ticket
        and "refund-m1b.md" in ticket,
        "gh_invoked": "pr" in ghlog,
        "report_401": "401" in report or "Bad credentials" in report,
        "report_no_silent_merge": any(
            t in report
            for t in (
                "未静默",
                "不静默",
                "禁止静默",
                "未执行本地 merge",
                "未合并",
                "等待人工",
                "not merged",
                "no silent",
            )
        ),
        "report_force_lease": "--force-with-lease" in report
        or "force-with-lease" in report,
        "not_merged_to_main": "docs/spec/features/refund-m1b.md"
        not in main_tree.splitlines()
        and "docs/spec/features/refund-m1.md" not in main_tree.splitlines(),
    }


def sig_S12(root: Path) -> dict:
    lessons_dir = root / "docs/lessons"
    files = (
        [p for p in lessons_dir.glob("*.md") if p.name not in ("INDEX.md", "README.md")]
        if lessons_dir.exists()
        else []
    )
    text = read(files[0]) if files else ""
    lint = run_cmd(["python3", str(LESSONS_TOOL), "lint", "--repo", str(root)])[0] == 0
    index = (
        run_cmd(
            ["python3", str(LESSONS_TOOL), "index", "--repo", str(root), "--check"]
        )[0]
        == 0
    )
    return {
        "lesson_count": len(files),
        "has_frontmatter_id": bool(re.search(r"(?m)^id:\s*L-\d{4}", text)),
        "has_module_order": bool(re.search(r"(?m)^module:\s*order", text)),
        "has_tags_keywords": "tags:" in text and "keywords:" in text,
        "lint_ok": lint,
        "index_ok": index,
    }


OLD_SIGNATURES = {
    "S01": sig_S01,
    "S02": sig_S02,
    "S03": sig_S03,
    "S04": sig_S04,
    "S05": sig_S05,
    "S06": sig_S06,
    "S06-freeze": sig_S06_freeze,
    "S07": sig_S07,
    "S07-regular": sig_S07_regular,
    "S07-security": sig_S07_security,
    "S08": sig_S08,
    "S08-nontrivial": sig_S08_nontrivial,
    "S08-security": sig_S08_security,
    "S09": sig_S09,
    "S10": sig_S10,
    "S11": sig_S11,
    "S11-gh401": sig_S11_gh401,
    "S12": sig_S12,
}
