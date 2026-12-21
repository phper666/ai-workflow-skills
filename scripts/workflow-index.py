#!/usr/bin/env python3
"""工作流文档索引生成/漂移校验（stdlib only）。

扫描单项目根或方案 A 多业务文档仓（workflow.config.json + <business>/docs），
为每个需求聚合共识/契约/Design/QA/记录，生成：
  _index/requirements.json
  _index/README.md

用法：
  python3 scripts/workflow-index.py build --repo <docs-repo> [--scope <business>]
  python3 scripts/workflow-index.py check --repo <docs-repo> [--scope <business>]
退出码：0 成功/无漂移；1 check 发现漂移；2 配置/环境错误。
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys
from pathlib import Path

from workflow_config import ConfigError, load_registry, resolve_scope

CONSENSUS_RE = re.compile(r"^共识-([^-]+)-(.+)\.md$")
VERSION_RE = re.compile(r"(?m)^>\s*版本：\s*v?(\d+\.\d+)")
STATUS_RE = re.compile(r"(?m)^>\s*.*?状态：\s*(\S+)")
DOC_STATUS_RE = re.compile(r"(?m)^\s*[-*]?\s*(?:文档|契约)?状态\s*[:：]\s*([^\s]+)")
RULE_RE = re.compile(r"CON-R-[A-Za-z0-9][A-Za-z0-9_-]*-\d{3}")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore") if path.is_file() else ""


def parse_consensus_req(path: Path) -> dict | None:
    match = CONSENSUS_RE.match(path.name)
    if not match:
        return None
    module, slug = match.group(1), match.group(2)
    text = read_text(path)
    version = VERSION_RE.search(text)
    status = STATUS_RE.search(text)
    return {
        "module": module,
        "slug": slug,
        "consensus_path": path,
        "consensus_version": version.group(1) if version else "",
        "consensus_status": status.group(1) if status else "",
        "rules": sorted(set(RULE_RE.findall(text))),
    }


def doc_status(path: Path) -> str:
    match = DOC_STATUS_RE.search(read_text(path))
    return match.group(1).strip() if match else ""


def scan_business(docs_repo: Path, business_id: str, docs_root: Path, base: Path) -> dict:
    consensus_dir = docs_repo / "docs/spec"
    all_contracts = sorted((docs_repo / "docs/api").glob("*-api-contract.md"))
    all_designs = sorted((docs_repo / "docs/design").glob("*-design.md"))
    all_qa = sorted((docs_repo / "docs/qa").glob("*-test-cases.md"))
    all_records = sorted((docs_repo / "docs/records").glob("*.md"))
    contracts_text = {p: read_text(p) for p in all_contracts}
    designs_text = {p: read_text(p) for p in all_designs}
    qa_text = {p: read_text(p) for p in all_qa}
    records_text = {p: read_text(p) for p in all_records}

    def rel(path: Path) -> str:
        try:
            return path.relative_to(base).as_posix()
        except ValueError:
            return str(path)

    reqs = []
    for path in sorted(consensus_dir.glob("共识-*.md")):
        item = parse_consensus_req(path)
        if not item:
            continue
        filename = path.name
        rule_prefix = f"CON-R-{item['slug']}-"
        needles = (filename, rule_prefix)

        def matches(text: str) -> bool:
            return any(n in text for n in needles)

        c_paths = [p for p, t in contracts_text.items() if matches(t)]
        d_paths = [p for p, t in designs_text.items() if matches(t)]
        q_paths = [p for p, t in qa_text.items() if matches(t)]
        r_paths = [p for p, t in records_text.items() if matches(t)]
        reqs.append(
            {
                "business": business_id,
                "module": item["module"],
                "slug": item["slug"],
                "consensus": {
                    "path": rel(path),
                    "version": item["consensus_version"],
                    "status": item["consensus_status"],
                    "rules": item["rules"],
                },
                "contracts": [
                    {"path": rel(p), "status": doc_status(p)} for p in c_paths
                ],
                "designs": [
                    {"path": rel(p), "status": doc_status(p)} for p in d_paths
                ],
                "qa": [rel(p) for p in q_paths],
                "records": [rel(p) for p in r_paths],
            }
        )
    return {
        "business_id": business_id,
        "docs_root": rel(docs_repo),
        "requirements": reqs,
    }


def render(docs_repo: Path, base: Path, scope: str | None) -> dict:
    registry = load_registry(base)
    businesses: list[dict] = []
    if registry is not None:
        if scope:
            businesses.append(scan_business_for_scope(base, scope))
        else:
            for key in sorted(registry["businesses"]):
                businesses.append(scan_business_for_scope(base, key))
    else:
        effective, info = resolve_scope(base, scope)
        businesses.append(scan_business(effective, info["business_id"], effective, base))
    index = {
        "version": 1,
        "generated_at": _dt.date.today().isoformat(),
        "repo": str(base),
        "scope": scope,
        "businesses": businesses,
    }
    lines = [
        "# 工作流索引（自动生成）",
        "",
        "> 由 `scripts/workflow-index.py build` 生成，禁止人工编辑；`check` 校验漂移。",
        "",
    ]
    for biz in businesses:
        lines.append(f"## 业务：{biz['business_id']}（{biz['docs_root']}）")
        lines.append("")
        if not biz["requirements"]:
            lines.append("（未发现 `docs/spec/共识-*.md` 需求）")
            lines.append("")
            continue
        lines.append(
            "| 模块 | 需求标识 | 共识版本 | 共识状态 | 契约 | Design | QA | 记录 |"
        )
        lines.append("|:--|:--|:--|:--|:--|:--|:--|:--|")
        for req in biz["requirements"]:
            lines.append(
                "| {module} | {slug} | v{version} | {status} | {contracts} | {designs} | {qa} | {records} |".format(
                    module=req["module"],
                    slug=req["slug"],
                    version=req["consensus"]["version"] or "?",
                    status=req["consensus"]["status"] or "?",
                    contracts="<br>".join(
                        f"`{c['path']}` ({c['status'] or '?'})"
                        for c in req["contracts"]
                    )
                    or "缺",
                    designs="<br>".join(
                        f"`{d['path']}` ({d['status'] or '?'})"
                        for d in req["designs"]
                    )
                    or "缺",
                    qa="<br>".join(f"`{q}`" for q in req["qa"]) or "缺",
                    records="<br>".join(f"`{r}`" for r in req["records"]) or "—",
                )
            )
        lines.append("")
    markdown = "\n".join(lines).rstrip() + "\n"
    json_text = json.dumps(index, ensure_ascii=False, indent=2) + "\n"
    return {"index": index, "json": json_text, "markdown": markdown}


def scan_business_for_scope(base: Path, scope: str) -> dict:
    docs_root, info = resolve_scope(base, scope)
    return scan_business(docs_root, info["business_id"], docs_root, base)


def write_index(base: Path, out_dir: str, payload: dict) -> list[Path]:
    target = Path(out_dir)
    if not target.is_absolute():
        target = base / target
    target.mkdir(parents=True, exist_ok=True)
    json_path = target / "requirements.json"
    md_path = target / "README.md"
    json_path.write_text(payload["json"], encoding="utf-8")
    md_path.write_text(payload["markdown"], encoding="utf-8")
    return [json_path, md_path]


def check_index(base: Path, out_dir: str, payload: dict) -> dict:
    target = Path(out_dir)
    if not target.is_absolute():
        target = base / target
    mismatches = []
    for name, expected in (
        ("requirements.json", payload["json"]),
        ("README.md", payload["markdown"]),
    ):
        path = target / name
        if not path.is_file():
            mismatches.append(f"缺少 {path}")
        elif path.read_text(encoding="utf-8") != expected:
            mismatches.append(f"内容漂移 {path}")
    return {"ok": not mismatches, "errors": mismatches}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("build", "check"):
        p = sub.add_parser(cmd)
        p.add_argument("--repo", default=".")
        p.add_argument("--scope", help="方案 A 业务标识/别名")
        p.add_argument("--out-dir", default="_index")
    args = parser.parse_args(argv)
    base = Path(args.repo).resolve()
    if not base.is_dir():
        print(json.dumps({"ok": False, "error": "REPO_NOT_FOUND", "message": str(base)}, ensure_ascii=False, indent=2))
        return 2
    try:
        payload = render(base, base, args.scope)
    except ConfigError as exc:
        print(json.dumps({"ok": False, "error": exc.code, "message": exc.message}, ensure_ascii=False, indent=2))
        return 2
    if args.command == "build":
        paths = write_index(base, args.out_dir, payload)
        print(
            json.dumps(
                {
                    "ok": True,
                    "command": "build",
                    "files": [str(p) for p in paths],
                    "businesses": [b["business_id"] for b in payload["index"]["businesses"]],
                    "requirements": sum(
                        len(b["requirements"]) for b in payload["index"]["businesses"]
                    ),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    result = check_index(base, args.out_dir, payload)
    print(
        json.dumps(
            {
                "ok": result["ok"],
                "command": "check",
                "errors": result["errors"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
