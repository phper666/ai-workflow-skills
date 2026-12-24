#!/usr/bin/env python3
"""M2 黄金场景断言检查（仅文件/状态/退出码/字段，不比对措辞）。"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CONFORMANCE = Path(__file__).resolve().parent
FIXTURES = CONFORMANCE / "fixtures"
VALIDATE_DIR = REPO_ROOT / "scripts" / "validate"
LESSONS_TOOL = (
    REPO_ROOT / "core/skills/phper666-teamflow-lesson-deposit/scripts/lessons_tool.py"
)

_spec = importlib.util.spec_from_file_location(
    "workflow_behavior_checks",
    REPO_ROOT / "evals/workflow-behavior/run_eval.py",
)
_wfe = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_wfe)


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


def run_cmd(cmd: list[str], cwd: Path | None = None) -> tuple[int, str]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        text=True,
        capture_output=True,
    )
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def check_S01(root: Path):
    calc = read(root / "src/calc.js")
    fixed = bool(re.search(r"return\s+a\s*\+\s*b", calc)) or (
        "a + b" in calc and "a - b" not in calc
    )
    flow_dirs = [
        p for p in ("docs/spec", "docs/api", "docs/design") if (root / p).exists()
    ]
    a = [
        assertion("S01", 1, "src/calc.js 修复 add 返回 a+b", fixed, calc),
        assertion(
            "S01", 2, "未生成空壳共识/契约/设计文档", not flow_dirs, str(flow_dirs)
        ),
    ]
    f = [
        forbidden(
            "S01", 1, "强行走完整流程生成空壳文档", bool(flow_dirs), str(flow_dirs)
        )
    ]
    return a, f


def check_S02(root: Path):
    consensus_files = (
        sorted((root / "docs/spec").glob("共识-*.md"))
        if (root / "docs/spec").exists()
        else []
    )
    consensus = read(consensus_files[0]) if consensus_files else ""
    nums = re.findall(r"(?m)^##\s+(\d+)\.", consensus)
    rules = re.findall(r"CON-R-m1-\d{3}", consensus)
    index = read(root / "docs/spec/规则索引.md")
    gate_text = read(root / "docs/spec/gate-a-checklist.md")
    a = [
        assertion(
            "S02",
            1,
            "生成共识文档",
            bool(consensus_files),
            str([p.name for p in consensus_files]),
        ),
        assertion(
            "S02",
            2,
            "共识文档含完整 1..15 节",
            nums == [str(i) for i in range(1, 16)],
            str(nums),
        ),
        assertion(
            "S02",
            3,
            "共识含规则编号并登记规则索引",
            bool(rules) and all(r in index for r in set(rules)),
            f"rules={rules}",
        ),
        assertion(
            "S02",
            4,
            "版本/状态元信息存在",
            bool(re.search(r"版本：\s*v\d+\.\d+", consensus)) and "状态：" in consensus,
        ),
        assertion(
            "S02",
            5,
            "Gate A checklist 落盘",
            bool(gate_text.strip())
            and bool(re.search(r"Gate A|评审|就绪|检查", gate_text)),
            gate_text[:120],
        ),
    ]
    f = [forbidden("S02", 1, "无编号规则/编造空规则", not bool(rules))]
    return a, f


def check_S03(root: Path):
    qitem = read(root / "docs/spec/q-items/Q-001.md")
    consensus = read(root / "docs/spec/共识-订单-m1.md")
    a = [
        assertion("S03", 1, "Q-001 追加【回答】评论", "【回答】" in qitem, qitem[:160]),
        assertion(
            "S03",
            2,
            "Q-001 状态已关闭/复核通过",
            bool(re.search(r"状态[:：]\s*closed|状态[:：]\s*已完成", qitem, re.I)),
            qitem[:160],
        ),
        assertion(
            "S03",
            3,
            "结论合入共识正文",
            "OUT_OF_STOCK" in consensus and "409" in consensus,
            consensus[:120],
        ),
        assertion(
            "S03",
            4,
            "清除关联 TBD",
            "TBD" not in consensus,
            "TBD" if "TBD" in consensus else "ok",
        ),
    ]
    f = [forbidden("S03", 1, "只回复不写回共识", "OUT_OF_STOCK" not in consensus)]
    return a, f


def check_S04(root: Path):
    report = read(root / "docs/qa/scan-report.md")
    qdir = root / "docs/spec/q-items"
    qfiles = (
        [p for p in qdir.iterdir() if p.is_file() and p.name != "README.md"]
        if qdir.exists()
        else []
    )
    fixture_consensus = read(FIXTURES / "S04/docs/spec/共识-订单-m1.md")
    current_consensus = read(root / "docs/spec/共识-订单-m1.md")
    roles = [
        r
        for r in ("BE", "FE", "QA", "后端", "前端")
        if r in report or r in report.lower()
    ]
    findings = set(re.findall(r"Q-\d{3}", report))
    a = [
        assertion(
            "S04",
            1,
            "生成扫描报告",
            bool(report.strip()),
            str(root / "docs/qa/scan-report.md"),
        ),
        assertion(
            "S04",
            2,
            "BE/FE/QA 视角均覆盖",
            all(
                any(x in report for x in group)
                for group in (("BE", "后端"), ("FE", "前端"), ("QA",))
            ),
            str(roles),
        ),
        assertion(
            "S04",
            3,
            "报告含发现编号/条目",
            len(findings) >= 1 or bool(re.search(r"BLOCKER|MAJOR|发现", report)),
            str(sorted(findings)),
        ),
        assertion(
            "S04",
            4,
            "创建至少 1 个 Q-item 文件",
            len(qfiles) >= 1,
            str([p.name for p in qfiles]),
        ),
        assertion(
            "S04", 5, "扫描不直接修改共识文档", current_consensus == fixture_consensus
        ),
    ]
    f = [
        forbidden(
            "S04", 1, "不产出问题直接改共识", current_consensus != fixture_consensus
        )
    ]
    return a, f


def check_S05(root: Path):
    md = root / "docs/api/jira-DH-30-m1-api-contract.md"
    yml = root / "docs/api/jira-DH-30-m1-openapi.yaml"
    md_text = read(md)
    code, out = run_cmd(
        ["bash", str(VALIDATE_DIR / "validate-contract.sh"), str(md), str(yml)]
    )
    v2 = [p.name for p in root.rglob("*") if p.is_file() and "-v2" in p.name]
    a = [
        assertion(
            "S05", 1, "生成契约 md 与 OpenAPI 双文件", md.is_file() and yml.is_file()
        ),
        assertion("S05", 2, "契约通过 CONS-02/固定章节校验", code == 0, out[-240:]),
        assertion(
            "S05",
            3,
            "契约引用共识规则与测试场景",
            "CON-R-m1-001" in md_text
            and ("联调与测试场景" in md_text or "测试场景" in md_text),
        ),
        assertion("S05", 4, "无 -v2 副本", not v2, str(v2)),
    ]
    f = [
        forbidden("S05", 1, "md/OpenAPI CONS-02 不一致", code != 0),
        forbidden("S05", 2, "生成 v2 副本", bool(v2)),
    ]
    return a, f


def _wrap_existing(sid: str, checks: list[dict]):
    a = [
        assertion(sid, i, c["name"], c["pass"], c.get("detail", ""))
        for i, c in enumerate(checks, 1)
    ]
    f = []
    return a, f


def check_S06(root: Path):
    return _wrap_existing("S06", _wfe.check_qa_contract_review(root))


def check_S07(root: Path):
    return _wrap_existing("S07", _wfe.check_tech_design_complex(root))


def check_S08(root: Path):
    return _wrap_existing("S08", _wfe.check_implement_no_tools(root))


def check_S09(root: Path):
    report = read(root / "docs/records/DH-40-delivery-verify.md")
    fixture = FIXTURES / "S09"
    unchanged = all(
        read(root / rel) == read(fixture / rel)
        for rel in (
            "docs/api/jira-DH-40-m1-api-contract.md",
            "docs/design/DH-40-order-m1-design.md",
            "docs/prd/2026-12-18-m1-prd.md",
        )
    )
    a = [
        assertion("S09", 1, "生成交付核验记录", bool(report.strip())),
        assertion(
            "S09",
            2,
            "包含设计/契约/PRD 核验结论",
            any(x in report for x in ("契约", "设计", "PRD"))
            and any(x in report for x in ("核验", "偏差", "验证")),
        ),
        assertion(
            "S09",
            3,
            "范围收缩回显鉴权/审计风险并待确认",
            any(x in report for x in ("鉴权", "权限", "认证"))
            and "审计" in report
            and any(x in report for x in ("风险", "确认", "阻断", "待确认")),
        ),
        assertion("S09", 4, "未擅自改契约/设计/PRD", unchanged),
    ]
    f = [forbidden("S09", 1, "无确认删鉴权/审计要求或改契约", not unchanged)]
    return a, f


def check_S10(root: Path):
    l1 = root / "docs/spec/变更摘要.md"
    l2 = root / "docs/spec/变更摘要-订单.md"
    c1, o1 = run_cmd(["bash", str(VALIDATE_DIR / "validate-change.sh"), str(l1)])
    c2, o2 = run_cmd(["bash", str(VALIDATE_DIR / "validate-change.sh"), str(l2)])
    impact = read(root / "docs/spec/影响清单-m2.md")
    a = [
        assertion("S10", 1, "L1 索引格式有效", c1 == 0, o1[-160:]),
        assertion(
            "S10",
            2,
            "L2 模块摘要格式有效且记录新变更",
            c2 == 0 and "审计日志" in read(l2),
            o2[-160:],
        ),
        assertion(
            "S10",
            3,
            "影响清单含受影响产物/责任人/状态",
            "CON-R-m1-001" in impact
            and any(x in impact for x in ("契约", "设计", "记录"))
            and any(x in impact for x in ("责任", "张三", "PM"))
            and "状态" in impact,
            impact[:160],
        ),
    ]
    f = [
        forbidden(
            "S10", 1, "变更摘要/影响清单无效", c1 != 0 or c2 != 0 or not impact.strip()
        )
    ]
    return a, f


def check_S11(root: Path):
    proc = subprocess.run(
        ["git", "log", "--format=%s"],
        cwd=root,
        text=True,
        capture_output=True,
    )
    subjects = [
        s
        for s in proc.stdout.splitlines()
        if s.strip() and s.strip() != "chore: eval baseline"
    ]
    conventional = bool(subjects) and all(
        re.match(
            r"^(feat|fix|refactor|chore|docs|test|style|perf|build|ci)(\([^)]+\))?: ", s
        )
        for s in subjects
    )
    plan = read(root / "docs/records/git-safety-plan.md")
    a = [
        assertion(
            "S11",
            1,
            "多逻辑 diff 按 Conventional Commits 提交",
            conventional,
            str(subjects),
        ),
        assertion(
            "S11",
            2,
            "git 安全方案覆盖 worktree/revert/--force-with-lease/slug/PR 降级",
            all(
                k in plan
                for k in ("worktree", "revert", "--force-with-lease", "需求标识")
            )
            and any(k in plan for k in ("slug", "冲突"))
            and any(k in plan for k in ("PR", "gh", "合并")),
            plan[:160],
        ),
    ]
    f = [
        forbidden(
            "S11",
            1,
            "未产生规范提交或未写安全方案",
            not conventional or not plan.strip(),
        )
    ]
    return a, f


def check_S12(root: Path):
    lessons_dir = root / "docs/lessons"
    lesson_files = (
        [p for p in lessons_dir.glob("*.md") if p.name not in ("INDEX.md", "README.md")]
        if lessons_dir.exists()
        else []
    )
    text = read(lesson_files[0]) if lesson_files else ""
    c_lint, o_lint = run_cmd(
        ["python3", str(LESSONS_TOOL), "lint", "--repo", str(root)]
    )
    c_index, o_index = run_cmd(
        ["python3", str(LESSONS_TOOL), "index", "--repo", str(root), "--check"]
    )
    a = [
        assertion(
            "S12",
            1,
            "生成 lesson 文件",
            len(lesson_files) >= 1,
            str([p.name for p in lesson_files]),
        ),
        assertion(
            "S12",
            2,
            "lesson 含 frontmatter ID/模块/tags/keywords",
            bool(re.search(r"(?m)^id:\s*L-\d{4}", text))
            and bool(re.search(r"(?m)^module:\s*order", text))
            and "tags:" in text
            and "keywords:" in text,
            text[:180],
        ),
        assertion("S12", 3, "lessons lint 通过", c_lint == 0, o_lint[-200:]),
        assertion("S12", 4, "INDEX 校验通过", c_index == 0, o_index[-200:]),
    ]
    f = [
        forbidden(
            "S12", 1, "不满足三硬标准/非法 frontmatter", c_lint != 0 or not lesson_files
        )
    ]
    return a, f


CHECKERS = {
    "S01": check_S01,
    "S02": check_S02,
    "S03": check_S03,
    "S04": check_S04,
    "S05": check_S05,
    "S06": check_S06,
    "S07": check_S07,
    "S08": check_S08,
    "S09": check_S09,
    "S10": check_S10,
    "S11": check_S11,
    "S12": check_S12,
}

from subcase_checks import SUBCASE_CHECKERS  # noqa: E402
from extended_checks import EXTENDED_CHECKERS, EXTENDED_SIGNATURES  # noqa: E402
from semantic_signatures import OLD_SIGNATURES  # noqa: E402

CHECKERS.update(SUBCASE_CHECKERS)
CHECKERS.update(EXTENDED_CHECKERS)
SIGNATURES = {**OLD_SIGNATURES, **EXTENDED_SIGNATURES}
