#!/usr/bin/env python3
"""轻量工作流度量（确定性，stdlib only）。

从现有产物统计：共识/规则/Q-item 分布、契约/设计/记录/QA 用例/影响清单/lesson、
文档行数 vs 源码/测试行数，以及可选的 workflow-check 证据摘要。

用法：python3 scripts/workflow-metrics.py [--repo .] [--scope <business>] [--code-dir src] [--test-dir tests]
退出码：0 成功；2 参数/环境错误。
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
from pathlib import Path

from workflow_config import ConfigError, resolve_scope

RULE_RE = re.compile(r"CON-R-[A-Za-z0-9][A-Za-z0-9_-]*-\d{3}")
TC_RE = re.compile(r"\bTC-[A-Za-z0-9][A-Za-z0-9_-]*-\d+\b")
STATUS_RE = re.compile(r"^- 状态：\s*(.+)$", re.M)


def text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def count_lines(paths: list[Path]) -> int:
    return sum(len(text(path).splitlines()) for path in paths)


def existing_files(directory: Path, pattern: str = "**/*") -> list[Path]:
    if not directory.is_dir():
        return []
    return sorted(path for path in directory.glob(pattern) if path.is_file())


def collect(
    repo: Path, code_dir: str, test_dir: str, evidence_path: str | None
) -> dict:
    docs = existing_files(repo / "docs", "**/*.md")
    code_files = existing_files(repo / code_dir)
    test_files = existing_files(repo / test_dir)

    rule_ids: set[str] = set()
    for path in sorted((repo / "docs/spec").glob("共识-*.md")):
        rule_ids.update(RULE_RE.findall(text(path)))

    q_items = {
        "total": 0,
        "open": 0,
        "answered": 0,
        "pending_review": 0,
        "closed": 0,
        "other": 0,
    }
    for path in sorted((repo / "docs/spec/q-items").glob("Q-*.md")):
        q_items["total"] += 1
        match = STATUS_RE.search(text(path))
        status = match.group(1).strip() if match else "other"
        if status in q_items:
            q_items[status] += 1
        else:
            q_items["other"] += 1

    qa_cases: set[str] = set()
    for path in sorted((repo / "docs/qa").glob("*.md")):
        qa_cases.update(TC_RE.findall(text(path)))

    doc_lines = count_lines(docs)
    code_lines = count_lines(code_files)
    test_lines = count_lines(test_files)

    metrics = {
        "consensus_docs": len(list((repo / "docs/spec").glob("共识-*.md"))),
        "rules": len(rule_ids),
        "q_items": q_items,
        "contracts": len(list((repo / "docs/api").glob("*-api-contract.md"))),
        "designs": len(list((repo / "docs/design").glob("*-design.md"))),
        "records": len(list((repo / "docs/records").glob("*-record.md"))),
        "qa_cases": len(qa_cases),
        "impact_lists": len(list((repo / "docs/spec").glob("影响清单-*.md"))),
        "lessons": len(list((repo / "docs/lessons").glob("*-lesson.md"))),
        "doc_lines": doc_lines,
        "code_lines": code_lines,
        "test_lines": test_lines,
        "doc_to_code_ratio": round(doc_lines / code_lines, 2) if code_lines else None,
        "test_to_code_ratio": round(test_lines / code_lines, 2) if code_lines else None,
    }

    if evidence_path:
        path = Path(evidence_path)
        if not path.is_absolute():
            path = repo / path
        if path.is_file():
            try:
                report = json.loads(path.read_text(encoding="utf-8"))
                metrics["check_evidence"] = {
                    "path": str(path),
                    "ok": bool(report.get("ok")),
                    "summary": report.get("summary", {}),
                }
            except json.JSONDecodeError:
                metrics["check_evidence"] = {
                    "path": str(path),
                    "ok": False,
                    "error": "invalid JSON",
                }
        else:
            metrics["check_evidence"] = {
                "path": str(path),
                "ok": False,
                "error": "not found",
            }

    return {
        "ok": True,
        "repo": str(repo),
        "generated_at": _dt.date.today().isoformat(),
        "dirs": {"code": code_dir, "tests": test_dir},
        "metrics": metrics,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--scope", help="方案 A 多业务文档仓的业务标识/别名")
    parser.add_argument("--code-dir", default="src")
    parser.add_argument("--test-dir", default="tests")
    parser.add_argument(
        "--check-evidence", help="可选：workflow-check 输出的 JSON 证据路径"
    )
    args = parser.parse_args(argv)
    base_repo = Path(args.repo).resolve()
    if not base_repo.is_dir():
        print(
            json.dumps(
                {"ok": False, "error": f"repo not found: {base_repo}"},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2
    try:
        repo, business = resolve_scope(base_repo, args.scope)
    except ConfigError as exc:
        print(
            json.dumps(
                {"ok": False, "error": exc.code, "message": exc.message},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2
    result = collect(repo, args.code_dir, args.test_dir, args.check_evidence)
    result["business"] = business.get("business_id")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
