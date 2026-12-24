#!/usr/bin/env python3
"""模板复制 provenance 与漂移检测（stdlib only）。

目标：workflow-setup 复制到项目的模板带来源/版本/hash 标记；源模板更新后
可检测下游副本漂移，更新时只覆盖未改动副本，绝不覆盖用户定制/旧版无标记文件。

模板源需首行包含（或由 TEMPLATE_REGISTRY 推断）：
  <!-- ai-workflow-template: id=<id>; version=<version> -->
复制出的目标文件首行写入 provenance：
  <!-- ai-workflow-template-provenance: id=<id>; version=<version>; source=<path>; source_sha256=<sha>; copied_at=<date> -->

用法：
  python3 template_sync.py check --repo <project> [--templates-dir <dir>] [--strict]
  python3 template_sync.py update --repo <project> [--templates-dir <dir>] [--confirm]
  python3 template_sync.py seed --template <id> --dest <path> [--templates-dir <dir>] [--confirm]
  python3 template_sync.py adopt --repo <project> [--path <relfile>] [--templates-dir <dir>] [--confirm]

退出码：
  check: 0（默认）或 --strict 且有 outdated/outdated_customized/missing_source 时 1
  update/seed: 0 成功；1 冲突/失败；2 用法/环境错误
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

# script: core/skills/<skill>/scripts/template_sync.py
DEFAULT_TEMPLATES_DIR = Path(__file__).resolve().parents[3] / "templates"

TEMPLATE_REGISTRY = {
    "代码质量标准模板.md": {
        "id": "code-quality-standard",
        "dest_name": "代码质量标准.md",
        "dest_hint": "docs/quality/代码质量标准.md",
    },
    "代码审查清单模板.md": {
        "id": "code-quality-checklist",
        "dest_name": "代码审查清单.md",
        "dest_hint": "docs/quality/代码审查清单.md",
    },
    "后端开发规范模板.md": {
        "id": "backend-development-conventions",
        "dest_name": "backend-development-conventions.md",
        "dest_hint": "docs/development/backend-development-conventions.md",
    },
    "前端开发规范模板.md": {
        "id": "frontend-development-conventions",
        "dest_name": "frontend-development-conventions.md",
        "dest_hint": "docs/development/frontend-development-conventions.md",
    },
}

TEMPLATE_META_RE = re.compile(
    r"^\s*<!--\s*ai-workflow-template:\s*(.*?)\s*-->\s*$", re.M
)
PROVENANCE_RE = re.compile(
    r"^<!--\s*ai-workflow-template-provenance:\s*(.*?)\s*-->\r?\n?",
    re.S,
)
DRIFT_STATUSES = {"outdated", "outdated_customized", "missing_source"}
SKIP_DIRS = {".git", "node_modules", ".workflow", ".venv", "dist", "build"}


def parse_kv(raw: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for part in raw.split(";"):
        if "=" not in part:
            continue
        key, value = part.split("=", 1)
        key = key.strip()
        if key:
            out[key] = value.strip()
    return out


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_templates(templates_dir: Path) -> dict[str, dict]:
    """返回 {template_id: {...}}；源文件缺失时仍保留 registry 条目。"""
    out: dict[str, dict] = {}
    for filename, spec in TEMPLATE_REGISTRY.items():
        source = templates_dir / filename
        template_id = spec["id"]
        if not source.is_file():
            out[template_id] = {
                "id": template_id,
                "filename": filename,
                "dest_name": spec["dest_name"],
                "source": source,
                "exists": False,
                "version": "missing",
                "sha256": "",
                "text": "",
            }
            continue
        text = source.read_text(encoding="utf-8")
        meta_match = TEMPLATE_META_RE.search(text)
        meta = parse_kv(meta_match.group(1)) if meta_match else {}
        out[template_id] = {
            "id": meta.get("id", template_id),
            "filename": filename,
            "dest_name": spec["dest_name"],
            "source": source,
            "exists": True,
            "version": meta.get("version", "0"),
            "sha256": sha256_text(text),
            "text": text,
        }
    return out


def template_by_ref(templates: dict[str, dict], ref: str) -> dict | None:
    if ref in templates:
        return templates[ref]
    for info in templates.values():
        if info["filename"] == ref or info["dest_name"] == ref:
            return info
    return None


def provenance_line(
    info: dict, templates_dir: Path, copied_at: str | None = None
) -> str:
    try:
        rel_source = (
            info["source"].resolve().relative_to(templates_dir.resolve().parent.parent).as_posix()
        )
    except ValueError:
        rel_source = info["source"].name
    copied_at = copied_at or date.today().isoformat()
    return (
        "<!-- ai-workflow-template-provenance: "
        f"id={info['id']}; version={info['version']}; "
        f"source={rel_source}; source_sha256={info['sha256']}; copied_at={copied_at} -->\n"
    )


def render_copy(
    template_id: str, templates_dir: Path, copied_at: str | None = None
) -> str:
    templates = load_templates(templates_dir)
    info = template_by_ref(templates, template_id)
    if not info or not info["exists"]:
        raise FileNotFoundError(f"template not found: {template_id} in {templates_dir}")
    return provenance_line(info, templates_dir, copied_at) + info["text"]


def normalize_for_compare(text: str) -> str:
    lines = text.replace("\r\n", "\n").splitlines()
    lines = [l.strip() for l in lines if not TEMPLATE_META_RE.match(l.strip())]
    return "\n".join(lines).strip()


def strip_provenance(text: str) -> tuple[dict[str, str] | None, str]:
    match = PROVENANCE_RE.match(text)
    if not match:
        return None, text
    return parse_kv(match.group(1)), text[match.end() :]


def _iter_target_files(repo: Path, dest_names: set[str]) -> list[Path]:
    found: set[Path] = set()
    for name in dest_names:
        for path in repo.rglob(name):
            if not path.is_file():
                continue
            if any(part in SKIP_DIRS for part in path.relative_to(repo).parts):
                continue
            found.add(path.resolve())
    return sorted(found)


def _guess_template_id(path: Path, templates: dict[str, dict]) -> str | None:
    for info in templates.values():
        if info["dest_name"] == path.name:
            return info["id"]
    return None


def scan_repo(repo: Path, templates_dir: Path) -> list[dict]:
    repo = repo.resolve()
    templates = load_templates(templates_dir)
    dest_names = {info["dest_name"] for info in templates.values()}
    entries: list[dict] = []
    for path in _iter_target_files(repo, dest_names):
        text = path.read_text(encoding="utf-8", errors="replace")
        prov, body = strip_provenance(text)
        rel = path.relative_to(repo).as_posix()
        if prov is None:
            entries.append(
                {
                    "path": rel,
                    "status": "unmanaged",
                    "template_id": _guess_template_id(path, templates),
                    "reason": "missing provenance marker (legacy/manual copy)",
                }
            )
            continue
        recorded_id = prov.get("id", "")
        recorded_sha = prov.get("source_sha256", "")
        info = templates.get(recorded_id)
        if info is None:
            # fallback：provenance id 与当前 registry 不一致时按目标名匹配
            info = next(
                (i for i in templates.values() if i["dest_name"] == path.name), None
            )
        if info is None:
            entries.append(
                {
                    "path": rel,
                    "status": "missing_source",
                    "template_id": recorded_id or None,
                    "version_recorded": prov.get("version"),
                    "reason": "template id not in registry",
                }
            )
            continue
        if not info["exists"]:
            entries.append(
                {
                    "path": rel,
                    "status": "missing_source",
                    "template_id": info["id"],
                    "version_recorded": prov.get("version"),
                    "reason": f"source template missing: {info['source']}",
                }
            )
            continue
        source_changed = info["sha256"] != recorded_sha
        local_body_sha = sha256_text(body)
        customized = local_body_sha != recorded_sha
        if not source_changed and not customized:
            status = "up_to_date"
        elif source_changed and not customized:
            status = "outdated"
        elif not source_changed and customized:
            status = "customized"
        else:
            status = "outdated_customized"
        entries.append(
            {
                "path": rel,
                "status": status,
                "template_id": info["id"],
                "version_recorded": prov.get("version"),
                "version_current": info["version"],
                "source": prov.get("source"),
                "source_sha256_recorded": recorded_sha,
                "source_sha256_current": info["sha256"],
                "customized": customized,
            }
        )
    return entries


def report(entries: list[dict]) -> dict:
    summary: dict[str, int] = {}
    for entry in entries:
        summary[entry["status"]] = summary.get(entry["status"], 0) + 1
    drift = [e for e in entries if e["status"] in DRIFT_STATUSES]
    return {
        "ok": not drift,
        "summary": summary,
        "drift": drift,
        "entries": entries,
    }


def cmd_check(args: argparse.Namespace) -> int:
    templates_dir = Path(args.templates_dir)
    repo = Path(args.repo)
    entries = scan_repo(repo, templates_dir)
    payload = report(entries)
    payload["templates_dir"] = str(templates_dir)
    payload["repo"] = str(repo)
    if args.strict and payload["drift"]:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def cmd_update(args: argparse.Namespace) -> int:
    templates_dir = Path(args.templates_dir)
    repo = Path(args.repo)
    templates = load_templates(templates_dir)
    entries = scan_repo(repo, templates_dir)
    actions: list[dict] = []
    changed = False
    for entry in entries:
        status = entry["status"]
        if status == "outdated":
            template_id = entry["template_id"]
            if args.confirm:
                text = render_copy(template_id, templates_dir)
                (repo / entry["path"]).write_text(text, encoding="utf-8")
                actions.append(
                    {
                        "path": entry["path"],
                        "action": "updated",
                        "template_id": template_id,
                    }
                )
                changed = True
            else:
                actions.append(
                    {
                        "path": entry["path"],
                        "action": "would_update",
                        "template_id": template_id,
                    }
                )
        elif status == "outdated_customized":
            actions.append(
                {
                    "path": entry["path"],
                    "action": "conflict_customized",
                    "template_id": entry["template_id"],
                    "reason": "local file modified; refuse to overwrite",
                }
            )
        elif status == "unmanaged":
            actions.append(
                {
                    "path": entry["path"],
                    "action": "skip_unmanaged",
                    "reason": "no provenance marker",
                }
            )
        elif status == "missing_source":
            actions.append(
                {
                    "path": entry["path"],
                    "action": "skip_missing_source",
                    "template_id": entry.get("template_id"),
                }
            )
        elif status == "customized":
            actions.append({"path": entry["path"], "action": "unchanged_customized"})
        else:
            actions.append({"path": entry["path"], "action": "unchanged"})
    payload = {
        "ok": not any(
            a["action"] in {"conflict_customized", "skip_missing_source"}
            for a in actions
        ),
        "repo": str(repo),
        "templates_dir": str(templates_dir),
        "applied": bool(args.confirm),
        "changed": changed,
        "actions": actions,
        "entries": entries,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["ok"] else 1


def cmd_seed(args: argparse.Namespace) -> int:
    templates_dir = Path(args.templates_dir)
    templates = load_templates(templates_dir)
    info = template_by_ref(templates, args.template)
    if not info or not info["exists"]:
        print(
            json.dumps(
                {"ok": False, "error": f"template not found: {args.template}"},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2
    dest = Path(args.dest)
    if dest.exists():
        print(
            json.dumps(
                {
                    "ok": True,
                    "action": "exists",
                    "written": False,
                    "dest": str(dest),
                    "template_id": info["id"],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    if not args.confirm:
        print(
            json.dumps(
                {
                    "ok": True,
                    "action": "would_create",
                    "written": False,
                    "dest": str(dest),
                    "template_id": info["id"],
                    "version": info["version"],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(render_copy(info["id"], templates_dir), encoding="utf-8")
    print(
        json.dumps(
            {
                "ok": True,
                "action": "created",
                "written": True,
                "dest": str(dest),
                "template_id": info["id"],
                "version": info["version"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_adopt(args: argparse.Namespace) -> int:
    """把无 provenance 的旧副本迁入受管：不覆盖本地正文，只补 provenance。

    - legacy 与当前源模板（忽略模板元数据行/首尾空白）一致 → 升级为当前源 + provenance（up_to_date）；
    - 否则保留原正文并记录当前源版本/hash → 进入 customized 状态（后续源更新变 outdated_customized）；
    - 默认 dry-run；--confirm 才写入。
    """
    templates_dir = Path(args.templates_dir)
    repo = Path(args.repo)
    templates = load_templates(templates_dir)
    entries = scan_repo(repo, templates_dir)
    targets = [e for e in entries if e["status"] == "unmanaged"]
    if getattr(args, "path", None):
        wanted = Path(args.path).as_posix().lstrip("./")
        targets = [e for e in targets if e["path"] == wanted]
    actions: list[dict] = []
    changed = False
    errors: list[str] = []
    for entry in targets:
        rel = entry["path"]
        template_id = entry.get("template_id")
        info = templates.get(template_id) if template_id else None
        if not info or not info["exists"]:
            errors.append(f"{rel}: no matching source template")
            actions.append({"path": rel, "action": "skip_no_template"})
            continue
        path = repo / rel
        text = path.read_text(encoding="utf-8")
        equal_to_current = normalize_for_compare(text) == normalize_for_compare(info["text"])
        if equal_to_current:
            new_text = render_copy(info["id"], templates_dir)
            action = "adopt_as_current"
        else:
            new_text = provenance_line(info, templates_dir) + text
            action = "adopt_as_customized"
        if args.confirm:
            path.write_text(new_text, encoding="utf-8")
            changed = True
            actions.append(
                {
                    "path": rel,
                    "action": action,
                    "template_id": info["id"],
                    "version": info["version"],
                    "written": True,
                }
            )
        else:
            actions.append(
                {
                    "path": rel,
                    "action": "would_" + action,
                    "template_id": info["id"],
                    "version": info["version"],
                    "written": False,
                    "differs_from_current_source": not equal_to_current,
                }
            )
    result_entries = scan_repo(repo, templates_dir) if args.confirm else entries
    payload = {
        "ok": not errors,
        "repo": str(repo),
        "templates_dir": str(templates_dir),
        "applied": bool(args.confirm),
        "changed": changed,
        "actions": actions,
        "errors": errors,
        "summary": report(result_entries)["summary"],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--templates-dir",
        default=str(DEFAULT_TEMPLATES_DIR),
        help="模板源目录（默认 core/templates）",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_check = sub.add_parser("check", help="检查项目内已复制模板的漂移")
    p_check.add_argument("--repo", default=".", help="项目根目录")
    p_check.add_argument("--strict", action="store_true", help="漂移时 exit 1")
    p_check.add_argument("--templates-dir", default=argparse.SUPPRESS)
    p_check.set_defaults(func=cmd_check)

    p_update = sub.add_parser("update", help="更新未改动的旧模板副本（不覆盖定制）")
    p_update.add_argument("--repo", default=".", help="项目根目录")
    p_update.add_argument("--confirm", action="store_true", help="实际写入；否则仅报告")
    p_update.add_argument("--templates-dir", default=argparse.SUPPRESS)
    p_update.set_defaults(func=cmd_update)

    p_seed = sub.add_parser(
        "seed", help="首次复制模板并写入 provenance（不覆盖已有文件）"
    )
    p_seed.add_argument("--template", required=True, help="模板 id / 文件名 / 目标名")
    p_seed.add_argument("--dest", required=True, help="目标文件路径")
    p_seed.add_argument("--confirm", action="store_true", help="实际写入；否则仅报告")
    p_seed.add_argument("--templates-dir", default=argparse.SUPPRESS)
    p_seed.set_defaults(func=cmd_seed)

    p_adopt = sub.add_parser(
        "adopt", help="把旧的无 provenance 副本迁入受管（不覆盖正文，仅补 provenance）"
    )
    p_adopt.add_argument("--repo", default=".", help="项目根目录")
    p_adopt.add_argument("--path", help="仅处理指定相对路径（可选）")
    p_adopt.add_argument("--confirm", action="store_true", help="实际写入；否则仅报告")
    p_adopt.add_argument("--templates-dir", default=argparse.SUPPRESS)
    p_adopt.set_defaults(func=cmd_adopt)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
