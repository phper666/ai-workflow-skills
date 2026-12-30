#!/usr/bin/env python3
"""commit/PR 与 ticket 强关联校验。

功能：
- 从 docs 仓 inputs/<slug>.json 读取 ticket 映射（canonical_ref/short_id/url）
- 校验 commit message / PR 描述必须包含 `Refs: <ticket url>`（local-file 用 canonical_ref）
- 禁止产品 ticket 使用 Closes/Fixes/Resolves 自动关闭（顺序 B：合并后验收才 Done）
- 校验 git 提交范围（默认 --base..--head）

用法：
  python3 scripts/commit_ticket_check.py --repo <code-repo> --docs-repo <docs-repo> --commit-msg-file <file>
  python3 scripts/commit_ticket_check.py --repo <code-repo> --base origin/main --head HEAD --pr-body-file <file> --json
  python3 scripts/commit_ticket_check.py --repo <code-repo> --check-mapping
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
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from ticket_identity import validate_mapping  # noqa: E402

REFS_RE = re.compile(r"(?im)^\s*Refs\s*:\s*(.+?)\s*$")
CLOSING_RE = re.compile(r"(?im)^\s*(close[sd]?|fix(?:es|ed)?|resolve[sd]?)\b.*$")


class CheckError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class SkipCheck(Exception):
    """非需求分支或独立 bug 分支不做 ticket 强校验。"""

    def __init__(self, reason: str, message: str):
        super().__init__(message)
        self.reason = reason
        self.message = message


REQUIREMENT_PREFIXES = ("feature/", "fix/", "hotfix/")


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
    )


def current_branch(repo: Path) -> str:
    proc = git(repo, "branch", "--show-current")
    return proc.stdout.strip() if proc.returncode == 0 else ""


def _candidate_docs_root(path: Path, business: str) -> Path | None:
    p = Path(path).expanduser()
    if not p.is_absolute():
        p = p.resolve()
    if not p.is_dir():
        return None
    if (p / "docs/spec/inputs").is_dir():
        return p
    if (p / "workflow.config.json").is_file():
        try:
            from workflow_config import resolve_business

            info = resolve_business(p, business=business or None)
            root = Path(info["docs_root"])
            if (root / "docs/spec/inputs").is_dir():
                return root
        except Exception:
            pass
    if business:
        alt = p / business
        if (alt / "docs/spec/inputs").is_dir():
            return alt
    return None


def resolve_docs_root(repo: Path, docs_repo_arg: str, business: str) -> Path:
    candidates: list[tuple[str, Path]] = []
    if docs_repo_arg:
        candidates.append(("--docs-repo", Path(docs_repo_arg)))
    env_docs = os.environ.get("AIWF_DOCS_REPO", "").strip()
    if env_docs:
        candidates.append(("AIWF_DOCS_REPO", Path(env_docs)))
    local_docs = repo / ".workflow/local-docs.json"
    if local_docs.is_file():
        try:
            data = json.loads(local_docs.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}
        if isinstance(data, dict):
            if not business and isinstance(data.get("business"), str):
                business = data["business"]
            for key in ("docs_root", "docs_repo"):
                value = data.get(key)
                if isinstance(value, str) and value.strip():
                    p = Path(value).expanduser()
                    candidates.append((f".workflow/local-docs.json:{key}", p))
                    if not p.is_absolute():
                        if data.get("docs_repo"):
                            candidates.append(
                                (
                                    f".workflow/local-docs.json:{key}",
                                    Path(data["docs_repo"]) / p,
                                )
                            )
                        candidates.append(
                            (f".workflow/local-docs.json:{key}", repo / p)
                        )
    candidates.append(("repo", repo))
    for label, path in candidates:
        found = _candidate_docs_root(path, business)
        if found is not None:
            return found
    raise CheckError(
        "DOCS_REPO_NOT_FOUND",
        "未找到已接入文档仓（含 docs/spec/inputs）：传 --docs-repo、设置 AIWF_DOCS_REPO 或先执行 layout_setup join",
    )


def _load_inputs(docs_root: Path) -> dict[str, tuple[str, dict, dict]]:
    out: dict[str, tuple[str, dict, dict]] = {}
    inputs_dir = docs_root / "docs/spec/inputs"
    if not inputs_dir.is_dir():
        return out
    for path in sorted(inputs_dir.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict):
            out[path.stem] = (
                str(path),
                data,
                data.get("ticket") if isinstance(data.get("ticket"), dict) else {},
            )
    return out


def resolve_ticket(
    repo: Path,
    docs_root: Path,
    *,
    slug: str = "",
    short_id: str = "",
    branch: str = "",
) -> tuple[str, dict, dict]:
    if not slug:
        if branch.startswith("feature/") and "/" not in branch[len("feature/") :]:
            slug = branch[len("feature/") :]
    inputs = _load_inputs(docs_root)
    if slug:
        if slug not in inputs:
            raise CheckError("INPUT_NOT_FOUND", f"未找到 docs/spec/inputs/{slug}.json")
        path, data, ticket = inputs[slug]
        return slug, data, ticket
    if branch.startswith(("fix/", "hotfix/")):
        wanted = branch.split("/", 1)[1]
        for candidate_slug, (path, data, ticket) in inputs.items():
            if (
                ticket.get("short_id") == wanted
                or ticket.get("canonical_ref") == wanted
            ):
                return candidate_slug, data, ticket
        raise SkipCheck(
            "ticket-mapping-not-found",
            f"分支 {branch} 未匹配到 short_id/canonical_ref={wanted} 的 inputs 映射；按独立 bug 跳过 ticket 强校验",
        )
    raise CheckError(
        "SLUG_REQUIRED",
        "无法从分支推导需求标识（需 feature/<slug>、fix/<short_id>、hotfix/<short_id> 或传 --slug）",
    )


def _ticket_expected(mapping: dict) -> tuple[str, str]:
    url = str(mapping.get("url") or "").strip()
    canonical = str(mapping.get("canonical_ref") or "").strip()
    short = str(mapping.get("short_id") or "").strip()
    if url.startswith(("http://", "https://")):
        return url, f"Refs: {url}"
    token = canonical or short
    return token, f"Refs: {token}"


def _line_mentions(line: str, mapping: dict) -> bool:
    url = str(mapping.get("url") or "").strip()
    canonical = str(mapping.get("canonical_ref") or "").strip()
    short = str(mapping.get("short_id") or "").strip()
    if url and url in line:
        return True
    if canonical and canonical in line:
        return True
    if short and short in line:
        return True
    m = re.search(r"#(\d+)\b", canonical)
    if m and re.search(rf"#{m.group(1)}\b", line):
        return True
    return False


def check_message(
    text: str, mapping: dict, label: str = "commit message"
) -> list[dict]:
    errors: list[dict] = []
    expected, refs_example = _ticket_expected(mapping)
    refs_lines = [m.group(1).strip() for m in REFS_RE.finditer(text or "")]
    if not refs_lines:
        errors.append(
            {
                "code": "MISSING_TICKET_REF",
                "message": f"{label} 缺少 {refs_example}（必须关联当前 ticket）",
            }
        )
    else:
        if not any(expected and expected in value for value in refs_lines):
            errors.append(
                {
                    "code": "TICKET_REF_MISMATCH",
                    "message": f"{label} 的 Refs 与当前 ticket 不匹配；期望 {refs_example}",
                }
            )
    for line in (text or "").splitlines():
        if CLOSING_RE.match(line) and _line_mentions(line, mapping):
            errors.append(
                {
                    "code": "CLOSING_KEYWORD_FORBIDDEN",
                    "message": (
                        f"{label} 不得用 Closes/Fixes/Resolves 关闭产品 ticket（顺序 B：合并后验收才 Done）；"
                        "请改用 Refs:"
                    ),
                    "line": line.strip(),
                }
            )
    return errors


def _git_commits(repo: Path, base: str, head: str) -> list[tuple[str, str]]:
    if not base:
        base = "origin/main"
    proc = git(repo, "rev-parse", "--verify", f"{base}^{{commit}}")
    if proc.returncode != 0:
        raise CheckError("BASE_NOT_FOUND", f"无法解析 base commit: {base}")
    spec = f"{base}..{head or 'HEAD'}"
    proc = git(repo, "log", "--no-merges", "--reverse", "--format=%H%x1f%B%x1e", spec)
    if proc.returncode != 0:
        raise CheckError(
            "GIT_LOG_FAILED", proc.stderr.strip() or f"git log {spec} 失败"
        )
    commits: list[tuple[str, str]] = []
    raw = proc.stdout
    for chunk in raw.split("\x1e"):
        chunk = chunk.strip("\n")
        if not chunk.strip():
            continue
        sha, _, body = chunk.partition("\x1f")
        commits.append((sha.strip(), body.strip()))
    return commits


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".", help="代码仓目录")
    parser.add_argument(
        "--docs-repo", default="", help="文档仓根目录（含 docs/spec/inputs）"
    )
    parser.add_argument("--business", default="", help="多业务文档仓的业务标识")
    parser.add_argument("--slug", default="", help="需求标识（默认从分支推导）")
    parser.add_argument("--branch", default="", help="覆盖当前分支名（测试用）")
    parser.add_argument(
        "--commit-msg-file", default="", help="校验单条 commit message 文件"
    )
    parser.add_argument("--pr-body-file", default="", help="校验 PR 描述文件")
    parser.add_argument("--base", default="", help="提交范围 base（如 origin/main）")
    parser.add_argument("--head", default="HEAD", help="提交范围 head（默认 HEAD）")
    parser.add_argument(
        "--check-mapping",
        action="store_true",
        help="只检查当前分支 ticket 映射（pre-commit hook）",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    repo = Path(args.repo).resolve()
    errors: list[dict] = []
    result: dict = {"ok": False, "repo": str(repo)}
    try:
        branch = args.branch or current_branch(repo)
        result["branch"] = branch
        if not args.slug and branch and not branch.startswith(REQUIREMENT_PREFIXES):
            raise SkipCheck(
                "not-requirement-branch",
                f"分支 {branch} 非需求分支（feature/fix/hotfix），跳过 ticket 强校验",
            )
        docs_root = resolve_docs_root(repo, args.docs_repo, args.business)
        slug, _data, ticket = resolve_ticket(
            repo, docs_root, slug=args.slug, branch=branch
        )
        if not ticket:
            raise CheckError(
                "TICKET_MAPPING_MISSING",
                f"inputs/{slug}.json 缺少 ticket 映射（canonical_ref/short_id/url）；先创建 ticket 并写入映射",
            )
        mapping_errors = validate_mapping(ticket)
        if mapping_errors:
            raise CheckError(
                mapping_errors[0]["code"],
                "; ".join(e["message"] for e in mapping_errors),
            )
        result.update(
            {
                "docs_root": str(docs_root),
                "branch": branch,
                "slug": slug,
                "ticket": ticket,
            }
        )
        if args.commit_msg_file:
            path = Path(args.commit_msg_file)
            if not path.is_file():
                raise CheckError(
                    "MSG_FILE_NOT_FOUND", f"找不到 commit message 文件: {path}"
                )
            msg = path.read_text(encoding="utf-8")
            errors.extend(check_message(msg, ticket, "commit message"))
        if args.pr_body_file:
            path = Path(args.pr_body_file)
            if not path.is_file():
                raise CheckError("PR_FILE_NOT_FOUND", f"找不到 PR 描述文件: {path}")
            pr = path.read_text(encoding="utf-8")
            errors.extend(check_message(pr, ticket, "PR 描述"))
        if (
            not args.commit_msg_file
            and not args.pr_body_file
            and not args.check_mapping
        ):
            commits = _git_commits(repo, args.base, args.head)
            result["commit_count"] = len(commits)
            for sha, msg in commits:
                for err in check_message(msg, ticket, f"commit {sha[:8]}"):
                    err["commit"] = sha
                    errors.append(err)
    except SkipCheck as exc:
        result["skipped"] = True
        result["skip_reason"] = exc.reason
        result["skip_message"] = exc.message
    except CheckError as exc:
        errors.append({"code": exc.code, "message": exc.message})
    except Exception as exc:  # noqa: BLE001
        errors.append({"code": "CHECK_ERROR", "message": str(exc)})

    result["errors"] = errors
    result["ok"] = not errors
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if errors:
            for err in errors:
                print(f"FAIL {err.get('code')}: {err.get('message')}", file=sys.stderr)
        elif result.get("skipped"):
            print(f"SKIP {result.get('skip_reason')}: {result.get('skip_message')}")
        else:
            ticket = result.get("ticket") or {}
            print(
                f"OK ticket={ticket.get('canonical_ref')} short_id={ticket.get('short_id')} "
                f"refs={_ticket_expected(ticket)[1]}"
            )
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
