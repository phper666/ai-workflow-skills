#!/usr/bin/env python3
"""只读查看工作流阶段（支持单项目/多业务、多需求汇总）。

用法：
  python3 scripts/workflow_status.py --repo <docs-repo> [--business <id|alias>]
      [--slug <需求标识>] [--json]

输出每个需求的阶段、产物/阻塞与下一步建议；支持多个需求/多个业务一次列出。
不修改任何文件，不执行 join/setup，不 commit/push。
退出码：0 成功；1 校验/读取错误；2 用法/环境错误。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from workflow_config import (
    ConfigError,
    load_registry,
    resolve_business,
)

CONSENSUS_RE = re.compile(r"^共识-([^-]+)-(.+)\.md$")
VERSION_RE = re.compile(r"(?m)^>\s*版本：\s*v?(\d+\.\d+)")
STATUS_RE = re.compile(r"(?m)^>\s*.*?状态：\s*(\S+)")
DOC_STATUS_RE = re.compile(r"(?m)^\s*[-*]?\s*(?:文档|契约)?状态\s*[:：]\s*([^\s]+)")
Q_HEADER_RE = re.compile(r"^#\s*\[[^\]]+\]\[([^\]]+)\]\[([^\]]+)\]\[[^\]]+\]")
TICKET_HEADER_RE = re.compile(r"^#\s*\[([^\]]+)\]\[([^\]]+)\]\[([^\]]+)\]")
LINE_FIELD_RE = re.compile(r"^- ([^：:]+)[：:]\s*(.*)$")
FROZEN_VALUES = {"已冻结", "frozen", "冻结"}
PUBLISHED_VALUES = {"已发布", "已冻结", "published", "frozen", "active", "生效"}


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore") if path.is_file() else ""


def doc_status(path: Path) -> str:
    match = DOC_STATUS_RE.search(read_text(path))
    return match.group(1).strip() if match else ""


def rel(path: Path, base: Path) -> str:
    try:
        return path.relative_to(base).as_posix()
    except ValueError:
        return str(path)


def load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def parse_kv_lines(text: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in text.splitlines():
        match = LINE_FIELD_RE.match(line)
        if match and match.group(1).strip() not in fields:
            fields[match.group(1).strip()] = match.group(2).strip()
    return fields


def business_contexts(base: Path, business: str | None) -> list[dict]:
    registry = load_registry(base)
    if registry is None:
        return [resolve_business(base, business=business)]
    if business:
        return [resolve_business(base, business=business)]
    return [
        resolve_business(base, business=key)
        for key in sorted(registry.get("businesses", {}).keys())
    ]


def scan_requirements(base: Path, info: dict) -> list[dict]:
    docs_root = Path(info["docs_root"])
    team = info.get("team_config", {})
    specs = docs_root / "docs/spec"
    inputs_dir = specs / "inputs"
    reqs: dict[str, dict] = {}

    def ensure(slug: str, module: str = "", title: str = "") -> dict:
        if slug not in reqs:
            reqs[slug] = {
                "business": info["business_id"],
                "module": module,
                "slug": slug,
                "title": title,
                "inputs_path": "",
                "input_acceptance": "",
                "ticket_mapping": {},
                "ticket_status": "",
                "consensus": None,
                "q_items": {"open": 0, "pending_review": 0, "p0": 0},
                "contracts": [],
                "designs": [],
                "qa": [],
                "records": [],
                "record_has_impl": False,
                "record_has_verify": False,
            }
        else:
            item = reqs[slug]
            if module and not item["module"]:
                item["module"] = module
            if title and not item["title"]:
                item["title"] = title
        return reqs[slug]

    # 1) inputs/<slug>.json
    for path in sorted(inputs_dir.glob("*.json")) if inputs_dir.is_dir() else []:
        data = load_json(path)
        slug = str(data.get("slug") or path.stem).strip()
        if not slug:
            continue
        item = ensure(slug, str(data.get("module") or ""), str(data.get("title") or ""))
        item["inputs_path"] = rel(path, base)
        acc = data.get("acceptance")
        if isinstance(acc, dict):
            item["input_acceptance"] = str(acc.get("status") or "")
        ticket = data.get("ticket")
        if isinstance(ticket, dict):
            item["ticket_mapping"] = {
                k: ticket.get(k)
                for k in ("platform", "short_id", "canonical_ref", "url")
                if ticket.get(k)
            }

    # 2) consensus files
    for path in sorted(specs.glob("共识-*.md")) if specs.is_dir() else []:
        match = CONSENSUS_RE.match(path.name)
        if not match:
            continue
        module, slug = match.group(1), match.group(2)
        title_match = re.search(r"^#\s+(.+)$", read_text(path), re.M)
        title = title_match.group(1).strip() if title_match else ""
        item = ensure(slug, module, title)
        text = read_text(path)
        version = VERSION_RE.search(text)
        status = STATUS_RE.search(text)
        item["consensus"] = {
            "path": rel(path, base),
            "version": version.group(1) if version else "",
            "status": status.group(1) if status else "",
            "rules": sorted(
                set(re.findall(r"CON-R-[A-Za-z0-9][A-Za-z0-9_-]*-\d{3}", text))
            ),
        }

    # 3) local Q-items
    q_carrier = team.get("q_item") or {}
    if str(q_carrier.get("idType", "")).lower() in {"local-file", "localfile"}:
        qdir = docs_root / str(q_carrier.get("id", "docs/spec/q-items"))
        for path in sorted(qdir.glob("Q-*.md")) if qdir.is_dir() else []:
            text = read_text(path)
            head = Q_HEADER_RE.match(text.splitlines()[0] if text.splitlines() else "")
            if not head:
                continue
            module, slug = head.group(1), head.group(2)
            if slug not in reqs and not (inputs_dir / f"{slug}.json").is_file():
                continue
            item = ensure(slug, module)
            fields = parse_kv_lines(text)
            status = fields.get("状态", "")
            if status == "open":
                item["q_items"]["open"] += 1
            elif status == "pending_review":
                item["q_items"]["pending_review"] += 1
            if fields.get("优先级", "").upper() == "P0" and status not in {
                "closed",
                "answered",
            }:
                item["q_items"]["p0"] += 1

    # 4) local tickets (match by ticket mapping short_id or requirement slug)
    ticket_carrier = team.get("ticket") or {}
    ticket_by_key: dict[str, dict] = {}
    if str(ticket_carrier.get("idType", "")).lower() in {"local-file", "localfile"}:
        tdir = docs_root / str(ticket_carrier.get("id", "docs/spec/tickets"))
        for path in sorted(tdir.glob("T-*.md")) if tdir.is_dir() else []:
            text = read_text(path)
            fields = parse_kv_lines(text)
            lines = text.splitlines()
            head = TICKET_HEADER_RE.match(lines[0] if lines else "")
            key = fields.get("编号") or (head.group(1) if head else path.stem)
            ticket_by_key[key] = {
                "key": key,
                "module": fields.get("模块") or (head.group(2) if head else ""),
                "slug": fields.get("需求标识") or (head.group(3) if head else ""),
                "title": fields.get("标题", ""),
                "status": fields.get("状态", ""),
                "path": rel(path, base),
            }
            slug = fields.get("需求标识") or (head.group(3) if head else "")
            if not slug:
                continue
            if slug not in reqs and not (inputs_dir / f"{slug}.json").is_file():
                continue
            item = ensure(slug, fields.get("模块") or (head.group(2) if head else ""))
            item["ticket_status"] = fields.get("状态", "")
    for item in reqs.values():
        mapping = item.get("ticket_mapping") or {}
        short_id = str(mapping.get("short_id") or "")
        if short_id and short_id in ticket_by_key:
            item["ticket_status"] = ticket_by_key[short_id]["status"]

    # 5) documents: match by consensus filename / rule prefix / slug
    api_dir = docs_root / "docs/api"
    design_dir = docs_root / "docs/design"
    qa_dir = docs_root / "docs/qa"
    record_dir = docs_root / "docs/records"
    contract_files = (
        sorted(api_dir.glob("*-api-contract.md")) if api_dir.is_dir() else []
    )
    design_files = sorted(design_dir.glob("*-design.md")) if design_dir.is_dir() else []
    qa_files = sorted(qa_dir.glob("*-test-cases.md")) if qa_dir.is_dir() else []
    record_files = sorted(record_dir.glob("*.md")) if record_dir.is_dir() else []

    def match_files(
        files: list[Path], item: dict, include_slug: bool = True
    ) -> list[Path]:
        consensus = item.get("consensus") or {}
        needles = []
        if consensus.get("path"):
            needles.append(Path(consensus["path"]).name)
        needles.extend(consensus.get("rules") or [])
        if include_slug:
            needles.append(item["slug"])
        mapping = item.get("ticket_mapping") or {}
        if mapping.get("short_id"):
            needles.append(str(mapping["short_id"]))
        out = []
        for path in files:
            text = read_text(path)
            if any(n and (n in path.name or n in text) for n in needles):
                out.append(path)
        return out

    for item in reqs.values():
        item["contracts"] = [
            {"path": rel(p, base), "status": doc_status(p)}
            for p in match_files(contract_files, item)
        ]
        item["designs"] = [
            {"path": rel(p, base), "status": doc_status(p)}
            for p in match_files(design_files, item)
        ]
        item["qa"] = [rel(p, base) for p in match_files(qa_files, item)]
        recs = match_files(record_files, item)
        item["records"] = [rel(p, base) for p in recs]
        rec_text = "\n".join(read_text(p) for p in recs)
        item["record_has_impl"] = bool(re.search(r"(?m)^#{2,3}\s*实现记录", rec_text))
        item["record_has_verify"] = bool(
            re.search(r"(?m)^#{2,3}\s*核验记录", rec_text)
            or "交付就绪核验" in rec_text
            or "上线验收" in rec_text
        )
    return list(reqs.values())


def classify(req: dict) -> dict:
    consensus = req.get("consensus") or {}
    c_status = str(consensus.get("status") or "")
    contracts = req.get("contracts") or []
    designs = req.get("designs") or []
    c_frozen = any(str(c.get("status", "")).strip() in FROZEN_VALUES for c in contracts)
    d_frozen = any(str(d.get("status", "")).strip() in FROZEN_VALUES for d in designs)
    ticket_status = str(req.get("ticket_status") or "")
    blockers: list[str] = []
    if req["q_items"]["p0"]:
        blockers.append(f"P0 Q-item open={req['q_items']['p0']}")
    if consensus:
        if not c_status or c_status not in PUBLISHED_VALUES:
            blockers.append(f"共识状态未发布（{c_status or '未知'}）")
    elif req.get("inputs_path"):
        blockers.append("缺共识文档")
    if not contracts or not c_frozen:
        blockers.append("契约缺失/未冻结")
    if not designs or not d_frozen:
        blockers.append("Design 缺失/未冻结")
    if not req.get("qa"):
        blockers.append("缺 QA 用例矩阵")

    if ticket_status in {"Done", "Closed"}:
        stage = "已完成（Done）"
        nxt = "无；需要回滚按 git-rollback"
    elif ticket_status == "Verify" or req.get("record_has_verify"):
        stage = "交付就绪核验 / 上线验收（Verify）"
        nxt = "按 story-to-contract 做交付就绪核验/上线验收，确认后人工关单"
    elif (
        req.get("records")
        or req.get("record_has_impl")
        or ticket_status == "In Progress"
    ):
        stage = "实现阶段"
        nxt = "读 record/Design/契约/QA，继续 implement-discipline 实现与测试"
    elif contracts or designs or req.get("qa"):
        stage = "契约 / Design 阶段"
        nxt = "补齐并冻结契约（story-to-contract）与 Design（tech-design）"
    elif consensus:
        stage = "共识 / 扫描阶段"
        nxt = "consensus-scan 扫描/闭环 Q-item；发布共识基线"
    elif req.get("inputs_path"):
        stage = "需求输入 / 待建共识"
        nxt = "consensus-doc 建立共识文档"
    else:
        stage = "未开始"
        nxt = "先补 inputs/<slug>.json 与需求输入"
    return {**req, "stage": stage, "next": nxt, "blockers": blockers}


def collect(base: Path, business: str | None, slug: str | None) -> dict:
    businesses = []
    for info in business_contexts(base, business):
        reqs = [classify(item) for item in scan_requirements(base, info)]
        if slug:
            reqs = [r for r in reqs if r["slug"] == slug]
        businesses.append(
            {
                "business_id": info["business_id"],
                "display_name": info.get("display_name") or info["business_id"],
                "docs_root": str(info["docs_root"]),
                "requirements": sorted(reqs, key=lambda r: (r["slug"], r["module"])),
            }
        )
    local_store_path = base / ".workflow/local-repos.json"
    local_store = load_json(local_store_path) if local_store_path.is_file() else {}
    return {
        "ok": True,
        "repo": str(base),
        "businesses": businesses,
        "local_bindings": local_store.get("businesses", {})
        if isinstance(local_store, dict)
        else {},
    }


def markdown_report(payload: dict) -> str:
    lines = [f"# 工作流阶段状态（{payload['repo']}）", ""]
    if not payload["local_bindings"]:
        lines += [
            "> 本机未发现 `.workflow/local-repos.json` 绑定；新机器/未绑定请先 `/workflow-join`（不重跑 workflow-setup）。",
            "",
        ]
    for biz in payload["businesses"]:
        name = biz.get("display_name") or biz["business_id"]
        label = biz["business_id"] if name == biz["business_id"] else f"{biz['business_id']} / {name}"
        lines.append(f"## 业务：{label}（{biz['docs_root']}）")
        lines.append("")
        if not biz["requirements"]:
            lines.append("（未发现需求：无 docs/spec/inputs/*.json 或 共识-*.md）")
            lines.append("")
            continue
        lines.append("| 业务 | 模块 | 需求标识 | 标题 | 阶段 | 阻塞 | 下一步 |")
        lines.append("|:--|:--|:--|:--|:--|:--|:--|")
        for req in biz["requirements"]:
            lines.append(
                "| {business} | {module} | {slug} | {title} | {stage} | {blockers} | {next} |".format(
                    business=req.get("business") or biz["business_id"],
                    module=req["module"] or "—",
                    slug=req["slug"],
                    title=req["title"] or "—",
                    stage=req["stage"],
                    blockers="; ".join(req["blockers"]) or "—",
                    next=req["next"],
                )
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".", help="文档仓目录")
    parser.add_argument("--business", help="多业务标识/别名（省略列出全部业务）")
    parser.add_argument("--slug", help="只查看指定需求标识")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args(argv)
    try:
        base = Path(args.repo).resolve()
        if not base.is_dir():
            raise ConfigError("REPO_NOT_FOUND", f"文档仓不存在: {base}")
        payload = collect(base, args.business, args.slug)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(markdown_report(payload), end="")
        return 0
    except ConfigError as exc:
        if args.json:
            print(
                json.dumps(
                    {"ok": False, "error": exc.code, "message": exc.message},
                    ensure_ascii=False,
                )
            )
        else:
            print(f"FAIL {exc.code}: {exc.message}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
