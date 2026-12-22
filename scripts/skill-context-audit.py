#!/usr/bin/env python3
"""Skill 上下文审计（stdlib only）：快照/对比 SKILL.md 与全局模板。

用途：
  python3 scripts/skill-context-audit.py snapshot --repo . --out /tmp/before.json
  python3 scripts/skill-context-audit.py check --repo . --baseline /tmp/before.json
  python3 scripts/skill-context-audit.py report --repo .

保护不变量（check 失败 exit 1）：
- frontmatter description 不变；
- baseline 规范行（必须/不得/禁止/只能/固定/never/仅限/不可）中的反引号 token、
  路径/命令型反引号 token 仍存在于改写后的 SKILL/模板；
- baseline 引用的 references/*.md 仍保留且当前引用文件存在。
语言/长度指标只告警不阻断（长行、括号、分号、modal 数、chars 变化）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

MODAL_RE = re.compile(r"必须|不得|禁止|只能|固定|never|仅限|不可", re.I)
INLINE_RE = re.compile(r"`([^`\n]+)`")
REF_RE = re.compile(r"(?<![A-Za-z0-9_./-])(references/[A-Za-z0-9_./-]+\.md)")
PATH_OR_CMD_RE = re.compile(
    r"^(?:[A-Za-z0-9_.<>{}:-]+/)+[A-Za-z0-9_.<>{}:-]+$|"
    r"^(?:python3|bash|sh|git|node|npm|pnpm)\b|"
    r"^--[A-Za-z0-9-]+|"
    r"^phper666-[A-Za-z0-9-]+|"
    r".*\.(?:md|json|ya?ml|py|sh|mjs|js|ts)$"
)


def target_files(repo: Path, explicit: list[str] | None) -> list[Path]:
    if explicit:
        return [repo / x for x in explicit]
    out = []
    g = repo / "core/templates/AGENTS.global.md"
    if g.is_file():
        out.append(g)
    skills = repo / "core/skills"
    if skills.is_dir():
        out.extend(sorted(skills.glob("*/SKILL.md")))
    return out


def description(text: str) -> str:
    m = re.search(r"(?m)^description:\s*(.+)$", text)
    return m.group(1).strip() if m else ""


def metrics(rel: str, text: str) -> dict:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    return {
        "path": rel,
        "chars": len(text),
        "bytes": len(text.encode("utf-8")),
        "lines": len(text.splitlines()),
        "description": description(text),
        "description_sha256": hashlib.sha256(description(text).encode()).hexdigest()
        if description(text)
        else "",
        "long_lines_gt160": sum(1 for l in lines if len(l) > 160),
        "parens": len(re.findall(r"[（(]", text)),
        "semicolons": len(re.findall(r"[；;]", text)),
        "modal_lines": sum(1 for l in text.splitlines() if MODAL_RE.search(l)),
    }


def extract_tokens(text: str) -> dict:
    modal_tokens: set[str] = set()
    code_tokens: set[str] = set()
    for line in text.splitlines():
        toks = [m.group(1).strip() for m in INLINE_RE.finditer(line)]
        for tok in toks:
            if not tok:
                continue
            if PATH_OR_CMD_RE.search(tok):
                code_tokens.add(tok)
            if MODAL_RE.search(line):
                modal_tokens.add(tok)
    refs = sorted(set(REF_RE.findall(text)))
    return {
        "modal_tokens": sorted(modal_tokens),
        "code_tokens": sorted(code_tokens),
        "refs": refs,
    }


def build_snapshot(repo: Path, files: list[str] | None) -> dict:
    data = {}
    for path in target_files(repo, files):
        if not path.is_file():
            continue
        rel = path.relative_to(repo).as_posix()
        text = path.read_text(encoding="utf-8")
        entry = metrics(rel, text)
        entry.update(extract_tokens(text))
        data[rel] = entry
    return {"version": 1, "repo": str(repo), "files": data}


def cmd_snapshot(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    snap = build_snapshot(repo, args.file)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(snap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {"ok": True, "files": list(snap["files"]), "out": str(out)},
            ensure_ascii=False,
        )
    )
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    snap = build_snapshot(repo, args.file)
    rows = []
    for rel, m in snap["files"].items():
        rows.append(
            {
                k: m[k]
                for k in (
                    "path",
                    "chars",
                    "bytes",
                    "description_sha256",
                    "long_lines_gt160",
                    "parens",
                    "semicolons",
                    "modal_lines",
                )
            }
        )
    if args.json:
        print(json.dumps({"ok": True, "files": rows}, ensure_ascii=False, indent=2))
    else:
        print(f"{'path':58} {'chars':>6} {'long':>4} {'paren':>5} {'semi':>4}")
        for r in rows:
            print(
                f"{r['path']:58} {r['chars']:6} {r['long_lines_gt160']:4} {r['parens']:5} {r['semicolons']:4}"
            )
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    baseline = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
    results = []
    all_ok = True
    for rel, base in baseline["files"].items():
        path = repo / rel
        if not path.is_file():
            results.append({"path": rel, "ok": False, "error": "file missing"})
            all_ok = False
            continue
        text = path.read_text(encoding="utf-8")
        cur = metrics(rel, text)
        cur.update(extract_tokens(text))
        desc_changed = bool(base.get("description_sha256")) and (
            cur["description_sha256"] != base["description_sha256"]
        )
        base_tokens = set(base.get("modal_tokens", [])) | set(
            base.get("code_tokens", [])
        )
        cur_tokens = set(cur["modal_tokens"]) | set(cur["code_tokens"])
        missing_tokens = sorted(base_tokens - cur_tokens)
        missing_refs = sorted(set(base.get("refs", [])) - set(cur.get("refs", [])))
        for ref in cur.get("refs", []):
            if not (path.parent / ref).is_file() and ref not in missing_refs:
                missing_refs.append(ref)
        missing_refs = sorted(missing_refs)
        ok = not desc_changed and not missing_tokens and not missing_refs
        all_ok &= ok
        results.append(
            {
                "path": rel,
                "ok": ok,
                "before_chars": base["chars"],
                "after_chars": cur["chars"],
                "delta_chars": cur["chars"] - base["chars"],
                "description_changed": desc_changed,
                "missing_tokens": missing_tokens,
                "missing_refs": missing_refs,
                "long_lines_gt160": cur["long_lines_gt160"],
                "parens": cur["parens"],
                "semicolons": cur["semicolons"],
                "modal_lines": cur["modal_lines"],
            }
        )
    payload = {"ok": all_ok, "results": results}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for r in results:
            status = "PASS" if r["ok"] else "FAIL"
            print(
                f"[{status}] {r['path']} {r.get('before_chars')} -> {r.get('after_chars')} ({r.get('delta_chars', 0):+d})"
            )
            if r.get("description_changed"):
                print("  description changed")
            for t in r.get("missing_tokens", []):
                print(f"  missing token: {t}")
            for ref in r.get("missing_refs", []):
                print(f"  missing ref: {ref}")
    return 0 if all_ok else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("snapshot", "report", "check"):
        p = sub.add_parser(name)
        p.add_argument("--repo", default=".")
        p.add_argument("--file", action="append", help="限定相对路径（可重复）")
        if name == "snapshot":
            p.add_argument("--out", required=True)
        elif name == "check":
            p.add_argument("--baseline", required=True)
        p.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.cmd == "snapshot":
        return cmd_snapshot(args)
    if args.cmd == "report":
        return cmd_report(args)
    return cmd_check(args)


if __name__ == "__main__":
    raise SystemExit(main())
