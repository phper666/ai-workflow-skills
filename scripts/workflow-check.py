#!/usr/bin/env python3
"""一键工作流校验与证据汇总（确定性，stdlib only）。

自动发现仓库中的共识/契约/设计/记录/变更摘要，调用 scripts/validate 校验器，
并按需运行项目测试、lessons lint、git diff --check，输出统一 JSON 证据。

用法：
  python3 scripts/workflow-check.py [--repo .] [--evidence .workflow/evidence/latest.json]
                                    [--skip-tests] [--skip-git] [--test-cmd "npm test"]
退出码：0 全部通过；1 有失败项；2 用法/环境错误。
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import shutil
import subprocess
import sys
from pathlib import Path

from workflow_config import ConfigError, resolve_scope

TOOL_REPO = Path(__file__).resolve().parents[1]
VALIDATOR_DIR = Path(__file__).resolve().parent / "validate"
LESSONS_TOOL = (
    TOOL_REPO / "core/skills/phper666-teamflow-lesson-deposit/scripts/lessons_tool.py"
)
OUTPUT_LIMIT = 4000


def tail(text: str, limit: int = OUTPUT_LIMIT) -> str:
    return text if len(text) <= limit else text[-limit:]


def run_command(argv: list[str], cwd: Path, timeout: int = 300) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            argv,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return proc.returncode, proc.stdout, proc.stderr
    except FileNotFoundError:
        return 127, "", f"command not found: {argv[0]}"
    except subprocess.TimeoutExpired:
        return 124, "", f"command timeout after {timeout}s: {' '.join(argv)}"


def discover_records(repo: Path) -> list[Path]:
    records_dir = repo / "docs/records"
    if not records_dir.is_dir():
        return []
    found: list[Path] = []
    for path in sorted(records_dir.glob("*.md")):
        if path.name.endswith("-record.md"):
            found.append(path)
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if "## 实现记录" in text and "## 核验记录" in text:
            found.append(path)
    return found


def discover_contracts(repo: Path) -> list[tuple[Path, Path | None]]:
    pairs: list[tuple[Path, Path | None]] = []
    for md in sorted((repo / "docs/api").glob("*-api-contract.md")):
        base = md.name[: -len("-api-contract.md")]
        candidates = [
            md.with_name(f"{base}-openapi.yaml"),
            md.with_suffix(".yaml"),
        ]
        yaml = next((path for path in candidates if path.is_file()), None)
        pairs.append((md, yaml))
    return pairs


def build_checks(
    repo: Path,
    *,
    skip_tests: bool,
    skip_git: bool,
    test_cmd: str | None,
    git_repo: Path | None = None,
) -> list[dict]:
    checks: list[dict] = []

    def add_validator(name: str, script: str, args: list[str]) -> None:
        validator = VALIDATOR_DIR / script
        argv = ["bash", str(validator), *args]
        code, stdout, stderr = run_command(argv, repo)
        violations: list[dict] = []
        parsed_ok = None
        try:
            payload = json.loads(stdout) if stdout.strip() else None
        except json.JSONDecodeError:
            payload = None
        if isinstance(payload, dict):
            parsed_ok = bool(payload.get("ok"))
            if isinstance(payload.get("violations"), list):
                violations = payload["violations"]
        ok = code == 0 and (parsed_ok is not False)
        check = {
            "name": name,
            "kind": "validator",
            "command": argv,
            "exit_code": code,
            "ok": ok,
            "violations": violations,
        }
        if parsed_ok is None and stdout.strip():
            check["output"] = tail(stdout)
        if stderr.strip():
            check["stderr"] = tail(stderr)
        checks.append(check)

    def rel(path: Path) -> str:
        try:
            return path.relative_to(repo).as_posix()
        except ValueError:
            return str(path)

    consensus_files = sorted((repo / "docs/spec").glob("共识-*.md"))
    for path in consensus_files:
        add_validator(f"consensus:{rel(path)}", "validate-consensus.sh", [rel(path)])

    for md, yaml in discover_contracts(repo):
        args = [rel(md)]
        if yaml is not None:
            args.append(rel(yaml))
        add_validator(f"contract:{rel(md)}", "validate-contract.sh", args)

    for path in sorted((repo / "docs/design").glob("*-design.md")):
        add_validator(f"design:{rel(path)}", "validate-design.sh", [rel(path)])

    for path in discover_records(repo):
        add_validator(f"record:{rel(path)}", "validate-record.sh", [rel(path)])

    change_files: list[Path] = []
    l1 = repo / "docs/spec/变更摘要.md"
    if l1.is_file():
        change_files.append(l1)
    change_files.extend(sorted((repo / "docs/spec").glob("变更摘要-*.md")))
    for path in change_files:
        add_validator(f"change:{rel(path)}", "validate-change.sh", [rel(path)])

    intake_files = sorted((repo / "docs/spec/inputs").glob("*.json"))
    for path in intake_files:
        add_validator(f"intake:{rel(path)}", "validate-intake.sh", [rel(path), "."])

    index_file = repo / "docs/spec/输入索引.md"
    if intake_files or index_file.is_file():
        index_script = Path(__file__).resolve().parent / "intake-index.py"
        if index_script.is_file():
            argv = [sys.executable, str(index_script), "check", "--repo", "."]
            code, stdout, stderr = run_command(argv, repo, timeout=60)
            violations: list[dict] = []
            parsed_ok = None
            try:
                payload = json.loads(stdout) if stdout.strip() else None
            except json.JSONDecodeError:
                payload = None
            if isinstance(payload, dict):
                parsed_ok = bool(payload.get("ok"))
                if isinstance(payload.get("violations"), list):
                    violations = payload["violations"]
            check = {
                "name": "intake:index",
                "kind": "validator",
                "command": argv,
                "exit_code": code,
                "ok": code == 0 and parsed_ok is not False,
                "violations": violations,
            }
            if stderr.strip():
                check["stderr"] = tail(stderr)
            checks.append(check)

    consistency_script = (
        Path(__file__).resolve().parent / "validate-workflow-consistency.py"
    )
    if consensus_files and consistency_script.is_file():
        argv = [sys.executable, str(consistency_script), "--repo", "."]
        code, stdout, stderr = run_command(argv, repo, timeout=120)
        violations: list[dict] = []
        try:
            payload = json.loads(stdout) if stdout.strip() else None
        except json.JSONDecodeError:
            payload = None
        if isinstance(payload, dict) and isinstance(payload.get("violations"), list):
            violations = [
                {
                    "code": "WORKFLOW_CONSISTENCY",
                    "message": item,
                    "location": "cross-doc",
                }
                for item in payload["violations"]
            ]
        checks.append(
            {
                "name": "consistency:workflow",
                "kind": "consistency",
                "command": argv,
                "exit_code": code,
                "ok": code == 0,
                "violations": violations,
            }
        )

    artifact_checks = len(checks)
    if artifact_checks == 0:
        checks.append(
            {
                "name": "discover",
                "kind": "discovery",
                "exit_code": 1,
                "ok": False,
                "violations": [
                    {
                        "code": "NO_WORKFLOW_ARTIFACTS",
                        "message": "未发现共识/契约/设计/记录/变更摘要等标准产物",
                        "location": str(repo),
                    }
                ],
            }
        )

    lessons_dir = repo / "docs/lessons"
    if lessons_dir.is_dir() and LESSONS_TOOL.is_file():
        argv = [sys.executable, str(LESSONS_TOOL), "lint", "--repo", "."]
        code, stdout, stderr = run_command(argv, repo, timeout=60)
        checks.append(
            {
                "name": "lessons:lint",
                "kind": "lessons",
                "command": argv,
                "exit_code": code,
                "ok": code == 0,
                "output": tail((stdout + stderr).strip()),
            }
        )

    if not skip_tests:
        if test_cmd:
            argv_display = ["sh", "-c", test_cmd]
            code, stdout, stderr = run_command(argv_display, repo, timeout=600)
            checks.append(
                {
                    "name": "project-tests",
                    "kind": "tests",
                    "command": argv_display,
                    "exit_code": code,
                    "ok": code == 0,
                    "output": tail((stdout + stderr).strip()),
                }
            )
        else:
            package_json = repo / "package.json"
            if package_json.is_file():
                try:
                    pkg = json.loads(package_json.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    pkg = {}
                if isinstance(pkg.get("scripts"), dict) and pkg["scripts"].get("test"):
                    if shutil.which("npm") is None:
                        checks.append(
                            {
                                "name": "project-tests",
                                "kind": "tests",
                                "command": ["npm", "test"],
                                "exit_code": 127,
                                "ok": False,
                                "output": "npm not found",
                            }
                        )
                    else:
                        argv = ["npm", "test"]
                        code, stdout, stderr = run_command(argv, repo, timeout=600)
                        checks.append(
                            {
                                "name": "project-tests",
                                "kind": "tests",
                                "command": argv,
                                "exit_code": code,
                                "ok": code == 0,
                                "output": tail((stdout + stderr).strip()),
                            }
                        )

    git_root = git_repo or repo
    if not skip_git and (git_root / ".git").exists() and shutil.which("git"):
        argv = ["git", "diff", "--check"]
        code, stdout, stderr = run_command(argv, git_root, timeout=60)
        checks.append(
            {
                "name": "git:diff-check",
                "kind": "git",
                "command": argv,
                "exit_code": code,
                "ok": code == 0,
                "output": tail((stdout + stderr).strip()),
            }
        )

    return checks


def build_report(repo: Path, checks: list[dict]) -> dict:
    passed = sum(1 for check in checks if check["ok"])
    total = len(checks)
    failed = total - passed
    return {
        "ok": failed == 0,
        "repo": str(repo),
        "generated_at": _dt.date.today().isoformat(),
        "summary": {"total": total, "passed": passed, "failed": failed},
        "checks": checks,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--scope", help="方案 A 多业务文档仓的业务标识/别名")
    parser.add_argument("--evidence", help="输出证据 JSON 路径（相对 repo 或绝对路径）")
    parser.add_argument("--skip-tests", action="store_true")
    parser.add_argument("--skip-git", action="store_true")
    parser.add_argument("--test-cmd", help="自定义项目测试命令（经 sh -c 执行）")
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

    checks = build_checks(
        repo,
        skip_tests=args.skip_tests,
        skip_git=args.skip_git,
        test_cmd=args.test_cmd,
        git_repo=base_repo if repo != base_repo else None,
    )
    report = build_report(repo, checks)
    report["base_repo"] = str(base_repo)
    report["scope"] = args.scope or business.get("business_id")

    if args.evidence:
        evidence_path = Path(args.evidence)
        if not evidence_path.is_absolute():
            evidence_path = base_repo / evidence_path
        evidence_path.parent.mkdir(parents=True, exist_ok=True)
        evidence_path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
