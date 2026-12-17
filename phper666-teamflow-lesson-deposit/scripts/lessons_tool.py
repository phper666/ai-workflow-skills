#!/usr/bin/env python3
"""Lessons registry tool (stdlib only): find / index / lint / refs.

Examples:
  python3 lessons_tool.py find --repo . --module order --text "并发扣库存" \
      --paths src/order/stock.ts --deps better-sqlite3@11 --json
  python3 lessons_tool.py index --repo . [--check]
  python3 lessons_tool.py lint --repo .
  python3 lessons_tool.py refs --repo . --json

Metadata source of truth = YAML frontmatter in docs/lessons/*.md.
Retrieval key = module + tags/keywords; requirement id is provenance only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

SKILL_DIR = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = SKILL_DIR / "references" / "lessons-config.json"
LESSON_DIR_REL = Path("docs/lessons")
ID_RE = re.compile(r"^L-\d{3,}$")
REF_RE = re.compile(r"\bL-\d{3,}\b")
VALID_TYPES = {
    "decision",
    "pattern",
    "pitfall",
    "code-pitfall",
    "domain-rule",
    "test-trap",
}
VALID_STATUS = {"active", "archived"}
PROMOTED_RE = re.compile(r"^(CR-\d+|CQ-S\d+|test:.+|tool:.+)$")
TEXT_SUFFIXES = {
    ".md",
    ".txt",
    ".json",
    ".jsonc",
    ".yaml",
    ".yml",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".py",
    ".go",
    ".java",
    ".rs",
    ".sh",
}


def norm(value: Any) -> str:
    return unicodedata.normalize("NFKC", "" if value is None else str(value)).strip()


def norm_tag(value: Any) -> str:
    return norm(value).lower().replace("_", "-")


def strip_yaml_comment(raw: str) -> str:
    quote = ""
    for idx, ch in enumerate(raw):
        if quote:
            if ch == quote and (idx == 0 or raw[idx - 1] != "\\"):
                quote = ""
        elif ch in "\"'":
            quote = ch
        elif ch == "#" and (idx == 0 or raw[idx - 1].isspace()):
            return raw[:idx].rstrip()
    return raw.rstrip()


def parse_scalar(raw: str) -> Any:
    raw = strip_yaml_comment(raw).strip()
    if not raw:
        return ""
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        if not inner:
            return []
        items: list[str] = []
        cur = ""
        quote = ""
        for ch in inner:
            if quote:
                if ch == quote:
                    quote = ""
                else:
                    cur += ch
            elif ch in "\"'":
                quote = ch
            elif ch == ",":
                items.append(norm(cur))
                cur = ""
            else:
                cur += ch
        items.append(norm(cur))
        return [x for x in items if x != ""]
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        raw = raw[1:-1]
    if raw.lower() in ("null", "~"):
        return ""
    return raw


def parse_frontmatter(text: str) -> tuple[dict[str, Any] | None, str]:
    """Parse the small YAML subset used by lesson frontmatter.

    Supports `key: value`, inline lists `[a, b]`, and one-level nested maps
    (`anchors:\n  files: [...]`). No third-party YAML dependency.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    end = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end = idx
            break
    if end is None:
        return None, text
    fm: dict[str, Any] = {}
    i = 1
    while i < end:
        raw = lines[i]
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        indent = len(raw) - len(raw.lstrip())
        if indent == 0 and ":" in raw:
            key, value = raw.split(":", 1)
            key = key.strip()
            value = strip_yaml_comment(value).strip()
            if value == "":
                nested: dict[str, Any] = {}
                j = i + 1
                while j < end:
                    nraw = lines[j]
                    if not nraw.strip() or nraw.lstrip().startswith("#"):
                        j += 1
                        continue
                    nindent = len(nraw) - len(nraw.lstrip())
                    if nindent <= 0:
                        break
                    if ":" in nraw:
                        nk, nv = nraw.split(":", 1)
                        nested[nk.strip()] = parse_scalar(nv.strip())
                    j += 1
                if nested:
                    fm[key] = nested
                    i = j
                    continue
                fm[key] = ""
                i += 1
                continue
            fm[key] = parse_scalar(value)
        i += 1
    body = "\n".join(lines[end + 1 :]).lstrip("\n")
    return fm, body


def as_list(value: Any) -> list[str]:
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return [norm(x) for x in value if norm(x)]
    return [norm(value)] if norm(value) else []


def load_config(
    repo: Path, config_path: str | None = None, project_config: str | None = None
) -> dict[str, Any]:
    paths: list[Path] = [DEFAULT_CONFIG]
    if config_path:
        paths.append(Path(config_path))
    if project_config:
        paths.append(Path(project_config))
    else:
        candidate = repo / LESSON_DIR_REL / "lessons-config.json"
        if candidate.exists():
            paths.append(candidate)
    tags: list[str] = []
    tag_aliases: dict[str, list[str]] = {}
    module_aliases: dict[str, list[str]] = {}
    for path in paths:
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        for t in data.get("tags", []):
            nt = norm_tag(t)
            if nt and nt not in tags:
                tags.append(nt)
        for tag, aliases in (data.get("tag_aliases") or {}).items():
            key = norm_tag(tag)
            bucket = tag_aliases.setdefault(key, [])
            for alias in aliases:
                a = norm(alias).lower()
                if a and a not in bucket:
                    bucket.append(a)
        for module, aliases in (data.get("module_aliases") or {}).items():
            key = norm(module).lower()
            bucket = module_aliases.setdefault(key, [])
            for alias in aliases:
                a = norm(alias).lower()
                if a and a not in bucket:
                    bucket.append(a)
    return {"tags": tags, "tag_aliases": tag_aliases, "module_aliases": module_aliases}


def normalize_lesson(
    fm: dict[str, Any], body: str, path: Path, repo: Path
) -> dict[str, Any]:
    anchors_raw = fm.get("anchors") if isinstance(fm.get("anchors"), dict) else {}
    anchors = {
        "files": [norm(x).lower() for x in as_list(anchors_raw.get("files"))],
        "symbols": [norm(x).lower() for x in as_list(anchors_raw.get("symbols"))],
        "deps": [norm(x).lower() for x in as_list(anchors_raw.get("deps"))],
        "errors": [norm(x).lower() for x in as_list(anchors_raw.get("errors"))],
    }
    try:
        rel = str(path.relative_to(repo))
    except ValueError:
        rel = str(path)
    return {
        "id": norm(fm.get("id")).upper(),
        "title": norm(fm.get("title")),
        "summary": norm(fm.get("summary")),
        "type": norm(fm.get("type")).lower(),
        "module": norm(fm.get("module")).lower(),
        "tags": [norm_tag(x) for x in as_list(fm.get("tags"))],
        "keywords": [norm(x).lower() for x in as_list(fm.get("keywords"))],
        "applies_to": norm(fm.get("applies_to")),
        "not_applicable": norm(fm.get("not_applicable")),
        "status": norm(fm.get("status")).lower() or "active",
        "born_req": norm(fm.get("born_req")),
        "born_prd": norm(fm.get("born_prd")),
        "promoted_to": [norm(x) for x in as_list(fm.get("promoted_to"))],
        "anchors": anchors,
        "body": body.lower(),
        "raw_fm": fm,
        "path": rel,
    }


def load_lessons(repo: Path) -> tuple[list[dict[str, Any]], list[tuple[Path, str]]]:
    lessons: list[dict[str, Any]] = []
    errors: list[tuple[Path, str]] = []
    folder = repo / LESSON_DIR_REL
    if not folder.exists():
        return lessons, errors
    for path in sorted(folder.glob("*.md")):
        if path.name in ("INDEX.md", "README.md") or path.name.startswith("_"):
            continue
        text = path.read_text(encoding="utf-8")
        fm, body = parse_frontmatter(text)
        if fm is None:
            if "id:" in text[:400] or path.name.endswith("-lesson.md"):
                errors.append((path, "missing/invalid frontmatter"))
            continue
        if not fm.get("id"):
            continue
        lessons.append(normalize_lesson(fm, body, path, repo))
    return lessons, errors


def parse_csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [norm(x).lower() for x in value.split(",") if norm(x)]


def canonical_module(module: str, cfg: dict[str, Any]) -> str:
    m = norm(module).lower()
    if not m:
        return ""
    for canonical, aliases in cfg["module_aliases"].items():
        if m == canonical or m in aliases:
            return canonical
    return m


def build_query(args: argparse.Namespace, cfg: dict[str, Any]) -> dict[str, Any]:
    text = norm(args.text).lower()
    qmodule = canonical_module(args.module or "", cfg)
    if not qmodule:
        for canonical, aliases in cfg["module_aliases"].items():
            if any(a in text for a in aliases):
                qmodule = canonical
                break
    tags: set[str] = set()
    for t in parse_csv(args.tags):
        tags.add(norm_tag(t))
    # Tag matching only: a tag is triggered when the tag name or one of its
    # aliases appears in the query text. Do NOT inject all aliases as scoring
    # terms (that caused false positives, e.g. generic "配置" matching all
    # config-tagged lessons).
    for tag, aliases in cfg["tag_aliases"].items():
        if tag in tags or tag in text or any(a in text for a in aliases):
            tags.add(tag)
    for tag in cfg["tags"]:
        if tag in text:
            tags.add(tag)
    # Only literal tokens from the query text are used for title/summary
    # lexical matching; synonyms live in tags/keywords.
    terms = set(re.findall(r"[a-z0-9][a-z0-9._@/-]{1,}", text))
    return {
        "text": text,
        "module": qmodule,
        "tags": tags,
        "terms": {t for t in terms if len(t) >= 2},
        "paths": parse_csv(args.paths),
        "deps": parse_csv(args.deps),
    }


def score_lesson(
    lesson: dict[str, Any], query: dict[str, Any]
) -> tuple[float, list[str]]:
    score = 0.0
    reasons: list[str] = []

    if query["module"]:
        if lesson["module"] == query["module"]:
            score += 8
            reasons.append(f"module={lesson['module']}")
        else:
            score -= 1

    hit_tags = sorted(set(lesson["tags"]) & query["tags"])
    if hit_tags:
        score += 4 * len(hit_tags)
        reasons.append("tags=" + ",".join(hit_tags))

    title = lesson["title"].lower()
    summary = lesson["summary"].lower()

    exact_keywords: list[str] = []
    partial_keywords: list[str] = []
    for kw in lesson["keywords"]:
        if not kw:
            continue
        if kw in query["text"]:
            exact_keywords.append(kw)
        elif any(len(t) >= 3 and (t in kw or kw in t) for t in query["terms"]):
            partial_keywords.append(kw)
    if exact_keywords:
        score += 4 * min(len(exact_keywords), 4)
        reasons.append("keywords=" + ",".join(exact_keywords[:4]))
    if partial_keywords:
        score += 1 * min(len(partial_keywords), 3)
        reasons.append("keywords~=" + ",".join(partial_keywords[:3]))

    term_hits: list[str] = []
    for term in query["terms"]:
        if len(term) >= 3 and (term in title or term in summary):
            term_hits.append(term)
    if term_hits:
        score += 3 if any(t in title for t in term_hits) else 2
        reasons.append("text=" + ",".join(sorted(term_hits)[:4]))

    anchors = lesson["anchors"]
    # file anchors
    paths = query["paths"]
    if anchors["files"] and paths:
        matched_files = []
        for af in anchors["files"]:
            af_base = Path(af).name
            for qp in paths:
                qp_norm = qp.lower().replace("\\", "/")
                if (
                    qp_norm.endswith(af)
                    or af.endswith(qp_norm)
                    or Path(qp_norm).name == af_base
                ):
                    matched_files.append(af)
        if matched_files:
            score += 6
            reasons.append("anchor.files=" + ",".join(sorted(set(matched_files))[:2]))
    # symbol / error / dep anchors
    symbols = [s for s in anchors["symbols"] if s and s in query["text"]]
    if symbols:
        score += 6
        reasons.append("anchor.symbols=" + ",".join(symbols[:2]))
    errors = [e for e in anchors["errors"] if e and e in query["text"]]
    if errors:
        score += 6
        reasons.append("anchor.errors=" + ",".join(errors[:2]))
    qdeps = query["deps"] + re.findall(r"[a-z0-9._-]+@[0-9][a-z0-9._-]*", query["text"])
    dep_hits = []
    for ad in anchors["deps"]:
        ad_name = ad.split("@", 1)[0]
        for qd in qdeps:
            qd_name = qd.split("@", 1)[0]
            if ad_name == qd_name or (len(ad_name) >= 3 and ad_name in query["text"]):
                dep_hits.append(ad)
                break
    if dep_hits:
        score += 5
        reasons.append("anchor.deps=" + ",".join(sorted(set(dep_hits))[:2]))

    # explicit tag words in query don't need extra; generic query not matching module/tags still can rank via keyword.

    return score, reasons


def cmd_find(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    cfg = load_config(repo, args.config, args.project_config)
    lessons, errors = load_lessons(repo)
    query = build_query(args, cfg)
    scored = []
    for lesson in lessons:
        if lesson["status"] == "archived" and not args.include_archived:
            continue
        score, reasons = score_lesson(lesson, query)
        if score <= 0 or score < args.min_score:
            continue
        scored.append((score, lesson, reasons))
    scored.sort(key=lambda item: (-item[0], item[1]["id"]))
    limit = max(1, args.limit)
    results = []
    for score, lesson, reasons in scored[:limit]:
        results.append(
            {
                "id": lesson["id"],
                "title": lesson["title"],
                "module": lesson["module"],
                "type": lesson["type"],
                "tags": lesson["tags"],
                "summary": lesson["summary"],
                "score": round(score, 2),
                "promoted_to": lesson["promoted_to"],
                "reasons": reasons,
                "path": lesson["path"],
            }
        )
    if args.json:
        print(
            json.dumps(
                {
                    "query": {
                        "text": args.text or "",
                        "module": query["module"],
                        "tags": sorted(query["tags"]),
                        "paths": query["paths"],
                        "deps": query["deps"],
                    },
                    "count": len(results),
                    "results": results,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        if not results:
            print("(no matching active lessons)")
        for i, r in enumerate(results, 1):
            promoted = f" -> {', '.join(r['promoted_to'])}" if r["promoted_to"] else ""
            print(
                f"{i}. [{r['score']:>4}] {r['id']} {r['title']} ({r['module']}/{r['type']}){promoted}"
            )
            print(f"   {r['summary']}")
            if r["reasons"]:
                print(f"   why: {'; '.join(r['reasons'])}")
    if errors and args.verbose:
        for path, error in errors:
            print(f"[warn] {path}: {error}", file=sys.stderr)
    return 0


def escape_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def render_index(lessons: list[dict[str, Any]]) -> str:
    lines = [
        "<!-- GENERATED by phper666-teamflow-lesson-deposit/scripts/lessons_tool.py index; DO NOT EDIT -->",
        "# Lessons Index",
        "",
        "| ID | Module | Type | Tags | Status | Promoted | Summary | File |",
        "|:--|:--|:--|:--|:--|:--|:--|:--|",
    ]
    for lesson in sorted(lessons, key=lambda x: (x["module"], x["id"])):
        promoted = "<br>".join(lesson["promoted_to"])
        lines.append(
            "| {id} | {module} | {type} | {tags} | {status} | {promoted} | {summary} | {path} |".format(
                id=escape_cell(lesson["id"]),
                module=escape_cell(lesson["module"]),
                type=escape_cell(lesson["type"]),
                tags=escape_cell(", ".join(lesson["tags"])),
                status=escape_cell(lesson["status"]),
                promoted=escape_cell(promoted),
                summary=escape_cell(lesson["summary"]),
                path=escape_cell(lesson["path"]),
            )
        )
    return "\n".join(lines) + "\n"


def cmd_index(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    lessons, errors = load_lessons(repo)
    content = render_index(lessons)
    index_path = repo / LESSON_DIR_REL / "INDEX.md"
    if args.check:
        if not index_path.exists():
            print(f"INDEX missing: {index_path}", file=sys.stderr)
            return 1
        current = index_path.read_text(encoding="utf-8")
        if current != content:
            print(
                "INDEX out of date; run: lessons_tool.py index --repo .",
                file=sys.stderr,
            )
            return 1
        print(f"INDEX OK ({len(lessons)} lessons)")
        return 0
    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text(content, encoding="utf-8")
    print(f"wrote {index_path} ({len(lessons)} lessons)")
    for path, error in errors:
        print(f"[warn] {path}: {error}", file=sys.stderr)
    return 0


def cmd_lint(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    cfg = load_config(repo, args.config, args.project_config)
    lessons, errors = load_lessons(repo)
    problems: list[str] = []
    for path, error in errors:
        problems.append(f"{path}: {error}")
    seen_ids: dict[str, str] = {}
    allowed_tags = set(cfg["tags"])
    for lesson in lessons:
        lid = lesson["id"]
        if not ID_RE.match(lid):
            problems.append(f"{lesson['path']}: invalid id {lid!r} (expect L-0001)")
        if lid in seen_ids:
            problems.append(
                f"{lesson['path']}: duplicate id {lid} (also {seen_ids[lid]})"
            )
        seen_ids[lid] = lesson["path"]
        for field in ("title", "summary", "module"):
            if not lesson[field]:
                problems.append(f"{lesson['path']}: missing required field {field}")
        if len(lesson["summary"]) > 240:
            problems.append(f"{lesson['path']}: summary > 240 chars")
        if lesson["type"] not in VALID_TYPES:
            problems.append(f"{lesson['path']}: invalid type {lesson['type']!r}")
        if lesson["status"] not in VALID_STATUS:
            problems.append(f"{lesson['path']}: invalid status {lesson['status']!r}")
        if not lesson["tags"]:
            problems.append(f"{lesson['path']}: tags is empty")
        for tag in lesson["tags"]:
            if allowed_tags and tag not in allowed_tags:
                problems.append(
                    f"{lesson['path']}: tag {tag!r} not in vocabulary "
                    f"(add to lessons-config.json if intentional)"
                )
        for target in lesson["promoted_to"]:
            if not PROMOTED_RE.match(target):
                problems.append(f"{lesson['path']}: invalid promoted_to {target!r}")
        if not lesson["born_req"] or not lesson["born_prd"]:
            problems.append(
                f"{lesson['path']}: born_req/born_prd required (provenance)"
            )
        if not lesson["keywords"]:
            problems.append(
                f"{lesson['path']}: keywords is empty (needed for lexical recall)"
            )
    if problems:
        print(f"LESSONS LINT FAILED ({len(problems)} problem(s)):")
        for p in problems:
            print(" -", p)
        return 1
    print(f"LESSONS LINT OK ({len(lessons)} lessons)")
    return 0


def iter_ref_files(repo: Path):
    skip_dirs = {".git", "node_modules", "docs/lessons", ".opencode", ".idea"}
    for path in repo.rglob("*"):
        if not path.is_file():
            continue
        try:
            rel = path.relative_to(repo)
        except ValueError:
            continue
        rel_str = rel.as_posix()
        if any(rel_str == d or rel_str.startswith(d + "/") for d in skip_dirs):
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        yield path, rel_str


def cmd_refs(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    lessons, _ = load_lessons(repo)
    ids = {lesson["id"] for lesson in lessons}
    counts = {lid: 0 for lid in ids}
    files_hit: dict[str, set[str]] = {lid: set() for lid in ids}
    for path, rel in iter_ref_files(repo):
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for ref in REF_RE.findall(text):
            if ref in counts:
                counts[ref] += 1
                files_hit[ref].add(rel)
    report = [
        {"id": lid, "count": counts[lid], "files": sorted(files_hit[lid])}
        for lid in sorted(counts)
    ]
    if args.json:
        print(json.dumps({"lessons": report}, ensure_ascii=False, indent=2))
    else:
        for item in report:
            print(
                f"{item['id']}: {item['count']} ref(s)"
                + (f" — {', '.join(item['files'][:3])}" if item["files"] else "")
            )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_find = sub.add_parser("find", help="rank relevant lessons")
    p_find.add_argument("--repo", default=".")
    p_find.add_argument("--module", default="")
    p_find.add_argument("--tags", default="")
    p_find.add_argument("--text", default="")
    p_find.add_argument("--paths", default="")
    p_find.add_argument("--deps", default="")
    p_find.add_argument("--limit", type=int, default=10)
    p_find.add_argument("--min-score", type=float, default=5.0)
    p_find.add_argument("--include-archived", action="store_true")
    p_find.add_argument("--json", action="store_true")
    p_find.add_argument("--verbose", action="store_true")
    p_find.add_argument("--config", default="")
    p_find.add_argument("--project-config", default="")
    p_find.set_defaults(func=cmd_find)

    p_index = sub.add_parser("index", help="generate/check docs/lessons/INDEX.md")
    p_index.add_argument("--repo", default=".")
    p_index.add_argument("--check", action="store_true")
    p_index.set_defaults(func=cmd_index)

    p_lint = sub.add_parser("lint", help="validate lesson frontmatter/IDs/tags")
    p_lint.add_argument("--repo", default=".")
    p_lint.add_argument("--config", default="")
    p_lint.add_argument("--project-config", default="")
    p_lint.set_defaults(func=cmd_lint)

    p_refs = sub.add_parser("refs", help="count L-xxxx references outside docs/lessons")
    p_refs.add_argument("--repo", default=".")
    p_refs.add_argument("--json", action="store_true")
    p_refs.set_defaults(func=cmd_refs)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
