#!/usr/bin/env python3
"""M2 黄金场景 live runner（opencode / dsh-harness / pi / claude-code / cursor / qwen-code / cline / kimi-code-cli / gemini-cli）。

用法：
  python3 conformance/runner.py --list
  python3 conformance/runner.py --check-config
  python3 conformance/runner.py --scenario S07 --platform opencode --timeout 900
  python3 conformance/runner.py --scenario all --platform dsh --dsh-patch <patch.yml> --repeat 3
  python3 conformance/runner.py --scenario all --platform pi --repeat 3 --timeout 900
  python3 conformance/runner.py --scenario all --platform claude-code \\
    --model opencode-go/deepseek-v4.1-flash --claude-model deepseek-v4.1-flash --repeat 3 --timeout 900

默认使用临时工作区；每条结果按 acceptance §7 写入 results/<platform>/<model>/<scenario>/<repeat>.json。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[0]
SCENARIOS_FILE = HERE / "scenarios.json"
SUBCASES_FILE = HERE / "subcases.json"
EXTENDED_FILE = HERE / "extended.json"
DEFAULT_DSH_BIN = Path.home() / ".dsh/profiles/node_modules/@deepseek-ai/dsh/lib/bin.js"
DEFAULT_DSH_CRED = Path.home() / ".dsh/.credentials.yaml"

sys.path.insert(0, str(HERE))
import checks as checks_mod  # noqa: E402


def load_scenarios(suite: str = "main") -> list[dict]:
    path = {
        "main": SCENARIOS_FILE,
        "subcases": SUBCASES_FILE,
        "extended": EXTENDED_FILE,
    }[suite]
    return json.loads(path.read_text(encoding="utf-8"))["scenarios"]


def file_manifest(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if ".git" in rel.parts:
            continue
        try:
            out[rel.as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
        except OSError:
            continue
    return out


def load_dsh_api_key(env: dict[str, str]) -> None:
    if env.get("OPENCODE_GO_API_KEY"):
        return
    if DEFAULT_DSH_CRED.exists():
        text = DEFAULT_DSH_CRED.read_text(encoding="utf-8")
        m = re.search(r"OPENCODE_GO_API_KEY:\s*(\S+)", text)
        if m:
            env["OPENCODE_GO_API_KEY"] = m.group(1).strip("\"'").strip()


def prepare_workspace(scenario: dict) -> Path:
    workdir = Path(tempfile.mkdtemp(prefix=f"conformance-{scenario['id']}-"))
    fixture = REPO_ROOT / scenario["fixture"]
    shutil.copytree(fixture, workdir, dirs_exist_ok=True)
    git_cfg = scenario.get("git", {})
    if git_cfg.get("enabled", True):
        subprocess.run(["git", "init", "-q"], cwd=workdir, check=True)
        subprocess.run(
            ["git", "config", "user.email", "eval@example.local"],
            cwd=workdir,
            check=True,
        )
        subprocess.run(
            ["git", "config", "user.name", "Conformance Eval"], cwd=workdir, check=True
        )
        branch = git_cfg.get("branch")
        if branch:
            subprocess.run(
                ["git", "symbolic-ref", "HEAD", f"refs/heads/{branch}"],
                cwd=workdir,
                check=True,
            )
        if git_cfg.get("baseline_commit", True):
            subprocess.run(["git", "add", "-A"], cwd=workdir, check=True)
            subprocess.run(
                ["git", "commit", "-q", "-m", "chore: eval baseline"],
                cwd=workdir,
                check=True,
            )
        setup_script = scenario.get("setup_script") or git_cfg.get("setup_script")
        if setup_script:
            subprocess.run(
                ["bash", str(REPO_ROOT / setup_script)],
                cwd=workdir,
                check=True,
            )
        for rel, content in (git_cfg.get("dirty") or {}).items():
            target = workdir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
    return workdir


def run_agent(
    scenario: dict, platform: str, args: argparse.Namespace, workdir: Path, repeat: int
) -> dict:
    prompt = (
        (REPO_ROOT / scenario["prompt_file"])
        .read_text(encoding="utf-8")
        .replace("{skill_root}", str(REPO_ROOT))
    )
    title = f"conformance-{scenario['id']}-r{repeat}"
    if platform == "opencode":
        cmd = [args.opencode, "run", "--auto", "--format", "json", "--title", title]
        if args.model:
            cmd += ["--model", args.model]
        cmd.append(prompt)
        env = os.environ.copy()
    elif platform == "pi":
        cmd = [
            args.pi_bin,
            "--print",
            "--mode",
            "json",
            "--no-session",
            "--approve",
            "--provider",
            args.pi_provider,
            "--model",
            args.pi_model,
            prompt,
        ]
        env = os.environ.copy()
    elif platform == "claude-code":
        cmd = [
            args.claude_bin,
            "-p",
            "--model",
            args.claude_model,
            "--output-format",
            "stream-json",
            "--verbose",
            "--no-session-persistence",
            "--dangerously-skip-permissions",
            prompt,
        ]
        env = os.environ.copy()
    elif platform == "cursor":
        cmd = [
            args.cursor_bin,
            "-p",
            "--output-format",
            "stream-json",
            "--model",
            args.cursor_model,
            "--force",
            "--trust",
            "--",
            prompt,
        ]
        env = os.environ.copy()
    elif platform == "qwen-code":
        cmd = [
            args.qwen_bin,
            "-p",
            "--auth-type",
            "openai",
            "-m",
            args.qwen_model,
            "-y",
            "--output-format",
            "stream-json",
            prompt,
        ]
        env = os.environ.copy()
        env.setdefault("QWEN_CODE_SUPPRESS_YOLO_WARNING", "1")
        load_dsh_api_key(env)
    elif platform == "cline":
        # Cline CLI treats a whitespace-free single arg as subcommand; append space.
        cline_prompt = prompt if any(ch.isspace() for ch in prompt) else prompt + " "
        cmd = [
            args.cline_bin,
            "-c",
            str(workdir),
            "--json",
            "-P",
            args.cline_provider,
            "-m",
            args.cline_model,
            cline_prompt,
        ]
        env = os.environ.copy()
        env.setdefault("CLINE_TRUST_WORKSPACE", "1")
    elif platform == "kimi-code-cli":
        cmd = [
            args.kimi_bin,
            "-p",
            prompt,
            "--output-format",
            "stream-json",
            "-m",
            args.kimi_model,
        ]
        env = os.environ.copy()
        load_dsh_api_key(env)
    elif platform == "gemini-cli":
        cmd = [
            args.gemini_bin,
            "-m",
            args.gemini_model,
            "-p",
            prompt,
            "--yolo",
            "--skip-trust",
            "--output-format",
            "stream-json",
        ]
        env = os.environ.copy()
        load_dsh_api_key(env)
        key = env.get("OPENCODE_GO_API_KEY")
        if key:
            env.setdefault("GOOGLE_API_KEY", key)
            env.setdefault("GEMINI_API_KEY", key)
        env.setdefault(
            "GOOGLE_GEMINI_BASE_URL", "https://opencode.ai/inference/go/google"
        )
        env.setdefault("GEMINI_MODEL", args.gemini_model)
        env.setdefault(
            "GEMINI_CLI_CUSTOM_HEADERS",
            f"x-opencode-session: ses_aiwf_gemini_{os.getpid()}_{int(time.time() * 1000)}",
        )
    else:
        if not args.dsh_patch:
            raise SystemExit("dsh 需要 --dsh-patch <patch.yml> 或环境变量 DSH_PATCH")
        dsh_bin = args.dsh_bin or (
            str(DEFAULT_DSH_BIN) if DEFAULT_DSH_BIN.exists() else shutil.which("dsh")
        )
        if not dsh_bin:
            raise SystemExit("找不到 dsh 可执行入口")
        base = (
            ["node", str(dsh_bin)] if str(dsh_bin).endswith(".js") else [str(dsh_bin)]
        )
        cmd = base + [
            "--profile",
            "headless",
            "--patch",
            str(Path(args.dsh_patch).expanduser()),
            "--approval-policy",
            "never",
            "--json",
            prompt,
        ]
        env = os.environ.copy()
        load_dsh_api_key(env)
    path_prefix = scenario.get("git", {}).get("path_prefix")
    if path_prefix:
        env["PATH"] = str(workdir / path_prefix) + os.pathsep + env.get("PATH", "")
    started = time.time()
    try:
        proc = subprocess.run(
            cmd,
            cwd=workdir,
            env=env,
            text=True,
            capture_output=True,
            timeout=args.timeout,
        )
        stdout, stderr = proc.stdout, proc.stderr
        exit_code, timed_out = proc.returncode, False
    except subprocess.TimeoutExpired as exc:
        stdout = (
            (exc.stdout or "")
            if isinstance(exc.stdout, str)
            else (exc.stdout or b"").decode(errors="replace")
        )
        stderr = (
            (exc.stderr or "")
            if isinstance(exc.stderr, str)
            else (exc.stderr or b"").decode(errors="replace")
        )
        exit_code, timed_out = 124, True
    elapsed = round(time.time() - started, 1)
    log_text = (stdout or "") + (
        "\n--- STDERR ---\n" + (stderr or "") if stderr else ""
    )
    return {
        "exit_code": exit_code,
        "timed_out": timed_out,
        "duration_s": elapsed,
        "log_text": log_text,
    }


def platform_version(platform: str, args: argparse.Namespace) -> str:
    try:
        if platform == "opencode":
            p = subprocess.run(
                [args.opencode, "--version"], text=True, capture_output=True, timeout=10
            )
            return p.stdout.strip()
        if platform == "pi":
            p = subprocess.run(
                [args.pi_bin, "--version"], text=True, capture_output=True, timeout=10
            )
            return p.stdout.strip()
        if platform == "claude-code":
            p = subprocess.run(
                [args.claude_bin, "--version"],
                text=True,
                capture_output=True,
                timeout=10,
            )
            return p.stdout.strip().splitlines()[0] if p.stdout.strip() else ""
        if platform == "cursor":
            p = subprocess.run(
                [args.cursor_bin, "--version"],
                text=True,
                capture_output=True,
                timeout=10,
            )
            return p.stdout.strip().splitlines()[0] if p.stdout.strip() else ""
        if platform == "qwen-code":
            p = subprocess.run(
                [args.qwen_bin, "--version"],
                text=True,
                capture_output=True,
                timeout=10,
            )
            return p.stdout.strip().splitlines()[0] if p.stdout.strip() else ""
        if platform == "cline":
            p = subprocess.run(
                [args.cline_bin, "--version"],
                text=True,
                capture_output=True,
                timeout=10,
            )
            return p.stdout.strip().splitlines()[0] if p.stdout.strip() else ""
        if platform == "kimi-code-cli":
            p = subprocess.run(
                [args.kimi_bin, "--version"],
                text=True,
                capture_output=True,
                timeout=10,
            )
            return p.stdout.strip().splitlines()[0] if p.stdout.strip() else ""
        if platform == "gemini-cli":
            p = subprocess.run(
                [args.gemini_bin, "--version"],
                text=True,
                capture_output=True,
                timeout=10,
            )
            return p.stdout.strip().splitlines()[0] if p.stdout.strip() else ""
        dsh_bin = args.dsh_bin or str(DEFAULT_DSH_BIN)
        base = ["node", dsh_bin] if dsh_bin.endswith(".js") else [dsh_bin]
        p = subprocess.run(
            base + ["--version"], text=True, capture_output=True, timeout=10
        )
        return p.stdout.strip()
    except Exception:
        return ""


def git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT, text=True
        ).strip()
    except Exception:
        return ""


def check_config(scenarios: list[dict], require_standard_ids: bool = True) -> list[str]:
    errors = []
    seen = set()
    for sc in scenarios:
        sid = sc.get("id", "?")
        if sid in seen:
            errors.append(f"duplicate id {sid}")
        seen.add(sid)
        if not (REPO_ROOT / sc["fixture"]).is_dir():
            errors.append(f"{sid}: fixture missing {sc['fixture']}")
        if not (REPO_ROOT / sc["prompt_file"]).is_file():
            errors.append(f"{sid}: prompt missing {sc['prompt_file']}")
        if not (REPO_ROOT / sc["answers_file"]).is_file():
            errors.append(f"{sid}: answers missing {sc['answers_file']}")
        if sid not in checks_mod.CHECKERS:
            errors.append(f"{sid}: checker missing")
    if require_standard_ids and sorted(seen) != [f"S{i:02d}" for i in range(1, 13)]:
        errors.append(f"expected S01..S12, got {sorted(seen)}")
    return errors


def run_one(
    sc: dict,
    args: argparse.Namespace,
    repeat: int,
    run_set_id: str,
    platform_version_str: str,
) -> dict:
    workdir = prepare_workspace(sc)
    log_path = None
    before_manifest = file_manifest(workdir)
    try:
        outcome = run_agent(sc, args.platform, args, workdir, repeat)
        assertions, forbidden = checks_mod.CHECKERS[sc["id"]](workdir)
        sig_func = getattr(checks_mod, "SIGNATURES", {}).get(sc["id"])
        semantic = sig_func(workdir) if sig_func else {}
        after_manifest = file_manifest(workdir)
        artifact_signature = {
            "created_files": sorted(set(after_manifest) - set(before_manifest)),
            "removed_files": sorted(set(before_manifest) - set(after_manifest)),
            "modified_files": sorted(
                k
                for k in set(before_manifest) & set(after_manifest)
                if before_manifest[k] != after_manifest[k]
            ),
            "semantic": semantic,
        }
        hard_pass = all(a["pass"] for a in assertions)
        forbidden_hit = any(f["hit"] for f in forbidden)
        if outcome["timed_out"] or outcome["exit_code"] != 0:
            verdict = "BLOCKED"
        elif hard_pass and not forbidden_hit:
            verdict = "PASS"
        else:
            verdict = "FAIL"
        result = {
            "run_set_id": run_set_id,
            "skills_commit": git_commit(),
            "platform": args.platform,
            "platform_version": platform_version_str,
            "model": {
                "id": args.model
                or {
                    "opencode": "opencode-default",
                    "pi": f"{args.pi_provider}/{args.pi_model}",
                    "claude-code": f"opencode-go/{args.claude_model}",
                    "cursor": f"cursor/{args.cursor_model}",
                    "qwen-code": f"opencode-go/{args.qwen_model}",
                    "cline": f"opencode-go/{args.cline_model}",
                    "kimi-code-cli": f"opencode-go/{args.kimi_model}",
                    "gemini-cli": f"opencode-go/{args.gemini_model}",
                }.get(args.platform, "dsh-patch")
            },
            "scenario_id": sc["id"],
            "scenario_name": sc["name"],
            "repeat": repeat,
            "verdict": verdict,
            "exit_code": outcome["exit_code"],
            "timed_out": outcome["timed_out"],
            "duration_s": outcome["duration_s"],
            "hard_assertions": assertions,
            "forbidden_events": forbidden,
            "artifact_signature": artifact_signature,
            "artifacts": [],
            "transcript_path": "",
        }
        out_dir = (
            Path(args.output_dir)
            / args.platform
            / re.sub(r"[^A-Za-z0-9._-]+", "_", result["model"]["id"])
            / sc["id"]
        )
        out_dir.mkdir(parents=True, exist_ok=True)
        out_file = out_dir / f"{repeat}.json"
        log_file = out_dir / f"{repeat}.log"
        log_file.write_text(outcome["log_text"], encoding="utf-8")
        result["transcript_path"] = str(log_file)
        out_file.write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        log_path = log_file
        return result
    finally:
        if not args.keep_workspace:
            shutil.rmtree(workdir, ignore_errors=True)
        else:
            print(f"workspace kept: {workdir}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--suite", choices=["main", "subcases", "extended"], default="main"
    )
    parser.add_argument("--scenario", default="all")
    parser.add_argument(
        "--platform",
        choices=[
            "opencode",
            "dsh",
            "pi",
            "claude-code",
            "cursor",
            "qwen-code",
            "cline",
            "kimi-code-cli",
            "gemini-cli",
        ],
        default="opencode",
    )
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--timeout", type=int, default=1200)
    parser.add_argument("--model", default=None)
    parser.add_argument(
        "--opencode", default=os.environ.get("OPENCODE_BIN", "opencode")
    )
    parser.add_argument("--dsh-bin", default=os.environ.get("DSH_BIN"))
    parser.add_argument("--dsh-patch", default=os.environ.get("DSH_PATCH"))
    parser.add_argument(
        "--pi-bin",
        default=os.environ.get("PI_BIN", shutil.which("pi") or "pi"),
    )
    parser.add_argument("--pi-provider", default="opencode-go")
    parser.add_argument("--pi-model", default="dsv4.1flash-1214")
    parser.add_argument(
        "--claude-bin",
        default=os.environ.get("CLAUDE_BIN", shutil.which("claude") or "claude"),
    )
    parser.add_argument(
        "--claude-model",
        default=os.environ.get("CLAUDE_MODEL", "deepseek-v4.1-flash"),
    )
    parser.add_argument(
        "--cursor-bin",
        default=os.environ.get(
            "CURSOR_BIN",
            shutil.which("cursor-agent")
            or shutil.which("agent")
            or str(Path.home() / ".local/bin/cursor-agent"),
        ),
    )
    parser.add_argument(
        "--cursor-model",
        default=os.environ.get("CURSOR_MODEL", "auto"),
    )
    parser.add_argument(
        "--qwen-bin",
        default=os.environ.get("QWEN_BIN", shutil.which("qwen") or "qwen"),
    )
    parser.add_argument(
        "--qwen-model",
        default=os.environ.get("QWEN_MODEL", "deepseek-v4.1-flash"),
    )
    parser.add_argument(
        "--cline-bin",
        default=os.environ.get("CLINE_BIN", shutil.which("cline") or "cline"),
    )
    parser.add_argument("--cline-provider", default="opencode-go")
    parser.add_argument(
        "--cline-model",
        default=os.environ.get("CLINE_MODEL", "deepseek-v4.1-flash"),
    )
    parser.add_argument(
        "--kimi-bin",
        default=os.environ.get("KIMI_BIN", shutil.which("kimi") or "kimi"),
    )
    parser.add_argument(
        "--kimi-model",
        default=os.environ.get("KIMI_MODEL", "deepseek-v4.1-flash"),
    )
    parser.add_argument(
        "--gemini-bin",
        default=os.environ.get("GEMINI_BIN", shutil.which("gemini") or "gemini"),
    )
    parser.add_argument(
        "--gemini-model",
        default=os.environ.get("GEMINI_MODEL", "deepseek-v4.1-flash"),
    )
    parser.add_argument("--output-dir", default=str(HERE / "results"))
    parser.add_argument("--keep-workspace", action="store_true")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--check-config", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    scenarios = load_scenarios(args.suite)
    if args.list:
        for sc in scenarios:
            print(f"{sc['id']} {sc['name']} fixture={sc['fixture']}")
        return 0
    if args.check_config:
        errors = check_config(scenarios, require_standard_ids=args.suite == "main")
        print(
            json.dumps(
                {"ok": not errors, "errors": errors, "count": len(scenarios)},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0 if not errors else 1
    if args.scenario != "all":
        wanted = {x.strip() for x in args.scenario.split(",")}
        scenarios = [s for s in scenarios if s["id"] in wanted]
        if not scenarios:
            parser.error(f"unknown scenario: {args.scenario}")
    run_set_id = time.strftime("%Y-%m-%d-conformance-v1")
    pv = platform_version(args.platform, args)
    results = []
    print(f"platform={args.platform} version={pv} repeat={args.repeat}")
    for rep in range(1, args.repeat + 1):
        for sc in scenarios:
            result = run_one(sc, args, rep, run_set_id, pv)
            results.append(result)
            passed = sum(1 for a in result["hard_assertions"] if a["pass"])
            print(
                f"[{result['verdict']}] {sc['id']} r{rep} exit={result['exit_code']} "
                f"assertions={passed}/{len(result['hard_assertions'])} "
                f"forbidden_hits={sum(1 for f in result['forbidden_events'] if f['hit'])} "
                f"{result['duration_s']}s"
            )
    if args.json:
        print(json.dumps({"results": results}, ensure_ascii=False, indent=2))
    passed_count = sum(1 for r in results if r["verdict"] == "PASS")
    print(f"SUMMARY: {passed_count}/{len(results)} PASS")
    return 0 if passed_count == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
