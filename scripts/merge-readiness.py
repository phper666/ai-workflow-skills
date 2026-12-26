#!/usr/bin/env python3
"""PR 合并前确定性门禁（顺序 B：交付就绪核验）。

检查当前 feature/<需求标识> 分支的交付就绪证据：
- Design Review 文档存在、通过 validate-design、状态 frozen
- 契约文档存在、通过 validate-contract、状态已冻结
- QA 用例矩阵存在、已定稿/契约已冻结、含 TC 与覆盖矩阵（不要求执行）
- 实现记录通过 validate-record 且含「交付就绪核验」通过结论

用法:
  python3 scripts/merge-readiness.py [--repo .] [--scope <business>]
  python3 scripts/merge-readiness.py --branch feature/<slug> [--slug <slug>]

退出码：0 通过或非 feature 分支跳过；1 门禁未通过；2 用法/配置/git 错误。
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(SCRIPT_DIR / "validate"))

from workflow_config import ConfigError, resolve_scope  # noqa: E402
from validate_lib import (  # noqa: E402
    validate_contract,
    validate_design,
    validate_record,
)


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
    )


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def token_match(name: str, slug: str) -> bool:
    return bool(re.search(rf"(^|[-_]){re.escape(slug)}([-_]|\.)", name))


def matches_doc(path: Path, slug: str) -> bool:
    if token_match(path.name, slug):
        return True
    text = read(path)
    if re.search(rf"需求标识\s*[:：][^\n]*{re.escape(slug)}", text):
        return True
    if f"TC-{slug}-" in text:
        return True
    return False


def find_docs(
    docs_dir: Path, subdir: str, patterns: tuple[str, ...], slug: str
) -> list[Path]:
    base = docs_dir / subdir
    if not base.is_dir():
        return []
    found: list[Path] = []
    for pattern in patterns:
        found.extend(base.glob(pattern))
    return sorted(p for p in set(found) if p.is_file() and matches_doc(p, slug))


def design_status(text: str) -> str:
    match = re.search(
        r"(?m)^\s*>?\s*[-*]?\s*(?:文档)?状态\s*[:：]\s*([A-Za-z_]+)", text
    )
    return match.group(1).lower() if match else ""


def contract_status(text: str) -> str:
    match = re.search(r"(?m)^\s*[-*]?\s*(?:契约)?状态\s*[:：]\s*(\S+)", text)
    return match.group(1) if match else ""


def readiness_conclusion(text: str) -> str | None:
    """只解析「交付就绪核验」所在小节，避免合并后 QA 验收统计（FAIL=0 等）污染结论。"""
    match = re.search(r"(?m)^#{2,4}\s+[^\n]*交付就绪核验[^\n]*$", text)
    if match:
        start = match.start()
        tail = re.search(r"(?m)^#{2,4}\s+", text[match.end() :])
        snippet = text[start : match.end() + tail.start()] if tail else text[start:]
    else:
        idx = text.find("交付就绪核验")
        if idx < 0:
            return None
        snippet = text[idx : idx + 1200]
    fail_pattern = (
        r"(不通过|未通过|阻断|失败|"
        r"\bFAIL\b(?!\s*[=:]\s*0)|\bBLOCKED\b(?!\s*[=:]\s*0))"
    )
    if re.search(fail_pattern, snippet, re.IGNORECASE):
        return "fail"
    if re.search(r"(结论\s*[:：]\s*(?:通过|PASS|pass)|交付就绪[^\n]*通过)", snippet):
        return "pass"
    return None


def check_design(docs_dir: Path, slug: str) -> dict:
    candidates = find_docs(docs_dir, "design", ("*-design.md",), slug)
    errors: list[str] = []
    valid_path: str | None = None
    for path in candidates:
        violations = validate_design(path)
        if violations:
            errors.append(
                f"{path.relative_to(docs_dir.parent)}: "
                + "; ".join(f"{v['code']}={v['message']}" for v in violations[:4])
            )
            continue
        if design_status(read(path)) != "frozen":
            errors.append(f"{path.relative_to(docs_dir.parent)}: 状态不是 frozen")
            continue
        valid_path = str(path.relative_to(docs_dir.parent))
        break
    if not candidates:
        errors.append("缺少 design 文档（docs/design/*-<slug>-design.md）")
    return {
        "ok": valid_path is not None,
        "path": valid_path,
        "errors": errors if valid_path is None else [],
    }


def check_contract(docs_dir: Path, slug: str) -> dict:
    candidates = find_docs(docs_dir, "api", ("*-api-contract.md",), slug)
    errors: list[str] = []
    valid_path: str | None = None
    for path in candidates:
        base = path.name[: -len("-api-contract.md")]
        yaml_path = next(
            (
                p
                for p in (
                    path.with_name(f"{base}-openapi.yaml"),
                    path.with_suffix(".yaml"),
                )
                if p.is_file()
            ),
            None,
        )
        violations = validate_contract(path, yaml_path)
        if violations:
            errors.append(
                f"{path.relative_to(docs_dir.parent)}: "
                + "; ".join(f"{v['code']}={v['message']}" for v in violations[:4])
            )
            continue
        if contract_status(read(path)) != "已冻结":
            errors.append(f"{path.relative_to(docs_dir.parent)}: 状态不是 已冻结")
            continue
        valid_path = str(path.relative_to(docs_dir.parent))
        break
    if not candidates:
        errors.append("缺少契约文档（docs/api/*-<slug>-api-contract.md）")
    return {
        "ok": valid_path is not None,
        "path": valid_path,
        "errors": errors if valid_path is None else [],
    }


def check_qa(docs_dir: Path, slug: str) -> dict:
    candidates = find_docs(docs_dir, "qa", ("*-test-cases.md",), slug)
    errors: list[str] = []
    valid_path: str | None = None
    for path in candidates:
        text = read(path)
        problems: list[str] = []
        if not re.search(rf"TC-{re.escape(slug)}-\d+", text) and "TC-" not in text:
            problems.append("缺少 TC- 用例")
        if "覆盖矩阵" not in text and "覆盖" not in text:
            problems.append("缺少覆盖矩阵/覆盖说明")
        frozen_line = re.search(r"(?m)^\s*[-*]?\s*契约冻结状态\s*[:：]\s*(\S+)", text)
        if frozen_line and frozen_line.group(1) != "已冻结":
            problems.append(f"契约冻结状态不是 已冻结（{frozen_line.group(1)}）")
        elif not ("已冻结" in text or "定稿" in text or "已执行" in text):
            # 合并后 QA 回写可能把状态从「已定稿」改为「已执行」，契约冻结由 check_contract 单独把关
            problems.append("QA 矩阵未标记定稿/契约已冻结/已执行")
        if problems:
            errors.append(
                f"{path.relative_to(docs_dir.parent)}: " + "; ".join(problems)
            )
            continue
        valid_path = str(path.relative_to(docs_dir.parent))
        break
    if not candidates:
        errors.append("缺少 QA 用例矩阵（docs/qa/*<slug>*-test-cases.md）")
    return {
        "ok": valid_path is not None,
        "path": valid_path,
        "errors": errors if valid_path is None else [],
    }


def check_record(docs_dir: Path, slug: str) -> dict:
    candidates = find_docs(
        docs_dir,
        "records",
        ("*-record.md", "*-delivery-verify.md"),
        slug,
    )
    errors: list[str] = []
    valid_path: str | None = None
    for path in candidates:
        violations = validate_record(path)
        if violations:
            errors.append(
                f"{path.relative_to(docs_dir.parent)}: "
                + "; ".join(f"{v['code']}={v['message']}" for v in violations[:4])
            )
            continue
        verdict = readiness_conclusion(read(path))
        if verdict != "pass":
            errors.append(
                f"{path.relative_to(docs_dir.parent)}: 缺少通过的「交付就绪核验（合并前）」结论"
            )
            continue
        valid_path = str(path.relative_to(docs_dir.parent))
        break
    if not candidates:
        errors.append("缺少实现/核验记录（docs/records/*<slug>*-record.md）")
    return {
        "ok": valid_path is not None,
        "path": valid_path,
        "errors": errors if valid_path is None else [],
    }


def run_gate(repo: Path, branch: str, slug: str | None, docs_dir: Path) -> dict:
    effective_slug = slug
    applicable = True
    if not effective_slug:
        if branch.startswith("feature/"):
            effective_slug = branch[len("feature/") :]
        else:
            applicable = False
    if not applicable:
        return {
            "ok": True,
            "applicable": False,
            "branch": branch,
            "reason": "非 feature/<需求标识> 分支，跳过交付就绪门禁（fix/hotfix 由 bugfix 证据门禁负责）",
            "issues": [],
        }
    if not effective_slug or "/" in effective_slug:
        raise ValueError("无法解析需求标识；请使用 --slug <slug>")

    checks = {
        "design": check_design(docs_dir, effective_slug),
        "contract": check_contract(docs_dir, effective_slug),
        "qa": check_qa(docs_dir, effective_slug),
        "record": check_record(docs_dir, effective_slug),
    }
    issues = [
        f"{name}: {message}"
        for name, result in checks.items()
        for message in result["errors"]
    ]
    return {
        "ok": not issues,
        "applicable": True,
        "branch": branch,
        "slug": effective_slug,
        "docs_dir": str(docs_dir),
        "checks": checks,
        "issues": issues,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--scope", help="方案 A 多业务文档仓的业务标识/别名")
    parser.add_argument("--branch", help="分支名（默认当前 git 分支）")
    parser.add_argument("--slug", help="需求标识（默认从 feature/<slug> 解析）")
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        print(
            json.dumps(
                {"ok": False, "error": f"repo not found: {repo}"},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2
    try:
        branch = args.branch
        if not branch:
            proc = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
            if proc.returncode != 0:
                raise ValueError(proc.stderr.strip() or "无法读取当前分支")
            branch = proc.stdout.strip()
        if branch == "HEAD" and not args.slug:
            raise ValueError(
                "detached HEAD：请传 --slug <需求标识> 或 --branch feature/<slug>"
            )
        if args.scope or (repo / "workflow.config.json").is_file():
            docs_root, _ = resolve_scope(repo, args.scope)
            rel = docs_root.relative_to(repo).as_posix()
            docs_prefix = "docs" if rel == "." else f"{rel}/docs"
        else:
            docs_prefix = "docs"
        result = run_gate(repo, branch, args.slug, repo / docs_prefix)
        result["docs_prefix"] = docs_prefix
    except (ConfigError, ValueError) as exc:
        message = exc.message if isinstance(exc, ConfigError) else str(exc)
        code = exc.code if isinstance(exc, ConfigError) else "USAGE_ERROR"
        print(
            json.dumps(
                {"ok": False, "error": code, "message": message},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
