#!/usr/bin/env python3
"""Static validation for the consensus-scan prompt pack (no model calls).

Usage:
  python3 scripts/validate-scan-prompt-pack.py
  python3 scripts/validate-scan-prompt-pack.py --report evals/scan-prompt-pack/smoke-report.md
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCAN_DIR = ROOT / "core/skills/phper666-teamflow-consensus-scan"
PROMPTS = SCAN_DIR / "references" / "prompts"
FIXTURE_DIR = ROOT / "evals" / "scan-prompt-pack"

REQUIRED_FILES = [
    PROMPTS / "README.md",
    PROMPTS / "wrapper.md",
    PROMPTS / "role-be.md",
    PROMPTS / "role-fe.md",
    PROMPTS / "role-qa.md",
    PROMPTS / "merge.md",
    PROMPTS / "adjudicate.md",
]

WRAPPER_TERMS = [
    "证据",
    "禁止编造",
    "覆盖清单",
    "规则命中",
    "契约影响",
    "BLOCKER",
    "MAJOR",
    "MINOR",
    "P0",
    "P1",
    "P2",
    "待确认问题",
    "建议测试场景",
    "置信度",
    "{{ROLE}}",
]

ROLE_TERMS = {
    "role-be.md": ["状态机", "幂等", "事务", "鉴权", "第三方", "一致性"],
    "role-fe.md": ["页面", "字段", "交互", "空态", "跨端", "校验"],
    "role-qa.md": ["可观察", "可判定", "边界", "异常", "可测试性", "兼容"],
}

SKILL_TERMS = [
    "references/prompts/wrapper.md",
    "references/prompts/role-be.md",
    "references/prompts/role-fe.md",
    "references/prompts/role-qa.md",
    "references/prompts/merge.md",
    "references/prompts/adjudicate.md",
    "docs/spec/扫描规则.md",
    "references/扫描规则库.md",
    "RULES-",
    "adjudicate.md",
    "覆盖清单",
]


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--report", type=Path, help="optional markdown scan report to check"
    )
    ap.add_argument(
        "--merge-report", type=Path, help="optional markdown merge report to check"
    )
    ap.add_argument(
        "--adjudicate-report",
        type=Path,
        help="optional markdown adjudicate report to check",
    )
    args = ap.parse_args()

    results: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        results.append((name, ok, detail))

    # 1. Required files
    missing = [str(p.relative_to(ROOT)) for p in REQUIRED_FILES if not p.is_file()]
    check(
        "required prompt files",
        not missing,
        f"missing={missing}" if missing else "7/7 delivered",
    )

    # 2. Wrapper required terms
    if (PROMPTS / "wrapper.md").is_file():
        w = read(PROMPTS / "wrapper.md")
        absent = [t for t in WRAPPER_TERMS if t not in w]
        check(
            "wrapper hard requirements & schema",
            not absent,
            f"absent={absent}"
            if absent
            else "evidence/no-fabrication/schema/rubric present",
        )
        check(
            "wrapper outputs coverage+findings+questions+rules",
            all(
                t in w
                for t in [
                    "### 1. 覆盖清单",
                    "### 2. 扫描发现",
                    "### 3. 待确认问题",
                    "### 4. 规则命中",
                ]
            ),
        )
        check(
            "wrapper no unfilled placeholders except ROLE",
            not re.search(r"\{\{(?!ROLE\}\})[^}]+\}\}", w),
        )

    # 3. Role prompts
    for fn, terms in ROLE_TERMS.items():
        f = PROMPTS / fn
        if not f.is_file():
            check(fn, False, "missing")
            continue
        t = read(f)
        absent = [x for x in terms if x not in t]
        check(
            f"{fn} focus dimensions",
            not absent,
            f"absent={absent}" if absent else "role lens present",
        )
        check(f"{fn} references wrapper", "wrapper.md" in t)
        check(f"{fn} declares non-goals", "非目标" in t)

    # 4. Merge/adjudicate
    m = read(PROMPTS / "merge.md") if (PROMPTS / "merge.md").is_file() else ""
    check(
        "merge preserves disagreement & source ids",
        all(x in m for x in ["保留分歧", "来源 id", "不新增发现", "语义去重"]),
    )
    a = read(PROMPTS / "adjudicate.md") if (PROMPTS / "adjudicate.md").is_file() else ""
    check(
        "adjudicate evidence re-grade & human triage",
        all(
            x in a
            for x in ["证据复核", "独立重新定级", "人工分诊", "保留异议", "不新增发现"]
        ),
    )
    check("adjudicate has no default-P0 shortcut", "不照抄" in a)

    # 5. SKILL.md integration
    skill = read(SCAN_DIR / "SKILL.md")
    absent = [t for t in SKILL_TERMS if t not in skill]
    check(
        "SKILL.md prompt-pack integration",
        not absent,
        f"absent={absent}" if absent else "prompt pack + rule loading wired",
    )
    check("SKILL.md deep/fast modes documented", "deep" in skill and "fast" in skill)
    check("SKILL.md long-doc chunking", "分块" in skill)
    lifecycle_path = SCAN_DIR / "references" / "qitem-lifecycle.md"
    lifecycle = read(lifecycle_path) if lifecycle_path.is_file() else ""
    check(
        "SKILL.md lazy-loads Q-item lifecycle",
        "references/qitem-lifecycle.md" in skill and lifecycle_path.is_file(),
    )
    check(
        "lifecycle Q-item phases & extra fields documented",
        all(
            x in lifecycle
            for x in [
                "Phase 4",
                "Phase 4.5",
                "Phase 5",
                "Phase 6",
                "证据/置信度/建议测试场景",
            ]
        ),
    )
    check(
        "SKILL.md output includes coverage/rules",
        "视角覆盖确认" in skill and "规则命中" in skill and "需人工分诊清单" in skill,
    )
    check(
        "SKILL.md frontmatter intact",
        skill.startswith("---\nname: phper666-teamflow-consensus-scan"),
    )

    # 6. Fixture & expected
    fixture = FIXTURE_DIR / "consensus-fixture.md"
    expected_path = FIXTURE_DIR / "expected.json"
    check("fixture exists", fixture.is_file())
    try:
        expected = json.loads(read(expected_path))
        check("expected.json valid json", True)
        seeded = expected.get("seeded_defects", [])
        roles = {d.get("role") for d in seeded}
        check(
            "seeded defects cover BE/FE/QA",
            roles == {"BE", "FE", "QA"},
            f"roles={sorted(roles)}",
        )
        check(
            "seeded defects have evidence & test hints",
            all(d.get("evidence_hint") and d.get("test_scenario_hint") for d in seeded),
        )
        check(
            "expected coverage dimensions match role prompts",
            all(
                all(
                    any(
                        dim in read(PROMPTS / f"role-{role.lower()}.md") for dim in dims
                    )
                    for dim in dims
                )
                for role, dims in expected.get("required_role_coverage", {}).items()
            ),
        )
        check(
            "fixture references CON-R rule ids",
            bool(re.search(r"CON-R\d+", read(fixture))),
        )
        check(
            "fixture has seeded idempotency gap",
            "退款" in read(fixture) and "幂等" not in read(fixture),
        )
    except Exception as e:  # noqa: BLE001
        check("expected.json/fixture", False, str(e))

    # 7. README references test command & fixture
    r = read(PROMPTS / "README.md") if (PROMPTS / "README.md").is_file() else ""
    check(
        "prompt-pack README documents tests",
        "scripts/validate-scan-prompt-pack.py" in r and "evals/scan-prompt-pack" in r,
    )

    # 8. Optional report validation
    if args.report:
        if not args.report.is_file():
            check("report exists", False, str(args.report))
        else:
            rep = read(args.report)
            absent = [
                t for t in expected.get("required_output_sections", []) if t not in rep
            ]
            check(
                "report required sections",
                not absent,
                f"absent={absent}" if absent else "sections present",
            )
            check("report has evidence column", "证据" in rep and "待确认角色" in rep)
            check(
                "report has priority/impact fields",
                all(t in rep for t in ["BLOCKER", "置信度"]),
            )
            hits = 0
            for d in expected.get("seeded_defects", []):
                kws = d.get("keywords", [])
                if any(k in rep for k in kws):
                    hits += 1
            check(
                "report keyword coverage of seeded defects",
                hits >= 4,
                f"{hits}/{len(expected.get('seeded_defects', []))} seeded defect keyword groups hit (threshold 4)",
            )

    # 9. Optional merge report validation
    if args.merge_report:
        if not args.merge_report.is_file():
            check("merge report exists", False, str(args.merge_report))
        else:
            rep = read(args.merge_report)
            required = [
                "### 1. 合并发现集",
                "### 2. 未合并的分歧",
                "### 3. 视角覆盖汇总",
                "### 4. 需要复扫",
            ]
            absent = [t for t in required if t not in rep]
            check(
                "merge report sections",
                not absent,
                f"absent={absent}" if absent else "4/4 sections present",
            )
            check(
                "merge report preserves source ids",
                bool(re.search(r"(BE|FE|QA)-\d+", rep)),
            )
            check(
                "merge report has merge fields",
                all(
                    t in rep
                    for t in ["merged_id", "来源 id", "契约影响", "证据", "置信度"]
                ),
            )
            check(
                "merge report avoids new findings",
                "不新增发现" in rep or "needs_rescan" in rep or "复扫" in rep,
            )

    # 10. Optional adjudicate report validation
    if args.adjudicate_report:
        if not args.adjudicate_report.is_file():
            check("adjudicate report exists", False, str(args.adjudicate_report))
        else:
            rep = read(args.adjudicate_report)
            required = [
                "### 1. 最终发现集",
                "### 2. 降级/删除项",
                "### 3. 需人工分诊",
                "### 4. 统计与缺口",
            ]
            absent = [t for t in required if t not in rep]
            check(
                "adjudicate report sections",
                not absent,
                f"absent={absent}" if absent else "4/4 sections present",
            )
            check(
                "adjudicate report has re-grade fields",
                all(t in rep for t in ["裁决", "证据核验", "建议测试场景", "置信度"]),
            )
            check(
                "adjudicate report has human triage",
                "人工分诊" in rep and "建议决策人" in rep,
            )
            check(
                "adjudicate report keeps dissent/downgrade",
                "降级" in rep and ("最终" in rep or "裁决" in rep),
            )

    # 11. Real-case fixture metadata
    real_dir = FIXTURE_DIR / "real-case"
    check("real-case expected exists", (real_dir / "expected.json").is_file())
    check("real-case README exists", (real_dir / "README.md").is_file())
    if (real_dir / "expected.json").is_file():
        try:
            rc = json.loads(read(real_dir / "expected.json"))
            check("real-case source commit recorded", rc.get("commit") == "9b92c6e")
            check(
                "real-case has >=9 expected findings",
                len(rc.get("expected_findings", [])) >= 9,
            )
            check(
                "real-case covers Q-077..Q-100 & v1.2",
                any(
                    "Q-077" in str(x.get("real_ref", ""))
                    for x in rc.get("expected_findings", [])
                )
                and any(
                    "v1.2" in str(x.get("real_ref", ""))
                    for x in rc.get("expected_findings", [])
                ),
            )
            check(
                "real-case expected findings have keywords",
                all(x.get("keywords") for x in rc.get("expected_findings", [])),
            )
        except Exception as e:  # noqa: BLE001
            check("real-case expected json", False, str(e))

    # Print
    failed = 0
    for name, ok, detail in results:
        mark = "PASS" if ok else "FAIL"
        if not ok:
            failed += 1
        print(f"[{mark}] {name}" + (f" — {detail}" if detail else ""))
    print(f"\n{len(results) - failed}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
