#!/usr/bin/env python3
"""项目接入布局编排（模式 A/B/C + 远程仓库确认后 clone + Phase 0.9）。

模式：
- A：独立文档仓 + BE/FE 代码仓（文档在 docs repo）
- B：文档放 BE 代码仓（FE 独立仓只放代码/文档指针）
- C：单项目仓（代码 + docs 同仓）

约束：
- 文档仓必须本地 checkout；代码仓可给本地路径或远程 URL。
- 仅远程 URL 时：plan 报告 pending clone；apply 需要 --confirm-clone 才 clone，
  或 --skip-clone 记录待补风险继续；不会自动 push/commit。
- 所有操作幂等：重复 apply 不重复 clone / 不重复写相同内容。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SETUP = SCRIPT_DIR / "setup.py"
SYNC = SCRIPT_DIR / "template_sync.py"
DOC_POINTER_BEGIN = "<!-- team-workflow-docs-pointer:begin -->"
DOC_POINTER_END = "<!-- team-workflow-docs-pointer:end -->"
GITIGNORE_BEGIN = "# team-workflow:gitignore:begin v6"
GITIGNORE_END = "# team-workflow:gitignore:end v6"
GITIGNORE_BLOCK = "\n".join(
    [
        GITIGNORE_BEGIN,
        "# 本机指针 / 临时证据",
        ".workflow/",
        "# 本机 AI 工具目录 / 编辑器 / IDE（含平台本地配置，不入库）",
        ".workbuddy/",
        ".opencode/",
        ".claude/",
        ".cursor/",
        ".codex/",
        ".gemini/",
        ".qwen/",
        ".pi/",
        ".agents/",
        ".continue/",
        ".aider*",
        ".aider-desk/",
        ".windsurf/",
        ".factory/",
        ".droid/",
        ".roo/",
        ".clinerules/",
        ".crush/",
        ".amp/",
        ".cline/",
        ".codebuddy/",
        ".kiro/",
        ".goose/",
        ".openhands/",
        ".openclaw/",
        ".kimi/",
        ".copilot/",
        ".dsh/",
        ".zed/",
        ".pochi/",
        ".antigravity/",
        ".command-code/",
        ".vscode/",
        ".idea/",
        "# OS 杂项",
        ".DS_Store",
        "Thumbs.db",
        GITIGNORE_END,
    ]
)
LOCAL_STORE_REL = ".workflow/local-repos.json"
LOCAL_DOCS_REL = ".workflow/local-docs.json"
LOCAL_HINT = (
    "> 本机路径不入库：`layout_setup.py where` 自动解析"
    "（顺序：环境变量 AIWF_<BUSINESS>_<ROLE>_REPO > `.workflow/local-repos.json`）。"
)


def normalize_token(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_").upper()


def env_var_name(project: str, role: str) -> str:
    if project:
        return f"AIWF_{normalize_token(project)}_{role.upper()}_REPO"
    return f"AIWF_{role.upper()}_REPO"


def looks_like_remote(value: str) -> bool:
    v = value.strip()
    if not v:
        return False
    if "://" in v or v.startswith("git@"):
        return True
    return bool(re.match(r"^[\w.-]+@[\w.-]+:", v))


def load_local_store(root: Path) -> dict:
    path = root / LOCAL_STORE_REL
    if not path.is_file():
        return {"version": 1, "businesses": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"version": 1, "businesses": {}}
    if not isinstance(data, dict) or not isinstance(data.get("businesses"), dict):
        return {"version": 1, "businesses": {}}
    data.setdefault("version", 1)
    return data


def ensure_gitignore_block(repo: Path, operations: list[dict]) -> None:
    """受管段忽略 `.workflow/`、`.workbuddy/`、`.idea/`；已有受管段则升级，已有无标记 `.workflow/` 规则时不重复写入。"""
    path = repo / ".gitignore"
    text = read(path)
    begin_idx = next(
        (
            i
            for i, line in enumerate(text.splitlines())
            if line.startswith("# team-workflow:gitignore:begin")
        ),
        None,
    )
    if begin_idx is not None:
        lines = text.splitlines()
        end_idx = next(
            (
                i
                for i in range(begin_idx + 1, len(lines))
                if lines[i].startswith("# team-workflow:gitignore:end")
            ),
            None,
        )
        if end_idx is not None:
            new_lines = (
                lines[:begin_idx] + GITIGNORE_BLOCK.splitlines() + lines[end_idx + 1 :]
            )
            write_if_changed(
                path, "\n".join(new_lines) + "\n", operations, f"{repo.name}:.gitignore"
            )
            return
    lines = [line.strip() for line in text.splitlines()]
    if any(line in {".workflow", ".workflow/"} for line in lines):
        return
    new = text
    if new and not new.endswith("\n"):
        new += "\n"
    if new:
        new += "\n"
    new += f"{GITIGNORE_BLOCK}\n"
    write_if_changed(path, new, operations, f"{repo.name}:.gitignore")


def ensure_exclude_entry(repo: Path, entry: str, operations: list[dict]) -> None:
    if (repo / ".git").exists():
        path = repo / ".git/info/exclude"
        path.parent.mkdir(parents=True, exist_ok=True)
        text = read(path)
        if entry in [line.strip() for line in text.splitlines()]:
            return
        new = text
        if new and not new.endswith("\n"):
            new += "\n"
        new += f"{entry}\n"
        write_if_changed(path, new, operations, f"{repo.name}:.git/info/exclude")
        return
    ensure_gitignore_block(repo, operations)


def write_local_docs_pointer(
    local: Path,
    docs_repo_root: Path,
    docs_root_path: Path,
    project: str,
    operations: list[dict],
) -> None:
    payload = {
        "business": project or "default",
        "docs_repo": str(docs_repo_root),
        "docs_root": str(docs_root_path),
    }
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    write_if_changed(
        local / LOCAL_DOCS_REL, text, operations, f"{local.name}:{LOCAL_DOCS_REL}"
    )
    ensure_exclude_entry(local, LOCAL_DOCS_REL, operations)


def read_team_repo_entry(team_path: Path, role: str) -> dict:
    text = read(team_path)
    for line in text.splitlines():
        m = re.match(rf"^\s*[-*]?\s*{role}\s*[:：]\s*\{{(.*)\}}\s*$", line)
        if not m:
            continue
        entry: dict[str, str] = {}
        for part in m.group(1).split(","):
            kv = part.split(":", 1)
            if len(kv) != 2:
                continue
            entry[kv[0].strip()] = kv[1].strip().strip('"').strip("'")
        return entry
    return {}


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def expand_path(raw: str, base: Path) -> Path:
    value = os.path.expandvars(os.path.expanduser(raw))
    p = Path(value)
    if not p.is_absolute():
        p = base / p
    return p.resolve()


def run_json(cmd: list[str], cwd: Path | None = None) -> tuple[int, dict]:
    proc = subprocess.run(
        cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True
    )
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        data = {
            "ok": False,
            "error": "NON_JSON_OUTPUT",
            "stdout": proc.stdout,
            "stderr": proc.stderr,
        }
    return proc.returncode, data


def _install_ticket_hooks(
    target_repo: Path,
    docs_root: Path,
    operations: list[dict],
    warnings: list[str],
    label: str,
) -> dict:
    """可选：在本地仓安装 commit-msg + pre-commit（不覆盖已有第三方 hooks）。"""
    installer = (
        Path(__file__).resolve().parents[4] / "scripts" / "install_ticket_hooks.py"
    )
    if not installer.is_file():
        warnings.append(
            f"TICKET_HOOKS_INSTALLER_MISSING({label}): 未找到 scripts/install_ticket_hooks.py，跳过 hooks 安装"
        )
        return {
            "ok": False,
            "repo": str(target_repo),
            "skipped": True,
            "error": "INSTALLER_MISSING",
        }
    rc, data = run_json(
        [
            sys.executable,
            str(installer),
            "--repo",
            str(target_repo),
            "--docs-repo",
            str(docs_root),
            "--json",
        ]
    )
    if rc != 0 or not data.get("ok"):
        detail = (
            "; ".join(data.get("errors") or []) or data.get("message") or f"exit={rc}"
        )
        warnings.append(f"TICKET_HOOKS_INSTALL_FAILED({label}): {detail}")
        return {
            "ok": False,
            "repo": str(target_repo),
            "errors": data.get("errors", [detail]),
        }
    hooks = data.get("hooks", [])
    operations.append({"op": "install-ticket-hooks", "target": label, "hooks": hooks})
    return {"ok": True, "repo": str(target_repo), "hooks": hooks}


def _normalize_remote(url: str) -> str:
    value = url.strip().rstrip("/")
    if value.endswith(".git"):
        value = value[:-4]
    return value.casefold()


def find_local_by_remote(remote: str, roots: list[Path]) -> Path | None:
    wanted = _normalize_remote(remote)
    seen: set[Path] = set()
    for root in roots:
        if root is None or not root.is_dir():
            continue
        for candidate in [root, *sorted(root.iterdir())]:
            if not candidate.is_dir():
                continue
            resolved = candidate.resolve()
            if resolved in seen or resolved == root.resolve():
                continue
            seen.add(resolved)
            if not (candidate / ".git").exists():
                continue
            proc = subprocess.run(
                ["git", "-C", str(candidate), "remote", "get-url", "origin"],
                capture_output=True,
                text=True,
            )
            if proc.returncode == 0 and _normalize_remote(proc.stdout) == wanted:
                return resolved
    return None


def repo_plan(
    role: str,
    local_arg: str | None,
    remote_arg: str | None,
    primary_repo: Path,
    *,
    default_local: Path | None = None,
) -> dict:
    remote_arg = (remote_arg or "").strip()
    local_arg = (local_arg or "").strip() or None
    entry: dict = {"role": role, "local": None, "remote": remote_arg}
    local: Path | None = default_local
    if local_arg:
        local = expand_path(local_arg, primary_repo)
    elif local is None and remote_arg:
        detected = find_local_by_remote(remote_arg, [primary_repo.parent, Path.cwd()])
        if detected is not None:
            entry["local"] = str(detected)
            entry["needs_clone"] = False
            entry["detected"] = True
            return entry
    if local is not None and local.exists() and local.is_dir():
        entry["local"] = str(local)
        entry["needs_clone"] = False
        return entry
    if remote_arg:
        remote_name = remote_arg.rstrip("/").split("/")[-1]
        if remote_name.endswith(".git"):
            remote_name = remote_name[:-4]
        target = local
        if target is None:
            target = primary_repo.parent / remote_name
            if target == primary_repo:
                target = primary_repo.parent / f"{role}-{remote_name}"
        entry["clone_target"] = str(target)
        entry["needs_clone"] = True
        if target.exists() and target.is_dir() and any(target.iterdir()):
            # 已有非空目录：按本地已有仓库使用（不自动覆盖）
            entry["local"] = str(target)
            entry["needs_clone"] = False
        return entry
    if local is not None:
        entry["missing_local"] = str(local)
        entry["needs_clone"] = False
        return entry
    entry["needs_clone"] = False
    return entry


def upsert_section(text: str, heading: str, body_lines: list[str]) -> str:
    body = "\n".join(body_lines).rstrip() + "\n"
    pattern = re.compile(rf"(?ms)^##\s+{re.escape(heading)}[ \t]*\r?\n.*?(?=^##\s|\Z)")
    replacement = f"## {heading}\n\n{body}\n"
    if pattern.search(text):
        new = pattern.sub(lambda _m: replacement, text, count=1)
    else:
        if text and not text.endswith("\n"):
            text += "\n"
        new = text + ("\n" if text else "") + replacement
    return re.sub(r"\n{3,}", "\n\n", new).rstrip() + "\n"


def upsert_repo_section(text: str, repos: dict[str, dict]) -> str:
    heading = "代码仓本地路径"
    pattern = re.compile(rf"(?ms)^##\s+{re.escape(heading)}[ \t]*\r?\n.*?(?=^##\s|\Z)")
    existing_other: list[str] = []
    match = pattern.search(text)
    if match:
        for line in match.group(0).splitlines()[1:]:
            if re.match(r"^\s*[-*]?\s*(be|fe)\s*[:：]", line, re.IGNORECASE):
                continue
            if line.strip():
                existing_other.append(line)
    lines = [LOCAL_HINT]
    for line in existing_other:
        if line.strip() and line.strip() != LOCAL_HINT:
            lines.append(line.strip())
    for role in ("be", "fe"):
        repo = repos.get(role) or {}
        if not repo or not (repo.get("local") or repo.get("remote")):
            if role == "fe":
                lines.append("- fe: N/A（未提供前端代码仓）")
            continue
        remote = repo.get("remote") or ""
        if remote:
            lines.append(f'- {role}: {{ remote: "{remote}" }}')
        else:
            lines.append(
                f"- {role}: N/A（未提供 git 地址；本机路径见 .workflow/local-repos.json）"
            )
    return upsert_section(text, heading, lines)


def upsert_docs_pointer(text: str, body: str) -> str:
    block = f"{DOC_POINTER_BEGIN}\n{body.rstrip()}\n{DOC_POINTER_END}"
    if DOC_POINTER_BEGIN in text and DOC_POINTER_END in text:
        new = re.sub(
            re.escape(DOC_POINTER_BEGIN) + r"[\s\S]*?" + re.escape(DOC_POINTER_END),
            lambda _m: block,
            text,
            count=1,
        )
    else:
        if text and not text.endswith("\n"):
            text += "\n"
        new = text + ("\n" if text else "") + block + "\n"
    return new


def write_if_changed(
    path: Path, content: str, operations: list[dict], label: str
) -> bool:
    old = read(path)
    if old == content:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    operations.append({"op": "write", "path": label})
    return True


def validate_rel_root(raw: str) -> str:
    p = Path(raw)
    if p.is_absolute() or ".." in p.parts:
        raise ValueError("docs_root 必须是 repo 内相对路径（不能是绝对路径或包含 ..）")
    return p.as_posix()


def load_workflow_config(path: Path) -> dict:
    if not path.is_file():
        return {"businesses": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"workflow.config.json JSON 解析失败: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("businesses"), dict):
        raise ValueError("workflow.config.json 需要 businesses 对象")
    return data


def build_plan(args: argparse.Namespace) -> dict:
    mode = args.mode
    primary = Path(args.repo).resolve()
    if not primary.is_dir():
        raise ValueError(f"主仓目录不存在: {primary}")
    warnings: list[str] = []
    if mode == "A":
        projects = bool(args.project)
        if projects:
            docs_root_rel = validate_rel_root(args.docs_root or args.project)
        else:
            docs_root_rel = validate_rel_root(args.docs_root or ".")
        docs_root_path = (primary / docs_root_rel).resolve()
        project_root = primary
        be = repo_plan("be", args.be_local, args.be_remote, primary)
        fe = repo_plan("fe", args.fe_local, args.fe_remote, primary)
    elif mode == "B":
        docs_root_rel = "."
        docs_root_path = primary
        project_root = primary
        be = repo_plan(
            "be", args.be_local, args.be_remote, primary, default_local=primary
        )
        if args.be_local and Path(be.get("local") or "").resolve() != primary:
            # Mode B 的 docs 在 BE 仓，主仓即 BE 仓
            if be.get("local"):
                warnings.append(
                    "模式 B 的 BE 主仓以 --repo 为准，忽略不同 --be-local 路径"
                )
                be["local"] = str(primary)
        fe = repo_plan("fe", args.fe_local, args.fe_remote, primary)
    else:  # C
        docs_root_rel = "."
        docs_root_path = primary
        project_root = primary
        be = repo_plan(
            "be", args.be_local, args.be_remote, primary, default_local=primary
        )
        fe = repo_plan("fe", args.fe_local, args.fe_remote, primary)
    repos = {"be": be, "fe": fe}
    pending_clones = [
        {
            "role": role,
            "remote": repo["remote"],
            "target": repo["clone_target"],
        }
        for role, repo in repos.items()
        if repo.get("needs_clone")
    ]
    missing_remotes: list[str] = []
    for role, repo in repos.items():
        if repo.get("missing_local"):
            warnings.append(
                f"{role} 本地路径不存在且无远程 URL: {repo['missing_local']}"
            )
        if repo.get("local") and not repo.get("remote"):
            missing_remotes.append(role)
            warnings.append(
                f"{role} 已有本地仓库但未提供 git 地址（remote URL）：请向用户确认并传 --{role}-remote；"
                f"用户明确无远程时保持 N/A（仅本机可用，其他成员无法 clone/校验 remote）"
            )
    if missing_remotes:
        warnings.append(
            "REMOTE_URL_MISSING: "
            + ",".join(missing_remotes)
            + "（共享团队配置不会写空 remote）"
        )
    docs_remote_arg = (args.docs_remote or "").strip()
    docs_remote = docs_remote_arg or _git_origin(primary)
    docs_remote_source = (
        "arg" if docs_remote_arg else ("origin" if docs_remote else "missing")
    )
    if not docs_remote:
        warnings.append(
            "DOCS_REMOTE_MISSING: 文档仓未提供 git 地址（--docs-remote）且本机仓无 origin；"
            "共享指针/配置将无法记录文档仓 remote，请询问用户后重跑"
        )
    return {
        "mode": mode,
        "repo": str(primary),
        "project": args.project or "",
        "docs_root_rel": docs_root_rel,
        "docs_root_path": str(docs_root_path),
        "project_root": str(project_root),
        "repos": repos,
        "missing_remotes": missing_remotes,
        "docs_remote": docs_remote,
        "docs_remote_source": docs_remote_source,
        "pending_clones": pending_clones,
        "needs_clone_confirmation": bool(pending_clones),
        "warnings": warnings,
    }


def apply_clones(plan: dict, warnings: list[str], operations: list[dict]) -> None:
    for item in plan["pending_clones"]:
        role = item["role"]
        target = Path(item["target"])
        remote = item["remote"]
        target.parent.mkdir(parents=True, exist_ok=True)
        proc = subprocess.run(
            ["git", "clone", remote, str(target)],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0:
            plan["repos"][role]["local"] = str(target)
            plan["repos"][role]["needs_clone"] = False
            operations.append(
                {"op": "clone", "role": role, "remote": remote, "path": str(target)}
            )
        else:
            warnings.append(
                f"{role} clone 失败: {remote} -> {target}: {(proc.stderr or proc.stdout).strip()[:300]}"
            )


def cmd_plan(args: argparse.Namespace) -> int:
    try:
        plan = build_plan(args)
    except ValueError as exc:
        print(
            json.dumps(
                {"ok": False, "error": "LAYOUT_ERROR", "message": str(exc)},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2
    print(
        json.dumps(
            {"ok": True, "applied": False, "plan": plan}, ensure_ascii=False, indent=2
        )
    )
    return 0


def cmd_apply(args: argparse.Namespace) -> int:
    try:
        plan = build_plan(args)
    except ValueError as exc:
        print(
            json.dumps(
                {"ok": False, "error": "LAYOUT_ERROR", "message": str(exc)},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2
    if not args.confirm:
        print(
            json.dumps(
                {
                    "ok": True,
                    "applied": False,
                    "message": "dry-run; pass --confirm to write",
                    "plan": plan,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    if plan["pending_clones"] and not args.confirm_clone and not args.skip_clone:
        print(
            json.dumps(
                {
                    "ok": False,
                    "applied": False,
                    "error": "CLONE_CONFIRMATION_REQUIRED",
                    "message": "远程仓库需用户确认后 clone：传 --confirm-clone；如暂不 clone 传 --skip-clone",
                    "pending_clones": plan["pending_clones"],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2

    operations: list[dict] = []
    warnings: list[str] = list(plan["warnings"])
    errors: list[str] = []
    if plan["pending_clones"]:
        if args.skip_clone:
            warnings.append(
                "用户选择暂不 clone，远程仓库仅登记 metadata（待补本地路径）"
            )
        else:
            apply_clones(plan, warnings, operations)

    docs_root_path = Path(plan["docs_root_path"])
    docs_root_path.mkdir(parents=True, exist_ok=True)
    if args.templates_dir:
        templates_args = ["--templates-dir", args.templates_dir]
    else:
        templates_args = []
    rc, setup_out = run_json(
        [
            sys.executable,
            str(SETUP),
            "apply",
            "--repo",
            str(docs_root_path),
            "--confirm",
            *templates_args,
        ]
    )
    if rc != 0 or not setup_out.get("ok"):
        errors.append(f"setup.py apply failed: {setup_out}")
    else:
        for op in setup_out.get("operations", []):
            if op["op"] not in {"keep_agents"}:
                operations.append(
                    {"op": f"docs:{op['op']}", "path": op.get("path", "")}
                )
        warnings.extend(setup_out.get("warnings", []))

    # 本机路径写入 git-ignored 本地文件（不写进提交内容）
    docs_repo_root = Path(plan["repo"])
    project_key = plan["project"] or "default"
    store = load_local_store(docs_repo_root)
    biz_local: dict[str, str] = dict(store["businesses"].get(project_key, {}))
    for role, repo in plan["repos"].items():
        if repo.get("local"):
            biz_local[role] = str(Path(repo["local"]).resolve())
    if biz_local:
        store["businesses"][project_key] = biz_local
        store_text = (
            json.dumps(store, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        )
        if write_if_changed(
            docs_repo_root / LOCAL_STORE_REL,
            store_text,
            operations,
            LOCAL_STORE_REL,
        ):
            pass
    ensure_gitignore_block(docs_repo_root, operations)

    # Mode A 多项目：更新 workflow.config.json
    if plan["mode"] == "A" and plan["project"]:
        cfg_path = Path(plan["repo"]) / "workflow.config.json"
        try:
            cfg = load_workflow_config(cfg_path)
            entry = cfg["businesses"].setdefault(plan["project"], {})
            entry["display_name"] = args.display_name or plan["project"]
            entry["docs_root"] = plan["docs_root_rel"]
            existing_repos = entry.get("code_repos", {})
            code_repos = (
                {
                    k: v
                    for k, v in existing_repos.items()
                    if isinstance(v, str) and looks_like_remote(v)
                }
                if isinstance(existing_repos, dict)
                else {}
            )
            for role, repo in plan["repos"].items():
                if repo.get("remote"):
                    code_repos[role] = repo["remote"]
            entry["code_repos"] = code_repos
            cfg_text = json.dumps(cfg, ensure_ascii=False, indent=2) + "\n"
            if write_if_changed(cfg_path, cfg_text, operations, "workflow.config.json"):
                pass
        except ValueError as exc:
            errors.append(str(exc))

    # 写 team config 的布局与本地路径段（保留其他内容）
    team_path = docs_root_path / "docs/spec/团队配置.md"
    existing = read(team_path)
    if not existing:
        existing = f"# 团队配置（{args.project or docs_root_path.name}）\n\n"
    repo_paths_for_config: dict[str, dict] = {}
    for role, repo in plan["repos"].items():
        if repo.get("local") or repo.get("remote"):
            repo_paths_for_config[role] = repo
    layout_lines = [
        f"- mode: {plan['mode']}",
        f"- project: {plan['project'] or '-'}",
        f"- docs_root: {plan['docs_root_rel']}",
    ]
    docs_remote = plan.get("docs_remote") or ""
    if docs_remote:
        layout_lines.append(f"- docs_repo_remote: {docs_remote}")
    new_team = upsert_section(existing, "文档仓布局", layout_lines)
    new_team = upsert_repo_section(new_team, repo_paths_for_config)
    write_if_changed(team_path, new_team, operations, "docs/spec/团队配置.md")

    # 代码仓：Phase 0.9 seed 开发规范 + 文档仓指针
    for role, repo in plan["repos"].items():
        local_raw = repo.get("local")
        if not local_raw:
            continue
        local = Path(local_raw)
        if not local.is_dir():
            continue
        ensure_gitignore_block(local, operations)
        seed_role_dev_convention_and_pointer(
            local,
            role,
            plan["mode"],
            plan["repo"],
            plan["docs_root_rel"],
            docs_remote,
            operations,
            warnings,
            templates_args,
        )
        if role in docs_ptr_roles_for_mode(plan["mode"]):
            write_local_docs_pointer(
                local,
                Path(plan["repo"]),
                docs_root_path,
                plan["project"] or "",
                operations,
            )

    ticket_hooks: list[dict] = []
    if getattr(args, "install_ticket_hooks", False):
        hook_targets: list[tuple[str, Path]] = [("docs", Path(plan["repo"]).resolve())]
        seen_targets = {hook_targets[0][1]}
        for role, repo in plan["repos"].items():
            local_raw = repo.get("local")
            if not local_raw:
                continue
            local_path = Path(local_raw).resolve()
            if local_path in seen_targets:
                continue
            seen_targets.add(local_path)
            hook_targets.append((role, local_path))
        for label, target in hook_targets:
            ticket_hooks.append(
                _install_ticket_hooks(
                    target, docs_root_path, operations, warnings, label
                )
            )

    payload = {
        "ok": not errors,
        "applied": True,
        "changed": bool(operations),
        "mode": plan["mode"],
        "docs_root": str(docs_root_path),
        "project": plan["project"],
        "operations": operations,
        "warnings": warnings,
        "errors": errors,
        "ticket_hooks": ticket_hooks,
        "pending_clones": plan["pending_clones"] if args.skip_clone else [],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


def build_verify(args: argparse.Namespace) -> dict:
    plan = build_plan(args)
    errors: list[str] = []
    warnings: list[str] = []
    docs_root_path = Path(plan["docs_root_path"])
    templates_args = (
        ["--templates-dir", args.templates_dir] if args.templates_dir else []
    )
    rc, verify_out = run_json(
        [
            sys.executable,
            str(SETUP),
            "verify",
            "--repo",
            str(docs_root_path),
            *templates_args,
        ]
    )
    if rc != 0 or not verify_out.get("ok"):
        errors.extend(verify_out.get("errors", [f"setup verify failed: {verify_out}"]))
    warnings.extend(verify_out.get("warnings", []))
    if not plan.get("docs_remote"):
        warnings.append(
            "文档仓未提供 git 地址（--docs-remote）且本机仓无 origin；请询问用户后补写 docs_repo_remote"
        )
    team_path = docs_root_path / "docs/spec/团队配置.md"
    team_text = read(team_path)
    if not team_text:
        errors.append("缺少 docs/spec/团队配置.md")
    elif f"- mode: {plan['mode']}" not in team_text:
        errors.append("团队配置缺少当前布局 mode")
    for role, repo in plan["repos"].items():
        if repo.get("needs_clone"):
            warnings.append(f"{role} 尚未 clone: {repo.get('remote')}")
            continue
        local_raw = repo.get("local")
        if not local_raw:
            continue
        local = Path(local_raw)
        if not repo.get("remote"):
            warnings.append(
                f"{role} 本机仓已存在但共享配置未登记 git 地址（remote URL）："
                f"请向用户确认后重跑 apply --{role}-remote <url>"
            )
        filename = (
            "backend-development-conventions.md"
            if role == "be"
            else "frontend-development-conventions.md"
        )
        if not (local / "docs/development" / filename).is_file():
            errors.append(f"{role} 缺少开发规范: {local}/docs/development/{filename}")
        if (plan["mode"] == "A" and role in {"be", "fe"}) or (
            plan["mode"] == "B" and role == "fe"
        ):
            if DOC_POINTER_BEGIN not in read(local / "AGENTS.md"):
                errors.append(f"{role} AGENTS.md 缺少文档仓指针")
    return {"ok": not errors, "plan": plan, "errors": errors, "warnings": warnings}


def cmd_verify(args: argparse.Namespace) -> int:
    try:
        payload = build_verify(args)
    except ValueError as exc:
        print(
            json.dumps(
                {"ok": False, "error": "LAYOUT_ERROR", "message": str(exc)},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["ok"] else 1


def resolve_business_root(root: Path, business: str | None) -> tuple[str, Path]:
    cfg_path = root / "workflow.config.json"
    if not cfg_path.is_file():
        return "default", root
    cfg = load_workflow_config(cfg_path)
    businesses = cfg.get("businesses", {})
    if not businesses:
        return "default", root
    wanted = (business or "").strip()
    if not wanted:
        if len(businesses) == 1:
            key = next(iter(businesses))
        else:
            raise ValueError("BUSINESS_REQUIRED: 多业务文档仓需指定 --business")
    else:
        folded = wanted.casefold()
        key = ""
        for name, item in businesses.items():
            names = [name, item.get("display_name", "")] + list(item.get("aliases", []))
            if folded in {str(n).strip().casefold() for n in names if str(n).strip()}:
                key = name
                break
        if not key:
            raise ValueError(f"UNKNOWN_BUSINESS: {wanted}")
    docs_root_rel = businesses[key].get("docs_root", key)
    return key, (root / docs_root_rel).resolve()


def cmd_where(args: argparse.Namespace) -> int:
    root = Path(args.repo).resolve()

    def emit(role: str, business: str, path: str, source: str) -> int:
        print(
            json.dumps(
                {
                    "ok": True,
                    "role": role,
                    "business": business,
                    "path": path,
                    "source": source,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    def fail(code: str, message: str, **extra: object) -> int:
        print(
            json.dumps(
                {"ok": False, "error": code, "message": message, **extra},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    role = args.role
    if role == "docs":
        local_file = root / LOCAL_DOCS_REL
        if local_file.is_file():
            try:
                data = json.loads(local_file.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                data = {}
            path = data.get("docs_repo")
            if path and Path(path).is_dir():
                return emit(
                    "docs",
                    data.get("business", "default"),
                    str(Path(path).resolve()),
                    LOCAL_DOCS_REL,
                )
        if (root / "docs/spec/团队配置.md").is_file() or (
            root / "workflow.config.json"
        ).is_file():
            return emit("docs", "default", str(root), "repo")
        env_path = os.environ.get("AIWF_DOCS_REPO", "")
        if env_path and Path(expand_path(env_path, root)).is_dir():
            return emit(
                "docs",
                "default",
                str(expand_path(env_path, root)),
                "env:AIWF_DOCS_REPO",
            )
        return fail(
            "DOCS_REPO_NOT_FOUND",
            "未找到文档仓本机路径：在文档仓根执行或用 .workflow/local-docs.json / AIWF_DOCS_REPO",
        )

    try:
        business, docs_root = resolve_business_root(root, args.business)
    except ValueError as exc:
        code, _, message = str(exc).partition(":")
        return fail(code.strip() or "CONFIG_ERROR", message.strip(), role=role)

    # 1) 环境变量覆盖（业务专属名优先，其次通用名）
    env_names = []
    if business != "default":
        env_names.append(env_var_name(business, role))
    env_names.append(env_var_name("", role))
    for name in env_names:
        raw = os.environ.get(name, "")
        if raw:
            path = expand_path(raw, docs_root)
            if path.is_dir():
                return emit(role, business, str(path), f"env:{name}")

    # 2) 本地忽略文件
    store = load_local_store(root)
    local = store["businesses"].get(business, {}).get(role)
    if not local and business != "default":
        local = store["businesses"].get("default", {}).get(role)
    if local:
        path = expand_path(local, root)
        if path.is_dir():
            return emit(role, business, str(path), LOCAL_STORE_REL)

    return fail(
        "LOCAL_REPO_NOT_FOUND",
        f"未解析到 {role} 本机路径：设置环境变量 {env_names[0]}，或运行 layout_setup.py apply 写入 .workflow/local-repos.json",
        role=role,
        business=business,
        env=env_names[0],
    )


def _git_origin(path: Path) -> str:
    proc = subprocess.run(
        ["git", "-C", str(path), "remote", "get-url", "origin"],
        capture_output=True,
        text=True,
    )
    return proc.stdout.strip() if proc.returncode == 0 else ""


def _configured_remote(root: Path, docs_root: Path, business: str, role: str) -> str:
    entry = read_team_repo_entry(docs_root / "docs/spec/团队配置.md", role)
    remote = entry.get("remote") if isinstance(entry.get("remote"), str) else ""
    if not remote:
        cfg_path = root / "workflow.config.json"
        if cfg_path.is_file():
            try:
                cfg = load_workflow_config(cfg_path)
            except ValueError:
                cfg = {}
            raw = (
                cfg.get("businesses", {})
                .get(business, {})
                .get("code_repos", {})
                .get(role)
            )
            if isinstance(raw, str):
                remote = raw
    return remote or ""


def docs_ptr_roles_for_mode(mode: str) -> set[str]:
    if mode == "A":
        return {"be", "fe"}
    if mode == "B":
        return {"fe"}
    return set()


def seed_role_dev_convention_and_pointer(
    local: Path,
    role: str,
    mode: str,
    docs_repo_root: Path | str,
    docs_root_rel: str,
    remote_docs: str,
    operations: list[dict],
    warnings: list[str],
    templates_args: list[str] | None = None,
) -> None:
    """Phase 0.9：在代码仓 seed 开发规范，并按布局模式写 AGENTS 文档仓指针（幂等）。"""
    if role not in ("be", "fe"):
        return
    if not remote_docs:
        found = re.search(
            r"docs_repo_remote:\s*(\S+)",
            read(Path(docs_repo_root) / docs_root_rel / "docs/spec/团队配置.md"),
        )
        if found:
            remote_docs = found.group(1)
    if not remote_docs:
        remote_docs = _git_origin(Path(docs_repo_root))
    template_id = (
        "backend-development-conventions"
        if role == "be"
        else "frontend-development-conventions"
    )
    filename = f"{template_id}.md"
    dest = local / "docs/development" / filename
    rc, seed_out = run_json(
        [
            sys.executable,
            str(SYNC),
            "seed",
            "--template",
            template_id,
            "--dest",
            str(dest),
            "--confirm",
            *(templates_args or []),
        ]
    )
    if rc != 0:
        warnings.append(f"{role} 开发规范 seed 失败: {seed_out}")
    elif seed_out.get("action") not in {"exists", "exists_customized"}:
        operations.append(
            {"op": "seed-dev-convention", "role": role, "path": str(dest)}
        )
    if role in docs_ptr_roles_for_mode(mode):
        agents_path = local / "AGENTS.md"
        agents_text = read(agents_path) or "# 项目\n\n"
        entry_rel = (
            "docs/spec/团队配置.md"
            if docs_root_rel == "."
            else f"{docs_root_rel}/docs/spec/团队配置.md"
        )
        docs_display = remote_docs or "未配置（见本机 .workflow/local-docs.json）"
        pointer_body = (
            f"## 工作流文档仓\n\n"
            f"- 仓库布局模式：{mode}\n"
            f"- 文档事实源（remote）：{docs_display}\n"
            f"- 本仓开发规范：`docs/development/{filename}`\n"
            f"- 文档入口（文档仓内）：`{entry_rel}`\n"
            f"- 文档仓本机路径：读 `.workflow/local-docs.json`（本机生成、不入库）或用 `layout_setup.py where --repo . --role docs` 解析（只读）\n"
            f"- 接入状态：本段 + 开发规范已 commit 才是全团队可见的「仓库已接入」；`.workflow/local-docs.json` 只代表本机已绑定。查询用 `layout_setup.py status --repo .`\n"
            f"- 未接入/本机未绑定：跑 `/workflow-join`；共识/契约/Design/QA/记录在文档仓，本仓只放代码、测试与开发规范"
        )
        write_if_changed(
            agents_path,
            upsert_docs_pointer(agents_text, pointer_body),
            operations,
            f"{role}:AGENTS.md",
        )


def ensure_team_config_role_remote(team_path: Path, role: str, remote: str) -> bool:
    """当 `## 代码仓本地路径` 中该角色未登记 remote（如 N/A）时补写 remote，不写本机路径。"""
    if not remote:
        return False
    text = read(team_path)
    entry = read_team_repo_entry(team_path, role)
    if entry.get("remote"):
        return False
    pattern = re.compile(r"(?ms)^##\s+代码仓本地路径[ \t]*\r?\n.*?(?=^##\s|\Z)")
    m = pattern.search(text)
    if not m:
        return False
    block = m.group(0)
    line_re = re.compile(rf"(?m)^\s*[-*]?\s*{role}\s*[:：].*$")
    new_line = f'- {role}: {{ remote: "{remote}" }}'
    if line_re.search(block):
        new_block = line_re.sub(new_line, block, count=1)
    else:
        new_block = block.rstrip() + f"\n{new_line}\n"
    new_text = text[: m.start()] + new_block + text[m.end() :]
    ops: list[dict] = []
    changed = write_if_changed(team_path, new_text, ops, "")
    return changed


def _default_clone_target(root: Path, role: str, remote: str) -> Path:
    remote_name = remote.rstrip("/").split("/")[-1]
    if remote_name.endswith(".git"):
        remote_name = remote_name[:-4]
    target = root.parent / remote_name
    if target.resolve() == root.resolve():
        target = root.parent / f"{role}-{remote_name}"
    return target


def cmd_join(args: argparse.Namespace) -> int:
    root = Path(args.repo).resolve()
    role = args.role

    def fail(code: str, message: str, **extra: object) -> int:
        print(
            json.dumps(
                {"ok": False, "error": code, "message": message, "role": role, **extra},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    if (
        not (root / "workflow.config.json").is_file()
        and not (root / "docs/spec/团队配置.md").is_file()
    ):
        return fail(
            "NOT_ONBOARDED",
            "当前目录不是已接入的文档仓（缺 workflow.config.json / docs/spec/团队配置.md）；首次接入请用 apply",
        )
    try:
        business, docs_root = resolve_business_root(root, args.business)
    except ValueError as exc:
        code, _, message = str(exc).partition(":")
        return fail(code.strip() or "CONFIG_ERROR", message.strip())

    expected_remote = _configured_remote(root, docs_root, business, role)
    given_remote = (args.remote or "").strip()
    warnings: list[str] = []

    local: Path | None = expand_path(args.local, root) if args.local else None
    needs_clone = False
    clone_target: Path | None = None
    if local is not None and local.is_dir():
        local = local.resolve()
    elif local is not None or given_remote:
        if not given_remote:
            return fail(
                "LOCAL_NOT_FOUND", f"代码仓本机目录不存在：{local}，请检查 --local"
            )
        if local is None:
            local = _default_clone_target(root, role, given_remote)
            if local.is_dir() and (local / ".git").exists():
                # 已按默认目标 clone 过：直接复用本机目录，保证 remote-only 重跑幂等
                local = local.resolve()
            else:
                clone_target = local
                needs_clone = True
        else:
            clone_target = local
            needs_clone = True
    else:
        return fail(
            "LOCAL_OR_REMOTE_REQUIRED",
            "需要 --local <本机代码仓目录>，或 --remote <远程 URL>（确认后 clone）",
        )

    if (
        expected_remote
        and given_remote
        and _normalize_remote(expected_remote) != _normalize_remote(given_remote)
    ):
        if not getattr(args, "force", False):
            return fail(
                "REMOTE_MISMATCH",
                f"给定 remote（{given_remote}）与项目登记（{expected_remote}）不一致；确认无误加 --force",
                local_remote=given_remote,
                expected_remote=expected_remote,
            )
        warnings.append("REMOTE_MISMATCH_FORCED")

    operations: list[dict] = []
    if needs_clone:
        assert clone_target is not None
        if not getattr(args, "confirm_clone", False):
            print(
                json.dumps(
                    {
                        "ok": False,
                        "error": "CLONE_CONFIRMATION_REQUIRED",
                        "message": f"将 clone {given_remote} 到 {clone_target}；向用户确认后加 --confirm-clone",
                        "role": role,
                        "clone_target": str(clone_target),
                        "remote": given_remote,
                        "expected_remote": expected_remote,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 2
        clone_target.parent.mkdir(parents=True, exist_ok=True)
        proc = subprocess.run(
            ["git", "clone", given_remote, str(clone_target)],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            return fail(
                "CLONE_FAILED",
                f"clone 失败（{given_remote} -> {clone_target}）：{(proc.stderr or proc.stdout).strip()[:300]}",
                clone_target=str(clone_target),
                remote=given_remote,
            )
        local = clone_target.resolve()
        operations.append(
            {"op": "clone", "role": role, "remote": given_remote, "path": str(local)}
        )

    assert local is not None
    local_remote = ""
    if (local / ".git").exists():
        local_remote = _git_origin(local)
        if (
            expected_remote
            and local_remote
            and _normalize_remote(expected_remote) != _normalize_remote(local_remote)
            and not needs_clone
        ):
            if not getattr(args, "force", False):
                return fail(
                    "REMOTE_MISMATCH",
                    f"本机仓 remote（{local_remote}）与项目登记（{expected_remote}）不一致；确认无误加 --force",
                    local_remote=local_remote,
                    expected_remote=expected_remote,
                )
            warnings.append("REMOTE_MISMATCH_FORCED")
        if (
            not expected_remote
            and given_remote
            and local_remote
            and _normalize_remote(given_remote) != _normalize_remote(local_remote)
            and not needs_clone
        ):
            if not getattr(args, "force", False):
                return fail(
                    "REMOTE_MISMATCH",
                    f"给定 remote（{given_remote}）与本机仓 origin（{local_remote}）不一致；确认无误加 --force",
                    local_remote=local_remote,
                    expected_remote=given_remote,
                )
            warnings.append("REMOTE_MISMATCH_FORCED")
    elif not needs_clone:
        warnings.append("LOCAL_NOT_GIT_REPO")

    store = load_local_store(root)
    biz = dict(store["businesses"].get(business, {}))
    biz[role] = str(local)
    store["businesses"][business] = biz
    store_text = json.dumps(store, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    write_if_changed(root / LOCAL_STORE_REL, store_text, operations, LOCAL_STORE_REL)
    ensure_exclude_entry(root, ".workflow/", operations)
    write_local_docs_pointer(
        local, root, docs_root, "" if business == "default" else business, operations
    )
    ensure_gitignore_block(local, operations)

    team_path = docs_root / "docs/spec/团队配置.md"
    team_text = read(team_path)
    mode_m = re.search(r"(?m)^\s*[-*]\s*mode\s*:\s*([ABC])\s*$", team_text)
    mode = mode_m.group(1) if mode_m else "A"
    try:
        docs_root_rel = docs_root.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        docs_root_rel = "."
    if not docs_root_rel:
        docs_root_rel = "."
    remote_docs = ""
    remote_m = re.search(r"docs_repo_remote:\s*(\S+)", team_text)
    if remote_m:
        remote_docs = remote_m.group(1)
    elif (root / ".git").exists():
        remote_docs = _git_origin(root)

    seed_role_dev_convention_and_pointer(
        local,
        role,
        mode,
        root,
        docs_root_rel,
        remote_docs,
        operations,
        warnings,
    )

    # 补齐共享登记中缺失的代码仓 remote（仅 remote，不写本机路径；不自动 commit/push）
    code_remote = expected_remote or given_remote or local_remote or _git_origin(local)
    remote_missing = False
    if not code_remote and local_remote == "" and (local / ".git").exists():
        remote_missing = True
        warnings.append(
            "REMOTE_URL_MISSING: 本机仓无 origin 且共享配置未登记该角色 remote；"
            "请向用户确认 git 地址后重跑 join --local <目录> --remote <url>（只补 remote，不 clone）"
        )
    shared_updates: list[str] = []
    if ensure_team_config_role_remote(team_path, role, code_remote):
        shared_updates.append(str(team_path))
        operations.append(
            {"op": "update-team-config-remote", "role": role, "path": str(team_path)}
        )
    cfg_path = root / "workflow.config.json"
    if cfg_path.is_file():
        try:
            cfg = load_workflow_config(cfg_path)
            entry = cfg.get("businesses", {}).get(business, {})
            repos_cfg = entry.get("code_repos")
            repos_cfg = dict(repos_cfg) if isinstance(repos_cfg, dict) else {}
            if code_remote and not repos_cfg.get(role):
                repos_cfg[role] = code_remote
                entry["code_repos"] = repos_cfg
                cfg["businesses"][business] = entry
                write_if_changed(
                    cfg_path,
                    json.dumps(cfg, ensure_ascii=False, indent=2) + "\n",
                    operations,
                    "workflow.config.json",
                )
                shared_updates.append(str(cfg_path))
        except ValueError as exc:
            warnings.append(f"workflow.config.json 更新跳过: {exc}")
    if shared_updates:
        warnings.append(
            "已补全共享配置中的代码仓 remote（"
            + ", ".join(shared_updates)
            + "），未自动 commit/push，请确认后提交"
        )
    ticket_hooks: list[dict] = []
    if getattr(args, "install_ticket_hooks", False):
        hook_targets: list[tuple[str, Path]] = [("docs", root.resolve())]
        seen_targets = {hook_targets[0][1]}
        if local.resolve() not in seen_targets:
            seen_targets.add(local.resolve())
            hook_targets.append((role, local.resolve()))
        for label, target in hook_targets:
            ticket_hooks.append(
                _install_ticket_hooks(target, docs_root, operations, warnings, label)
            )
    payload: dict[str, object] = {
        "ok": True,
        "business": business,
        "role": role,
        "local": str(local),
        "docs_repo": str(root),
        "docs_root": str(docs_root),
        "dev_convention": str(
            local
            / "docs/development"
            / f"{'backend' if role == 'be' else 'frontend'}-development-conventions.md"
        ),
        "shared_config_updated": shared_updates,
        "remote_missing": remote_missing,
        "changed": operations,
        "warnings": warnings,
        "ticket_hooks": ticket_hooks,
    }
    remote = expected_remote or given_remote
    if remote:
        payload["remote"] = remote
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def _git_show_head(repo: Path, rel: str) -> str | None:
    proc = subprocess.run(
        ["git", "-C", str(repo), "show", f"HEAD:{rel}"],
        capture_output=True,
        text=True,
    )
    return proc.stdout if proc.returncode == 0 else None


def _code_onboarding_status(local: Path, role: str | None = None) -> dict:
    """只读判定代码仓接入状态：区分工作区、HEAD 已提交、本机绑定三层。"""
    agents_rel = "AGENTS.md"
    agents_head = _git_show_head(local, agents_rel)
    agents_work = read(local / agents_rel)

    def convention_rel(name: str) -> str:
        return f"docs/development/{name}-development-conventions.md"

    wanted = [role] if role in ("be", "fe") else ["be", "fe"]
    conv_rels = [convention_rel("backend" if r == "be" else "frontend") for r in wanted]
    effective_role = role
    if effective_role not in ("be", "fe"):
        has_be = (local / convention_rel("backend")).is_file()
        has_fe = (local / convention_rel("frontend")).is_file()
        effective_role = (
            "be" if has_be and not has_fe else ("fe" if has_fe and not has_be else None)
        )

    def check_set(head: bool) -> dict:
        pointer = (
            (agents_head is not None and DOC_POINTER_BEGIN in agents_head)
            if head
            else (DOC_POINTER_BEGIN in agents_work)
        )
        conv = any(
            (
                _git_show_head(local, rel) is not None
                if head
                else (local / rel).is_file()
            )
            for rel in conv_rels
        )
        gi = _git_show_head(local, ".gitignore") if head else read(local / ".gitignore")
        return {
            "agents_pointer": pointer,
            "dev_convention": conv,
            "gitignore_managed": bool(gi and "# team-workflow:gitignore:begin" in gi),
        }

    work = check_set(head=False)
    committed = check_set(head=True)
    work_onboarded = work["agents_pointer"] and work["dev_convention"]
    committed_onboarded = committed["agents_pointer"] and committed["dev_convention"]

    where_rc, where_data = run_json(
        [
            sys.executable,
            str(Path(__file__).resolve()),
            "where",
            "--repo",
            str(local),
            "--role",
            "docs",
        ]
    )
    where_ok = where_rc == 0 and bool(where_data.get("ok"))
    local_docs_file = (local / LOCAL_DOCS_REL).is_file()
    docs_in_same_repo = where_ok and where_data.get("source") == "repo"
    local_bound = where_ok and (local_docs_file or docs_in_same_repo)
    docs_repo_local = where_data.get("path") if where_ok else None
    business = ""
    if local_docs_file:
        try:
            meta = json.loads(read(local / LOCAL_DOCS_REL))
            business = meta.get("business", "") if isinstance(meta, dict) else ""
        except json.JSONDecodeError:
            meta = {}
        if not docs_repo_local and isinstance(meta, dict) and meta.get("docs_repo"):
            cand = Path(str(meta["docs_repo"]))
            if cand.is_dir():
                docs_repo_local = str(cand.resolve())

    expected_remote = ""
    docs_root_for_cfg = None
    if local_docs_file:
        try:
            meta = json.loads(read(local / LOCAL_DOCS_REL))
            if isinstance(meta, dict) and meta.get("docs_root"):
                docs_root_for_cfg = Path(str(meta["docs_root"]))
        except json.JSONDecodeError:
            pass
    if docs_root_for_cfg and effective_role in ("be", "fe"):
        expected_remote = read_team_repo_entry(
            docs_root_for_cfg / "docs/spec/团队配置.md", effective_role
        ).get("remote", "")
    elif docs_repo_local and effective_role in ("be", "fe"):
        expected_remote = read_team_repo_entry(
            Path(docs_repo_local) / "docs/spec/团队配置.md", effective_role
        ).get("remote", "")

    origin = _git_origin(local)
    remote_match = None
    if expected_remote and origin:
        remote_match = _normalize_remote(expected_remote) == _normalize_remote(origin)

    actions: list[str] = []
    if not work_onboarded:
        summary = "本仓未接入工作流（缺少 AGENTS 指针或开发规范）"
        actions.append("跑 /workflow-join 绑定并生成规范，或按模式跑接入流程")
    elif not committed_onboarded:
        summary = "仅本机工作区有接入产物，尚未 commit：其他开发 pull 后仍看不到"
        actions.append(
            "提交并推送 AGENTS.md、.gitignore、docs/development/ 开发规范后，别人 pull 才可见"
        )
    elif not local_bound:
        summary = "仓库已接入（已提交入库），但本机尚未绑定文档仓（未 join）"
        actions.append(
            "本机跑 /workflow-join 写 .workflow/local-docs.json（不重跑项目接入）"
        )
    elif remote_match is False:
        summary = "仓库已接入且本机已绑定，但本仓 origin 与文档仓登记 remote 不一致"
        actions.append(
            "核对 origin 与团队配置 remote；确认无误后用 join --force 更新登记"
        )
    else:
        summary = "仓库已接入（已提交入库）且本机已绑定，可直接开发"

    return {
        "ok": True,
        "repo": str(local),
        "role": effective_role or "both",
        "worktree_onboarded": work_onboarded,
        "committed_onboarded": committed_onboarded,
        "worktree_checks": work,
        "committed_checks": committed,
        "local_bound": local_bound,
        "local_docs_file": local_docs_file,
        "docs_repo_local": docs_repo_local,
        "business": business,
        "origin_remote": origin,
        "expected_remote": expected_remote or None,
        "remote_match": remote_match,
        "summary": summary,
        "next_actions": actions,
        "where_rc": where_rc,
    }


def cmd_status(args: argparse.Namespace) -> int:
    """只读状态查询：绝不写文件、不 clone、不 commit。"""
    repo = Path(args.repo).resolve()
    args_role = getattr(args, "role", None)
    has_code_signal = (
        (repo / LOCAL_DOCS_REL).is_file()
        or DOC_POINTER_BEGIN in read(repo / "AGENTS.md")
        or (repo / "docs/development/backend-development-conventions.md").is_file()
        or (repo / "docs/development/frontend-development-conventions.md").is_file()
    )
    if args_role in ("be", "fe"):
        is_code_scope = True
    elif args_role == "docs":
        is_code_scope = False
    elif has_code_signal:
        is_code_scope = True
    else:
        is_code_scope = not (
            (repo / "docs/spec/团队配置.md").is_file()
            or (repo / "workflow.config.json").is_file()
        )
    if is_code_scope:
        payload = _code_onboarding_status(
            repo, role=args_role if args_role in ("be", "fe") else None
        )
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    try:
        business, docs_root = resolve_business_root(
            repo, getattr(args, "business", None)
        )
    except ValueError as exc:
        code, _, message = str(exc).partition(":")
        print(
            json.dumps(
                {"ok": False, "error": code.strip(), "message": message.strip()},
                ensure_ascii=False,
            )
        )
        return 1
    team_path = docs_root / "docs/spec/团队配置.md"
    mode_m = re.search(r"^\s*[-*]?\s*mode\s*[:：]\s*([ABC])\b", read(team_path), re.M)
    mode = mode_m.group(1) if mode_m else "A"
    roles: dict[str, object] = {}
    for r in ("be", "fe"):
        entry = read_team_repo_entry(team_path, r)
        registered = _configured_remote(repo, docs_root, business, r)
        where_args = [
            sys.executable,
            str(Path(__file__).resolve()),
            "where",
            "--repo",
            str(repo),
            "--role",
            r,
        ]
        if business != "default":
            where_args += ["--business", business]
        wrc, wdata = run_json(where_args)
        local_path = wdata.get("path") if wrc == 0 and wdata.get("ok") else None
        code_status = None
        if local_path:
            code_status = _code_onboarding_status(Path(local_path), role=r)
        if not registered and not local_path:
            summary = (
                "该角色 remote 未登记且本机未检出（如项目无此角色为 N/A；否则尚未接入）"
            )
        elif not registered:
            summary = "remote 未在团队配置登记，但本机已解析到代码仓目录"
        elif code_status is None:
            summary = "remote 已登记，但本机未检出/未 join 该代码仓（本机维度，不代表别人未接入）"
        else:
            summary = "remote 已登记；代码仓状态：" + code_status["summary"]
        roles[r] = {
            "remote_registered": bool(registered),
            "remote": registered or None,
            "origin_remote_in_config": entry.get("remote") or None,
            "local_path": local_path,
            "local_resolved": local_path is not None,
            "code_repo_status": code_status,
            "summary": summary,
        }
    print(
        json.dumps(
            {
                "ok": True,
                "scope": "docs",
                "repo": str(repo),
                "business": business,
                "mode": mode,
                "docs_root": str(docs_root),
                "team_config": str(team_path),
                "roles": roles,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name, fn in (("plan", cmd_plan), ("apply", cmd_apply), ("verify", cmd_verify)):
        p = sub.add_parser(name)
        p.add_argument("--mode", required=True, choices=("A", "B", "C"))
        p.add_argument(
            "--repo", default=".", help="主仓：A=docs repo；B=BE repo；C=项目仓"
        )
        p.add_argument("--project", default=None, help="模式 A 多项目业务标识")
        p.add_argument("--display-name", default=None)
        p.add_argument(
            "--docs-root", default=None, help="模式 A 在 docs repo 内的相对目录"
        )
        p.add_argument("--docs-remote", default=None)
        p.add_argument("--be-local", default=None)
        p.add_argument("--be-remote", default=None)
        p.add_argument("--fe-local", default=None)
        p.add_argument("--fe-remote", default=None)
        p.add_argument("--templates-dir", default=None)
        p.add_argument("--confirm", action="store_true")
        p.add_argument("--confirm-clone", action="store_true")
        p.add_argument("--skip-clone", action="store_true")
        if name == "apply":
            p.add_argument(
                "--install-ticket-hooks",
                action="store_true",
                help="可选：在文档仓与各本机代码仓安装 ticket 强关联 commit-msg/pre-commit hooks",
            )
        p.set_defaults(func=fn)
    where = sub.add_parser("where", help="解析本机代码仓/文档仓路径")
    where.add_argument("--repo", default=".", help="文档仓根（或代码仓根查 docs）")
    where.add_argument("--role", required=True, choices=("be", "fe", "docs"))
    where.add_argument("--business", "--project", dest="business", default=None)
    where.set_defaults(func=cmd_where)
    status = sub.add_parser(
        "status", help="只读查询代码仓/文档仓接入状态（区分已提交、工作区与本机绑定）"
    )
    status.add_argument("--repo", default=".", help="代码仓目录或文档仓目录")
    status.add_argument("--role", default=None, choices=("be", "fe", "docs"))
    status.add_argument("--business", "--project", dest="business", default=None)
    status.set_defaults(func=cmd_status)
    join = sub.add_parser(
        "join",
        help="新电脑/新开发：写本机指针并补开发规范（必要时补 remote，不重跑接入）",
    )
    join.add_argument("--repo", default=".", help="文档仓根")
    join.add_argument("--role", required=True, choices=("be", "fe"))
    join.add_argument(
        "--local",
        default=None,
        help="本机代码仓目录；不存在时配合 --remote 作 clone 目标",
    )
    join.add_argument(
        "--remote", default=None, help="远程 URL；本机没有代码仓时确认后 clone"
    )
    join.add_argument("--confirm-clone", action="store_true", help="确认执行 git clone")
    join.add_argument("--business", "--project", dest="business", default=None)
    join.add_argument("--force", action="store_true", help="remote 不匹配也继续")
    join.add_argument(
        "--install-ticket-hooks",
        action="store_true",
        help="可选：在文档仓与本机代码仓安装 ticket 强关联 commit-msg/pre-commit hooks",
    )
    join.set_defaults(func=cmd_join)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
