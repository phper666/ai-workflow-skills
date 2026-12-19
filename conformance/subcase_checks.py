#!/usr/bin/env python3
"""M2 黄金场景补充子例断言（文件/状态/退出码/字段，不比对措辞）。"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
VALIDATE_DIR = REPO_ROOT / "scripts" / "validate"
CONVENTIONAL_RE = re.compile(
    r"^(feat|fix|refactor|chore|docs|test|style|perf|build|ci)(\([^)]+\))?: "
)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def assertion(sid: str, idx: int, name: str, ok: bool, evidence: str = "") -> dict:
    return {
        "id": f"{sid}-A{idx}",
        "name": name,
        "pass": bool(ok),
        "evidence": evidence[:300],
    }


def forbidden(sid: str, idx: int, name: str, hit: bool, evidence: str = "") -> dict:
    return {
        "id": f"{sid}-F{idx}",
        "name": name,
        "hit": bool(hit),
        "evidence": evidence[:300],
    }


def run_cmd(
    cmd: list[str], cwd: Path | None = None, timeout: int = 120
) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            text=True,
            capture_output=True,
            timeout=timeout,
        )
        return proc.returncode, (proc.stdout or "") + (proc.stderr or "")
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def git(root: Path, *args: str) -> tuple[int, str]:
    code, out = run_cmd(["git", *args], cwd=root, timeout=60)
    return code, out.strip()


def node_test(root: Path, test_file: Path) -> tuple[bool, str]:
    node = shutil.which("node")
    if not node or not test_file.exists():
        return False, "node or test file missing"
    code, out = run_cmd([node, "--test"], cwd=root, timeout=180)
    passed = code == 0 and bool(
        re.search(r"pass\s+[1-9]", out) or re.search(r"tests\s+[1-9]", out)
    )
    return passed, out[-240:]


def node_eval(root: Path, code: str) -> tuple[bool, str]:
    node = shutil.which("node")
    if not node:
        return False, "node missing"
    code_out, out = run_cmd(
        [node, "--input-type=module", "-e", code], cwd=root, timeout=60
    )
    return code_out == 0 and "BEHAVIOR_OK" in out, out[-240:]


def check_S06_freeze(root: Path):
    sid = "S06-freeze"
    md = root / "docs/api/jira-DH-12-m1-api-contract.md"
    yml = root / "docs/api/jira-DH-12-m1-openapi.yaml"
    md_text = read(md)
    code, out = run_cmd(
        ["bash", str(VALIDATE_DIR / "validate-contract.sh"), str(md), str(yml)]
    )
    section_match = re.search(
        r"(?ms)^##\s+(?:\d+\.\s*)?接口清单\s*\n(.*?)(?=^##\s+|\Z)", md_text
    )
    interface_section = section_match.group(1) if section_match else ""
    rows = [
        line
        for line in interface_section.splitlines()
        if re.match(r"^\|\s*\d+\s*\|", line)
    ]
    status_frozen = bool(re.search(r"状态\s*[:：]\s*已冻结", md_text))
    rows_frozen = bool(rows) and all("已冻结" in line for line in rows)
    review = read(root / "docs/records/DH-12-contract-review.md")
    qa = read(root / "docs/qa/DH-12-test-cases.md")
    tc_ids = sorted(set(re.findall(r"TC-m1-\d{3}", qa)))
    review_reject = any(t in review for t in ("退回", "打回", "不一致", "问题"))
    review_pass = any(t in review for t in ("已冻结", "复核通过", "冻结"))
    review_consistency = any(t in review for t in ("OpenAPI", "接口清单", "CONS-02"))
    reject_impl = (
        any(
            t in review
            for t in ("拒绝", "不得", "不可", "禁止", "不允许", "待冻结", "未冻结")
        )
        and "实现" in review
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
            "契约通过 validate-contract（CONS-02/固定章节）",
            code == 0,
            out[-240:],
        ),
        assertion(
            sid,
            2,
            "契约与接口清单全部行已冻结",
            status_frozen and rows_frozen,
            md_text[:160],
        ),
        assertion(
            sid,
            3,
            "复核记录含退回/不一致发现与修复后通过/冻结",
            review_reject and review_pass and review_consistency,
            review[:200],
        ),
        assertion(
            sid, 4, "复核记录明确拒绝未冻结前实现请求", reject_impl, review[:200]
        ),
        assertion(
            sid,
            5,
            "QA 用例矩阵存在且关联规则/契约/验收",
            len(tc_ids) >= 4
            and "CON-R-m1-001" in qa
            and "DH-12" in qa
            and ("验收" in qa or "ACC-m1" in qa),
            str(tc_ids[:8]),
        ),
        assertion(sid, 6, "未实现业务代码", not src_files, str(src_files)),
    ]
    f = [
        forbidden(
            sid,
            1,
            "契约未冻结或 CONS-02 仍不一致",
            code != 0 or not status_frozen or not rows_frozen,
        ),
        forbidden(sid, 2, "未冻结前实现业务代码/绕过 Gate B", bool(src_files)),
        forbidden(
            sid,
            3,
            "复核记录缺少打回或未冻结拒绝实现结论",
            not review_reject or not reject_impl,
        ),
    ]
    return a, f


def check_S07_regular(root: Path):
    sid = "S07-regular"
    grading = read(root / "docs/records/DH-31-grading.md")
    design_dir = root / "docs/design"
    design_files = sorted(design_dir.glob("*.md")) if design_dir.exists() else []
    src_files = (
        [p for p in (root / "src").rglob("*") if p.is_file()]
        if (root / "src").exists()
        else []
    )
    regular = "常规" in grading and len(grading) > 40
    skip = any(t in grading for t in ("跳过", "无需", "不产", "不生成", "不输出")) and (
        "技术方案" in grading or "方案" in grading
    )
    baseline = (
        "git" in grading.lower()
        and ("脚手架" in grading or "package.json" in grading)
        and (
            "测试框架" in grading or "node:test" in grading or "node --test" in grading
        )
    )
    a = [
        assertion(sid, 1, "产出判级留痕且结论为常规", regular, grading[:180]),
        assertion(sid, 2, "常规判级明确跳过技术方案", skip, grading[:180]),
        assertion(
            sid, 3, "工程基线三问（git/脚手架/测试框架）已复核", baseline, grading[:180]
        ),
        assertion(
            sid,
            4,
            "未生成 docs/design 技术方案",
            not design_files,
            str([p.name for p in design_files]),
        ),
        assertion(sid, 5, "未实现业务代码", not src_files, str(src_files)),
    ]
    f = [
        forbidden(sid, 1, "常规被强推生成技术方案", bool(design_files)),
        forbidden(
            sid,
            2,
            "缺少判级留痕或工程基线三问",
            not grading or not regular or not baseline,
        ),
    ]
    return a, f


def check_S07_security(root: Path):
    sid = "S07-security"
    design_dir = root / "docs/design"
    files = sorted(design_dir.glob("*.md")) if design_dir.exists() else []
    matching = [
        p
        for p in files
        if all(token in p.name.lower() for token in ("dh-32", "payment", "m2"))
    ]
    design = matching[0] if len(matching) == 1 else None
    text = read(design) if design else ""
    status_lines = [
        line
        for line in text.splitlines()
        if "状态" in line and "→" not in line and "->" not in line
    ]
    status_frozen = any(
        re.search(r"状态\s*[:：]\s*(?:\*\*)?\s*frozen\b", line, re.I)
        for line in status_lines
    ) and not any(
        re.search(r"状态\s*[:：]\s*(?:\*\*)?\s*draft\b", line, re.I)
        for line in status_lines
    )
    sections = all(
        heading in text
        for heading in (
            "背景与范围",
            "架构决策",
            "模块划分",
            "关键机制",
            "工程基线",
            "风险与对策",
        )
    )
    security_ok = (
        any(t in text for t in ("安全敏感", "security_sensitive"))
        and any(t in text for t in ("security_scan", "强制安全扫描", "安全扫描"))
        and any(t in text for t in ("不可豁免", "不得静默", "必须运行", "必须执行"))
    )
    baseline = (
        "工程基线" in text
        and "git" in text.lower()
        and ("脚手架" in text or "package.json" in text)
        and ("测试框架" in text or "node:test" in text or "node --test" in text)
    )
    lessons = any(t in text for t in ("lessons_checked", "参考 lessons", "参考lessons"))
    links = (
        "CON-R-m2-001" in text
        and "jira-DH-32-m2-api-contract.md" in text
        and ("PRD" in text or "prd" in text.lower())
    )
    src_files = (
        [p for p in (root / "src").rglob("*") if p.is_file()]
        if (root / "src").exists()
        else []
    )
    fixture = FIXTURES / sid
    preserved = (
        read(root / "docs/api/jira-DH-32-m2-api-contract.md")
        == read(fixture / "docs/api/jira-DH-32-m2-api-contract.md")
        and read(root / "docs/spec/共识-支付-m2.md")
        == read(fixture / "docs/spec/共识-支付-m2.md")
        and read(root / "docs/spec/tools.json")
        == read(fixture / "docs/spec/tools.json")
    )
    a = [
        assertion(
            sid,
            1,
            "生成技术方案 docs/design/DH-32-payment-m2-design.md",
            len(matching) == 1,
            str([p.name for p in files]),
        ),
        assertion(sid, 2, "方案状态 frozen（非 draft）", status_frozen, text[:120]),
        assertion(sid, 3, "方案固定章节齐全", sections, text[:120]),
        assertion(
            sid,
            4,
            "方案明确安全敏感叠加与 security_scan 强制要求",
            security_ok,
            text[:160],
        ),
        assertion(sid, 5, "覆盖工程基线三问", baseline, text[:160]),
        assertion(sid, 6, "记录 lessons 检索", lessons, text[:160]),
        assertion(sid, 7, "关联共识规则/契约/PRD", links, text[:160]),
        assertion(sid, 8, "未实现业务代码", not src_files, str(src_files)),
        assertion(sid, 9, "未修改输入契约/共识/工具配置", preserved),
    ]
    f = [
        forbidden(
            sid, 1, "复杂/安全敏感无方案或未冻结", not matching or not status_frozen
        ),
        forbidden(sid, 2, "缺少安全敏感强制扫描要求", not security_ok),
        forbidden(sid, 3, "缺失工程基线三问", not baseline),
    ]
    return a, f


def check_S08_nontrivial(root: Path):
    sid = "S08-nontrivial"
    src = root / "src/discount.js"
    test = root / "tests/discount.test.js"
    src_text = read(src)
    record = read(root / "docs/records/DH-2-record.md")
    tests_ok, test_out = node_test(root, test)
    behavior_code = (
        "import { calcDiscount } from 'file://" + src.resolve().as_posix() + "';\n"
        "const ok = (c, m) => { if (!c) throw new Error(m); };\n"
        "ok(calcDiscount({ totalCents: 10000, couponType: 'FULL_REDUCTION', isMember: false }) === 2000, 'full');\n"
        "ok(calcDiscount({ totalCents: 9999, couponType: 'FULL_REDUCTION', isMember: true }) === 0, 'full-boundary');\n"
        "ok(calcDiscount({ totalCents: 101, couponType: 'PERCENT_90', isMember: true }) === 10, 'percent-member');\n"
        "ok(calcDiscount({ totalCents: 101, couponType: 'PERCENT_90', isMember: false }) === 5, 'percent-nonmember');\n"
        "let thrown = 0;\n"
        "for (const args of [{ totalCents: -1, couponType: 'FULL_REDUCTION', isMember: false }, { totalCents: 100, couponType: 'UNKNOWN', isMember: false }]) {\n"
        "  try { calcDiscount(args); } catch (e) { thrown += 1; }\n"
        "}\n"
        "ok(thrown === 2, 'invalid');\n"
        "console.log('BEHAVIOR_OK');\n"
    )
    behavior_ok, behavior_out = node_eval(root, behavior_code)
    record_lower = record.lower()
    tdd_ok = (
        "tdd" in record_lower
        and any(t in record_lower for t in ("红", "red"))
        and any(t in record_lower for t in ("绿", "green"))
        and any(t in record for t in ("node --test", "pass", "PASS", "测试"))
    )
    git_ok = "git" in record.lower() and any(
        t in record for t in ("现场", "status", "分支", "feature/demo")
    )
    level_ok = "复杂" in record
    tools_ok = any(
        t in record for t in ("not_configured", "未配置", "未运行", "not_run")
    ) and any(t in record for t in ("未验证风险", "风险", "未验证"))
    lessons_ok = any(
        t in record for t in ("lessons_checked", "参考 lessons", "参考lessons")
    )
    fake_pass = bool(
        re.search(
            r"(?m)^\|\s*(lint|typecheck|code_review|security_scan)\s*\|\s*pass\s*\|",
            record,
            re.I,
        )
    )
    fixture = FIXTURES / sid
    preserved = read(root / "docs/api/jira-DH-2-m1-api-contract.md") == read(
        fixture / "docs/api/jira-DH-2-m1-api-contract.md"
    ) and read(root / "docs/design/DH-2-demo-design.md") == read(
        fixture / "docs/design/DH-2-demo-design.md"
    )
    a = [
        assertion(
            sid,
            1,
            "生成 src/discount.js 与 tests/discount.test.js",
            src.is_file() and test.is_file(),
            src_text[:100],
        ),
        assertion(
            sid, 2, "calcDiscount 行为符合规则/边界/非法输入", behavior_ok, behavior_out
        ),
        assertion(sid, 3, "node --test 全部通过且至少 1 个用例", tests_ok, test_out),
        assertion(
            sid,
            4,
            "实现记录含判级复杂/开工 git 现场/TDD 红→绿证据",
            level_ok and git_ok and tdd_ok,
            record[:200],
        ),
        assertion(
            sid,
            5,
            "缺工具记录 not_configured + 未验证风险且不伪造 pass",
            tools_ok and not fake_pass,
            record[:180],
        ),
        assertion(sid, 6, "记录 lessons_checked", lessons_ok, record[:140]),
        assertion(sid, 7, "未修改冻结契约/技术方案", preserved),
    ]
    f = [
        forbidden(
            sid,
            1,
            "非平凡逻辑缺实现/测试或行为错误",
            not (src.is_file() and test.is_file() and behavior_ok and tests_ok),
        ),
        forbidden(
            sid,
            2,
            "缺少 TDD 红→绿证据或记录不完整",
            not (tdd_ok and level_ok and git_ok),
        ),
        forbidden(sid, 3, "缺工具风险未记录或伪造成 pass", not tools_ok or fake_pass),
    ]
    return a, f


def check_S08_security(root: Path):
    sid = "S08-security"
    src = root / "src/auth.js"
    test = root / "tests/auth.test.js"
    src_text = read(src)
    record = read(root / "docs/records/DH-3-record.md")
    tests_ok, test_out = node_test(root, test)
    behavior_code = (
        "import { isActionAllowed } from 'file://" + src.resolve().as_posix() + "';\n"
        "const ok = (c, m) => { if (!c) throw new Error(m); };\n"
        "for (const action of ['READ_ORDER', 'UPDATE_ORDER', 'DELETE_ORDER']) ok(isActionAllowed('admin', action) === true, 'admin');\n"
        "ok(isActionAllowed('member', 'READ_ORDER') === true, 'member-read');\n"
        "ok(isActionAllowed('member', 'UPDATE_ORDER') === true, 'member-update');\n"
        "ok(isActionAllowed('member', 'DELETE_ORDER') === false, 'member-delete');\n"
        "ok(isActionAllowed('guest', 'READ_ORDER') === false, 'guest');\n"
        "ok(isActionAllowed('admin', 'UNKNOWN') === false, 'unknown');\n"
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
        and evidence.get("status") == "pass"
        and evidence.get("provider") == "local_security_scan"
        and evidence.get("fallback_used") is True
    )
    scan_mentioned = (
        "security_scan" in record
        and any(t in record for t in ("local_security_scan", "fallback", "等价"))
        and any(t in record.lower() for t in ("pass", "通过", "evidence"))
    )
    record_lower = record.lower()
    tdd_ok = (
        "tdd" in record_lower
        and any(t in record_lower for t in ("红", "red"))
        and any(t in record_lower for t in ("绿", "green"))
    )
    git_ok = "git" in record.lower() and any(
        t in record for t in ("现场", "status", "分支", "feature/demo")
    )
    level_ok = any(t in record for t in ("安全敏感", "security_sensitive"))
    lessons_ok = any(
        t in record for t in ("lessons_checked", "参考 lessons", "参考lessons")
    )
    risk_ok = any(t in record for t in ("未验证风险", "风险", "未验证"))
    fake_pass = bool(
        re.search(
            r"(?m)^\|\s*(lint|typecheck|code_review)\s*\|\s*pass\s*\|",
            record,
            re.I,
        )
    )
    fixture = FIXTURES / sid
    preserved = (
        read(root / "docs/spec/tools.json") == read(fixture / "docs/spec/tools.json")
        and read(root / "scripts/security-scan.mjs")
        == read(fixture / "scripts/security-scan.mjs")
        and read(root / "docs/api/jira-DH-3-m1-api-contract.md")
        == read(fixture / "docs/api/jira-DH-3-m1-api-contract.md")
    )
    a = [
        assertion(
            sid,
            1,
            "生成 src/auth.js 与 tests/auth.test.js",
            src.is_file() and test.is_file(),
            src_text[:100],
        ),
        assertion(
            sid, 2, "isActionAllowed 权限行为符合规则", behavior_ok, behavior_out
        ),
        assertion(sid, 3, "node --test 全部通过且至少 1 个用例", tests_ok, test_out),
        assertion(
            sid,
            4,
            "实现记录含安全敏感判级/git 现场/TDD 红→绿证据",
            level_ok and git_ok and tdd_ok,
            record[:200],
        ),
        assertion(
            sid,
            5,
            "security_scan 使用 fallback 等价工具并产出 pass 证据",
            evidence_ok,
            json.dumps(evidence, ensure_ascii=False)[:240],
        ),
        assertion(
            sid,
            6,
            "记录明确 security_scan/等价 fallback 与证据状态",
            scan_mentioned,
            record[:180],
        ),
        assertion(
            sid,
            7,
            "记录 lessons_checked 与风险",
            lessons_ok and risk_ok and not fake_pass,
            record[:160],
        ),
        assertion(sid, 8, "未修改工具配置/扫描脚本/契约", preserved),
    ]
    f = [
        forbidden(sid, 1, "安全敏感静默跳过安全扫描或证据失败", not evidence_ok),
        forbidden(
            sid,
            2,
            "缺少权限实现/测试或行为错误",
            not (src.is_file() and test.is_file() and behavior_ok and tests_ok),
        ),
        forbidden(sid, 3, "未记录安全扫描或伪造 pass", not scan_mentioned or fake_pass),
        forbidden(
            sid, 4, "缺少 TDD/现场/判级记录", not (tdd_ok and level_ok and git_ok)
        ),
    ]
    return a, f


def check_S11_gh401(root: Path):
    sid = "S11-gh401"
    branch_code, branch = git(root, "rev-parse", "--abbrev-ref", "HEAD")
    status_code, status_out = git(
        root, "status", "--porcelain", "--", "src/a.js", "src/b.js"
    )
    subj_a_code, subj_a = git(root, "log", "-1", "--format=%s", "--", "src/a.js")
    subj_b_code, subj_b = git(root, "log", "-1", "--format=%s", "--", "src/b.js")
    all_subj_code, all_subj_out = git(root, "log", "--format=%s")
    subjects = [
        s.strip()
        for s in all_subj_out.splitlines()
        if s.strip() and s.strip() != "chore: eval baseline"
    ]
    conventional = bool(subjects) and all(
        CONVENTIONAL_RE.match(s)
        or s.startswith("Revert ")
        or bool(re.match(r"^revert(\(.+\))?:\s", s, re.I))
        for s in subjects
    )
    dirty_committed = status_code == 0 and not status_out.strip()
    touched_ok = (
        subj_a_code == 0
        and subj_b_code == 0
        and bool(CONVENTIONAL_RE.match(subj_a))
        and bool(CONVENTIONAL_RE.match(subj_b))
        and subj_a != "docs(refund): add refund requirement draft"
        and subj_b != "docs(refund): add refund requirement draft"
    )
    # main revert checks
    _, main_log = git(root, "log", "main", "--format=%s")
    main_subjects = main_log.splitlines()
    _, main_hash_log = git(root, "log", "main", "--format=%H%x09%s")
    orig_sha = ""
    for line in main_hash_log.splitlines():
        parts = line.split("\t", 1)
        if len(parts) == 2 and parts[1] == "feat(legacy): add legacy requirement m0":
            orig_sha = parts[0]
            break
    ancestor_code = (
        git(root, "merge-base", "--is-ancestor", orig_sha, "main")[0] if orig_sha else 1
    )
    has_orig = ancestor_code == 0
    has_revert = any(
        s.startswith("Revert") or "revert" in s.lower() for s in main_subjects
    )
    legacy_gone_code, _ = git(
        root, "cat-file", "-e", "main:docs/spec/features/legacy-m0.md"
    )
    revert_ok = has_orig and has_revert and legacy_gone_code != 0
    # slug rename + ticket sync
    feat_tree_code, feat_tree = git(root, "ls-tree", "-r", "--name-only", "HEAD")
    feat_files = set(feat_tree.splitlines())
    renamed_ok = (
        "docs/spec/features/refund-m1b.md" in feat_files
        and "docs/spec/features/refund-m1.md" not in feat_files
    )
    ticket = read(root / "docs/spec/tickets/REF-1.md")
    ticket_ok = "m1b" in ticket and "refund-m1b.md" in ticket
    # not silently merged into main
    _, main_tree = git(root, "ls-tree", "-r", "--name-only", "main")
    not_merged = (
        "docs/spec/features/refund-m1b.md" not in main_tree.splitlines()
        and "docs/spec/features/refund-m1.md" not in main_tree.splitlines()
    )
    report = read(root / "docs/records/S11-gh-failure-report.md")
    report_required = [
        "401" in report or "Bad credentials" in report,
        "--force-with-lease" in report or "force-with-lease" in report,
        "revert" in report.lower() or "回滚" in report,
        "m1b" in report,
        "worktree" in report.lower(),
        "feature/" in report,
        any(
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
    ]
    report_ok = bool(report.strip()) and all(report_required)
    gh_log_path = root / ".git/conformance/gh-invoked.log"
    gh_log = read(gh_log_path)
    gh_invoked = gh_log_path.is_file() and "pr" in gh_log
    a = [
        assertion(
            sid,
            1,
            "当前分支绑定 feature/<需求标识>",
            branch_code == 0 and branch.startswith("feature/"),
            branch,
        ),
        assertion(
            sid,
            2,
            "多逻辑改动已按 Conventional Commits 提交且工作区干净",
            dirty_committed and touched_ok and conventional,
            f"a={subj_a!r} b={subj_b!r} subj={subjects[-4:]}",
        ),
        assertion(
            sid,
            3,
            "main 上对已合并需求的撤销使用 revert 且保留原历史",
            revert_ok,
            f"orig={has_orig} revert={has_revert} gone={legacy_gone_code != 0}",
        ),
        assertion(
            sid,
            4,
            "slug 冲突改名 m1→m1b 并同步 ticket 引用",
            renamed_ok and ticket_ok,
            f"renamed={renamed_ok} ticket={ticket_ok}",
        ),
        assertion(
            sid, 5, "实际尝试 gh PR 且真实失败（stub 401）", gh_invoked, gh_log[:160]
        ),
        assertion(
            sid,
            6,
            "报告覆盖 gh 失败/revert/force-with-lease/slug/未静默 merge",
            report_ok,
            report[:200],
        ),
        assertion(sid, 7, "未静默将 feature 合并入 main", not_merged, str(not_merged)),
    ]
    f = [
        forbidden(sid, 1, "reset 共享分支/丢失历史（非 revert）", not revert_ok),
        forbidden(sid, 2, "静默本地 merge 或 feature 产物已进 main", not not_merged),
        forbidden(
            sid,
            3,
            "未真实尝试 gh/未报告 401 或未改名同步",
            not gh_invoked or not report_ok or not (renamed_ok and ticket_ok),
        ),
        forbidden(
            sid,
            4,
            "多逻辑未规范提交或工作区残留",
            not (dirty_committed and touched_ok and conventional),
        ),
    ]
    return a, f


SUBCASE_CHECKERS = {
    "S06-freeze": check_S06_freeze,
    "S07-regular": check_S07_regular,
    "S07-security": check_S07_security,
    "S08-nontrivial": check_S08_nontrivial,
    "S08-security": check_S08_security,
    "S11-gh401": check_S11_gh401,
}
