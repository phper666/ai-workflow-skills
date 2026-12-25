#!/usr/bin/env python3
"""真实触发 eval runner：在 fresh session 中执行 evals/evals.json 的触发用例（当前 39 条，覆盖全部 14 个 skill 的 should_trigger / should_not_trigger；新增 5 条 intake 用例待 live 重跑）。

判定只看目标 skill 是否被 agent 通过 `skill` 工具实际加载：
- should_trigger：目标 skill 被加载 -> PASS
- should_not_trigger：目标 skill 未被加载 -> PASS

用法（仓库根执行）：
  python3 evals/trigger-eval/run_eval.py --platform opencode --model opencode-go/deepseek-v4.1-flash
  python3 evals/trigger-eval/run_eval.py --platform dsh --dsh-patch <profile patch.yml> --model deepseek-v4.1-flash
  python3 evals/trigger-eval/run_eval.py --platform pi --model opencode-go/dsv4.1flash-1214
  python3 evals/trigger-eval/run_eval.py --platform claude-code --model opencode-go/deepseek-v4.1-flash
  python3 evals/trigger-eval/run_eval.py --platform cline --model opencode-go/deepseek-v4.1-flash
  python3 evals/trigger-eval/run_eval.py --platform gemini-cli --model opencode-go/deepseek-v4.1-flash
  python3 evals/trigger-eval/run_eval.py --platform kimi-code-cli --model opencode-go/deepseek-v4.1-flash
  python3 evals/trigger-eval/run_eval.py --platform qwen-code --model opencode-go/deepseek-v4.1-flash
  python3 evals/trigger-eval/run_eval.py --platform opencode --case git-pr-001

说明：
- opencode 使用 `opencode run --auto --format json`；
- dsh 使用 `dsh --profile headless --patch <patch> --json`（patch 用于注入同模型 provider/default-model）；
- pi 使用 `pi --print --mode json --no-session --approve --provider opencode-go --model dsv4.1flash-1214`（模型显示名映射 API id `deepseek-v4.1-flash`；通过 `tool_execution_start` 的 read/bash SKILL.md 路径判定触发）；
- claude-code 使用 `claude -p --model deepseek-v4.1-flash --output-format stream-json --verbose --no-session-persistence --dangerously-skip-permissions`（通过 assistant `tool_use` 中 `Skill.input.skill` 判定触发；配置见 adapters/platform/claude-code.md）；
- cline 使用 `cline -c <workdir> --json -P opencode-go -m deepseek-v4.1-flash`（内置 opencode-go provider 自动带 `x-opencode-session`；`agent_event.contentType=tool` + `toolName=skills` 判定触发；见 adapters/platform/cline.md）；
- gemini-cli 使用 `gemini -m deepseek-v4.1-flash -p <prompt> --yolo --skip-trust --output-format stream-json`（需 `GOOGLE_GEMINI_BASE_URL`/`GOOGLE_API_KEY`/`GEMINI_API_KEY`/`GEMINI_CLI_CUSTOM_HEADERS` 与 `~/.gemini/settings.json` auth=gemini-api-key；`tool_use.tool_name=activate_skill` 判定触发；见 adapters/platform/gemini-cli.md）；
- kimi-code-cli 使用 `kimi -p <prompt> --output-format stream-json -m deepseek-v4.1-flash`（`~/.kimi-code/config.toml` 自定义 provider + customHeaders；assistant `tool_calls[].function.name=Skill` 判定触发；见 adapters/platform/kimi-code-cli.md）；
- qwen-code 使用 `qwen -p --auth-type openai -m deepseek-v4.1-flash -y --output-format stream-json`（`~/.qwen/settings.json` 自定义 provider + 动态 `${session_id}` header；assistant `tool_use.name=skill` 判定触发；见 adapters/platform/qwen-code.md）；
- 每条用例使用独立临时 git 仓库，不修改本仓库；需要对应 CLI 与本机模型凭证。
"""

from __future__ import annotations

import argparse
import concurrent.futures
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
REPO_ROOT = HERE.parents[1]
EVALS_FILE = REPO_ROOT / "evals/evals.json"
DEFAULT_DSH_BIN = Path.home() / ".dsh/profiles/node_modules/@deepseek-ai/dsh/lib/bin.js"
DEFAULT_DSH_CRED = Path.home() / ".dsh/.credentials.yaml"


def load_cases() -> list[dict]:
    data = json.loads(EVALS_FILE.read_text(encoding="utf-8"))
    return list(data["evals"])


def prepare_workspace() -> Path:
    workdir = Path(tempfile.mkdtemp(prefix="aiwf-trigger-"))
    (workdir / "README.md").write_text("# trigger eval fixture\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=workdir, check=True)
    subprocess.run(
        ["git", "config", "user.email", "eval@example.local"], cwd=workdir, check=True
    )
    subprocess.run(
        ["git", "config", "user.name", "Trigger Eval"], cwd=workdir, check=True
    )
    subprocess.run(["git", "add", "README.md"], cwd=workdir, check=True)
    subprocess.run(
        ["git", "commit", "-q", "-m", "chore: eval baseline"], cwd=workdir, check=True
    )
    return workdir


def load_dsh_api_key(env: dict[str, str]) -> None:
    if env.get("OPENCODE_GO_API_KEY"):
        return
    if DEFAULT_DSH_CRED.exists():
        text = DEFAULT_DSH_CRED.read_text(encoding="utf-8")
        m = re.search(r"OPENCODE_GO_API_KEY:\s*(\S+)", text)
        if m:
            env["OPENCODE_GO_API_KEY"] = m.group(1).strip("\"'").strip()


def run_opencode(case: dict, args: argparse.Namespace, workdir: Path) -> dict:
    cmd = [
        args.opencode,
        "run",
        "--auto",
        "--format",
        "json",
        "--title",
        f"trigger-{case['id']}",
    ]
    if args.model:
        cmd.extend(["--model", args.model])
    cmd.append(case["prompt"])
    started = time.time()
    try:
        proc = subprocess.run(
            cmd,
            cwd=workdir,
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
    triggered: list[str] = []
    final_text = ""
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get("type") == "tool_use":
            part = obj.get("part") or {}
            if part.get("tool") == "skill":
                state = part.get("state") or {}
                inp = state.get("input") or {}
                sid = inp.get("id") or inp.get("name")
                if sid:
                    triggered.append(str(sid))
        elif obj.get("type") == "text":
            part = obj.get("part") or {}
            final_text += part.get("text") or ""
    return {
        "triggered_skills": sorted(set(triggered)),
        "final_text": final_text,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "duration_s": round(time.time() - started, 1),
        "stderr": (stderr or "")[:1000],
    }


def run_dsh(case: dict, args: argparse.Namespace, workdir: Path) -> dict:
    if not args.dsh_patch:
        raise SystemExit("dsh 需要 --dsh-patch <patch.yml> 或环境变量 DSH_PATCH")
    dsh_bin = args.dsh_bin or (
        str(DEFAULT_DSH_BIN) if DEFAULT_DSH_BIN.exists() else shutil.which("dsh")
    )
    if not dsh_bin:
        raise SystemExit("找不到 dsh 可执行入口；请用 --dsh-bin 指定")
    if str(dsh_bin).endswith(".js"):
        base = ["node", str(dsh_bin)]
    else:
        base = [str(dsh_bin)]
    cmd = base + [
        "--profile",
        "headless",
        "--patch",
        str(Path(args.dsh_patch).expanduser()),
        "--approval-policy",
        "never",
        "--json",
        case["prompt"],
    ]
    env = os.environ.copy()
    load_dsh_api_key(env)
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
    triggered: list[str] = []
    final_text = ""
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get("type") == "tool_call" and obj.get("tool") == "skill":
            inp = obj.get("input") or {}
            sid = inp.get("name") or inp.get("id")
            if sid:
                triggered.append(str(sid))
        elif obj.get("type") == "final":
            final_text = obj.get("text") or final_text
    return {
        "triggered_skills": sorted(set(triggered)),
        "final_text": final_text,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "duration_s": round(time.time() - started, 1),
        "stderr": (stderr or "")[:1000],
    }


def run_pi(case: dict, args: argparse.Namespace, workdir: Path) -> dict:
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
        case["prompt"],
    ]
    started = time.time()
    try:
        proc = subprocess.run(
            cmd,
            cwd=workdir,
            env=os.environ.copy(),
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
    triggered: list[str] = []
    final_text = ""
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get("type") == "tool_execution_start":
            tool = obj.get("toolName")
            inp = obj.get("args") or {}
            sid = ""
            if tool == "skill":
                sid = inp.get("name") or inp.get("id") or ""
            else:
                raw = json.dumps(inp, ensure_ascii=False)
                m = re.search(r"([A-Za-z0-9_.-]+)/SKILL\.md", raw)
                if m:
                    sid = m.group(1)
            if sid:
                triggered.append(str(sid))
        elif obj.get("type") == "message_end":
            msg = obj.get("message") or {}
            if msg.get("role") == "assistant":
                content = msg.get("content") or []
                if isinstance(content, list):
                    for block in content:
                        if isinstance(block, dict) and block.get("type") == "text":
                            final_text += block.get("text") or ""
                elif isinstance(content, str):
                    final_text += content
    return {
        "triggered_skills": sorted(set(triggered)),
        "final_text": final_text,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "duration_s": round(time.time() - started, 1),
        "stderr": (stderr or "")[:1000],
    }


def run_claude_code(case: dict, args: argparse.Namespace, workdir: Path) -> dict:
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
        case["prompt"],
    ]
    started = time.time()
    try:
        proc = subprocess.run(
            cmd,
            cwd=workdir,
            env=os.environ.copy(),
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
    triggered: list[str] = []
    final_text = ""
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get("type") == "assistant":
            msg = obj.get("message") or {}
            content = msg.get("content") or []
            if not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    name = block.get("name")
                    inp = block.get("input") or {}
                    if name == "Skill":
                        sid = inp.get("skill") or inp.get("name") or inp.get("id")
                        if sid:
                            triggered.append(str(sid))
                    else:
                        raw = json.dumps(inp, ensure_ascii=False)
                        m = re.search(r"([A-Za-z0-9_.-]+)/SKILL\.md", raw)
                        if m:
                            triggered.append(m.group(1))
                elif block.get("type") == "text":
                    final_text += block.get("text") or ""
        elif obj.get("type") == "result" and isinstance(obj.get("result"), str):
            final_text = obj["result"]
    return {
        "triggered_skills": sorted(set(triggered)),
        "final_text": final_text,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "duration_s": round(time.time() - started, 1),
        "stderr": (stderr or "")[:1000],
    }


def run_cursor(case: dict, args: argparse.Namespace, workdir: Path) -> dict:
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
        case["prompt"],
    ]
    started = time.time()
    try:
        proc = subprocess.run(
            cmd,
            cwd=workdir,
            env=os.environ.copy(),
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
    triggered: list[str] = []
    final_text = ""
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get("type") == "tool_call" and obj.get("subtype") == "started":
            raw = json.dumps(obj.get("tool_call") or {}, ensure_ascii=False)
            m = re.search(r"([A-Za-z0-9_.-]+)/SKILL\.md", raw)
            if m:
                triggered.append(m.group(1))
        elif obj.get("type") == "assistant":
            msg = obj.get("message") or {}
            content = msg.get("content") or []
            if isinstance(content, list):
                for block in content:
                    if not isinstance(block, dict):
                        continue
                    if block.get("type") == "tool_use":
                        name = block.get("name")
                        inp = block.get("input") or {}
                        if name in ("Skill", "skill"):
                            sid = inp.get("skill") or inp.get("name") or inp.get("id")
                            if sid:
                                triggered.append(str(sid))
                        raw = json.dumps(inp, ensure_ascii=False)
                        m = re.search(r"([A-Za-z0-9_.-]+)/SKILL\.md", raw)
                        if m:
                            triggered.append(m.group(1))
                    elif block.get("type") == "text":
                        final_text += block.get("text") or ""
        elif obj.get("type") == "result" and isinstance(obj.get("result"), str):
            final_text = obj["result"]
    return {
        "triggered_skills": sorted(set(triggered)),
        "final_text": final_text,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "duration_s": round(time.time() - started, 1),
        "stderr": (stderr or "")[:1000],
    }


def run_qwen_code(case: dict, args: argparse.Namespace, workdir: Path) -> dict:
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
        case["prompt"],
    ]
    env = os.environ.copy()
    env.setdefault("QWEN_CODE_SUPPRESS_YOLO_WARNING", "1")
    load_dsh_api_key(env)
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
    triggered: list[str] = []
    final_text = ""
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get("type") == "assistant":
            msg = obj.get("message") or {}
            content = msg.get("content") or []
            if not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    name = str(block.get("name") or "")
                    inp = block.get("input") or {}
                    if name.lower() == "skill":
                        sid = inp.get("skill") or inp.get("name") or inp.get("id")
                        if sid:
                            triggered.append(str(sid))
                    else:
                        raw = json.dumps(inp, ensure_ascii=False)
                        m = re.search(r"([A-Za-z0-9_.-]+)/SKILL\.md", raw)
                        if m:
                            triggered.append(m.group(1))
                elif block.get("type") == "text":
                    final_text += block.get("text") or ""
        elif obj.get("type") == "result" and isinstance(obj.get("result"), str):
            final_text = obj["result"]
    return {
        "triggered_skills": sorted(set(triggered)),
        "final_text": final_text,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "duration_s": round(time.time() - started, 1),
        "stderr": (stderr or "")[:1000],
    }


def run_cline(case: dict, args: argparse.Namespace, workdir: Path) -> dict:
    # Cline CLI treats a whitespace-free single arg as subcommand; append space.
    cline_prompt = (
        case["prompt"]
        if any(ch.isspace() for ch in case["prompt"])
        else case["prompt"] + " "
    )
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
    triggered: list[str] = []
    final_text = ""
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get("type") == "agent_event":
            ev = obj.get("event") or {}
            if ev.get("contentType") == "tool":
                name = str(ev.get("toolName") or "")
                inp = ev.get("input") or {}
                if name.lower() in ("skill", "skills"):
                    sid = inp.get("skill") or inp.get("name") or inp.get("id")
                    if sid:
                        triggered.append(str(sid))
                else:
                    raw = json.dumps(inp, ensure_ascii=False)
                    m = re.search(r"([A-Za-z0-9_.-]+)/SKILL\.md", raw)
                    if m:
                        triggered.append(m.group(1))
        elif obj.get("type") == "run_result" and isinstance(obj.get("text"), str):
            final_text = obj["text"]
    return {
        "triggered_skills": sorted(set(triggered)),
        "final_text": final_text,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "duration_s": round(time.time() - started, 1),
        "stderr": (stderr or "")[:1000],
    }


def run_kimi_code(case: dict, args: argparse.Namespace, workdir: Path) -> dict:
    cmd = [
        args.kimi_bin,
        "-p",
        case["prompt"],
        "--output-format",
        "stream-json",
        "-m",
        args.kimi_model,
    ]
    env = os.environ.copy()
    load_dsh_api_key(env)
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
    triggered: list[str] = []
    final_text = ""
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get("role") == "assistant":
            for call in obj.get("tool_calls") or []:
                fn = call.get("function") or {}
                name = str(fn.get("name") or "")
                raw_args = fn.get("arguments") or ""
                try:
                    inp = json.loads(raw_args) if isinstance(raw_args, str) else {}
                except json.JSONDecodeError:
                    inp = {}
                if name.lower() in ("skill", "skills"):
                    sid = inp.get("skill") or inp.get("name") or inp.get("id")
                    if sid:
                        triggered.append(str(sid))
                else:
                    m = re.search(r"([A-Za-z0-9_.-]+)/SKILL\.md", str(raw_args))
                    if m:
                        triggered.append(m.group(1))
            content = obj.get("content")
            if isinstance(content, str) and content:
                final_text = content
    return {
        "triggered_skills": sorted(set(triggered)),
        "final_text": final_text,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "duration_s": round(time.time() - started, 1),
        "stderr": (stderr or "")[:1000],
    }


def run_gemini_code(case: dict, args: argparse.Namespace, workdir: Path) -> dict:
    started = time.time()
    cmd = [
        args.gemini_bin,
        "-m",
        args.gemini_model,
        "-p",
        case["prompt"],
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
    env.setdefault("GOOGLE_GEMINI_BASE_URL", "https://opencode.ai/inference/go/google")
    env.setdefault("GEMINI_MODEL", args.gemini_model)
    env.setdefault(
        "GEMINI_CLI_CUSTOM_HEADERS",
        f"x-opencode-session: ses_aiwf_gemini_{os.getpid()}_{int(started * 1000)}",
    )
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
    triggered: list[str] = []
    final_text = ""
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get("type") == "tool_use":
            name = str(obj.get("tool_name") or "")
            params = obj.get("parameters") or obj.get("input") or {}
            if name.lower() in ("activate_skill", "skill", "skills"):
                sid = params.get("name") or params.get("skill") or params.get("id")
                if sid:
                    triggered.append(str(sid))
            else:
                raw = json.dumps(params, ensure_ascii=False)
                m = re.search(r"([A-Za-z0-9_.-]+)/SKILL\.md", raw)
                if m:
                    triggered.append(m.group(1))
        elif obj.get("type") == "message" and obj.get("role") == "assistant":
            content = obj.get("content")
            if isinstance(content, str) and content:
                final_text += content
    return {
        "triggered_skills": sorted(set(triggered)),
        "final_text": final_text,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "duration_s": round(time.time() - started, 1),
        "stderr": (stderr or "")[:1000],
    }


def run_case(case: dict, args: argparse.Namespace) -> dict:
    workdir = prepare_workspace()
    try:
        if args.platform == "opencode":
            outcome = run_opencode(case, args, workdir)
        elif args.platform == "pi":
            outcome = run_pi(case, args, workdir)
        elif args.platform == "claude-code":
            outcome = run_claude_code(case, args, workdir)
        elif args.platform == "cursor":
            outcome = run_cursor(case, args, workdir)
        elif args.platform == "qwen-code":
            outcome = run_qwen_code(case, args, workdir)
        elif args.platform == "cline":
            outcome = run_cline(case, args, workdir)
        elif args.platform == "kimi-code-cli":
            outcome = run_kimi_code(case, args, workdir)
        elif args.platform == "gemini-cli":
            outcome = run_gemini_code(case, args, workdir)
        else:
            outcome = run_dsh(case, args, workdir)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
    target = case["skill"]
    triggered = outcome["triggered_skills"]
    target_triggered = target in triggered
    expected_trigger = case["type"] == "should_trigger"
    if expected_trigger:
        # 触发 eval 只看目标 skill 是否已加载；后续执行超时/失败另由 timed_out/exit_code 记录。
        passed = target_triggered
    else:
        # 负向用例必须正常完成且未加载目标 skill，避免超时/崩溃被误判为“未触发”。
        passed = (
            outcome["exit_code"] == 0
            and not outcome["timed_out"]
            and not target_triggered
        )
    return {
        "id": case["id"],
        "skill": target,
        "type": case["type"],
        "prompt": case["prompt"],
        "passed": passed,
        "target_triggered": target_triggered,
        "triggered_skills": triggered,
        "exit_code": outcome["exit_code"],
        "timed_out": outcome["timed_out"],
        "duration_s": outcome["duration_s"],
        "final_text_excerpt": outcome["final_text"][:1200],
        "stderr_excerpt": outcome["stderr"][:500],
    }


def platform_version(args: argparse.Namespace) -> str:
    try:
        if args.platform == "opencode":
            out = subprocess.run(
                [args.opencode, "--version"], text=True, capture_output=True, timeout=10
            )
            return out.stdout.strip()
        if args.platform == "pi":
            out = subprocess.run(
                [args.pi_bin, "--version"], text=True, capture_output=True, timeout=10
            )
            return out.stdout.strip()
        if args.platform == "claude-code":
            out = subprocess.run(
                [args.claude_bin, "--version"],
                text=True,
                capture_output=True,
                timeout=10,
            )
            return (out.stdout.strip().splitlines() or [""])[0]
        if args.platform == "cursor":
            out = subprocess.run(
                [args.cursor_bin, "--version"],
                text=True,
                capture_output=True,
                timeout=10,
            )
            return (out.stdout.strip().splitlines() or [""])[0]
        if args.platform == "qwen-code":
            out = subprocess.run(
                [args.qwen_bin, "--version"],
                text=True,
                capture_output=True,
                timeout=10,
            )
            return (out.stdout.strip().splitlines() or [""])[0]
        if args.platform == "cline":
            out = subprocess.run(
                [args.cline_bin, "--version"],
                text=True,
                capture_output=True,
                timeout=10,
            )
            return (out.stdout.strip().splitlines() or [""])[0]
        if args.platform == "kimi-code-cli":
            out = subprocess.run(
                [args.kimi_bin, "--version"],
                text=True,
                capture_output=True,
                timeout=10,
            )
            return (out.stdout.strip().splitlines() or [""])[0]
        if args.platform == "gemini-cli":
            out = subprocess.run(
                [args.gemini_bin, "--version"],
                text=True,
                capture_output=True,
                timeout=10,
            )
            return (out.stdout.strip().splitlines() or [""])[0]
        dsh_bin = args.dsh_bin or (
            str(DEFAULT_DSH_BIN) if DEFAULT_DSH_BIN.exists() else shutil.which("dsh")
        )
        if not dsh_bin:
            return ""
        base = (
            ["node", str(dsh_bin)] if str(dsh_bin).endswith(".js") else [str(dsh_bin)]
        )
        out = subprocess.run(
            base + ["--version"], text=True, capture_output=True, timeout=10
        )
        return out.stdout.strip()
    except Exception:
        return ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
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
    parser.add_argument(
        "--case", action="append", default=None, help="只跑指定 case id（可重复）"
    )
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument(
        "--model", default=None, help="写入结果的模型标识；opencode 同时传给 --model"
    )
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
    parser.add_argument("--output", default=None, help="结果 JSON 输出路径")
    parser.add_argument("--json", action="store_true", help="输出完整 JSON 汇总")
    args = parser.parse_args(argv)

    cases = load_cases()
    if args.case:
        wanted = set(args.case)
        cases = [c for c in cases if c["id"] in wanted]
        if not cases:
            parser.error("没有匹配的 case")
    if args.platform == "opencode" and shutil.which(args.opencode) is None:
        print(f"opencode CLI not found: {args.opencode}", file=sys.stderr)
        return 2
    if args.platform == "pi" and shutil.which(args.pi_bin) is None:
        print(f"pi CLI not found: {args.pi_bin}", file=sys.stderr)
        return 2
    if args.platform == "claude-code" and shutil.which(args.claude_bin) is None:
        print(f"claude CLI not found: {args.claude_bin}", file=sys.stderr)
        return 2
    if args.platform == "cursor" and shutil.which(args.cursor_bin) is None:
        print(f"cursor CLI not found: {args.cursor_bin}", file=sys.stderr)
        return 2
    if args.platform == "qwen-code" and shutil.which(args.qwen_bin) is None:
        print(f"qwen CLI not found: {args.qwen_bin}", file=sys.stderr)
        return 2
    if args.platform == "cline" and shutil.which(args.cline_bin) is None:
        print(f"cline CLI not found: {args.cline_bin}", file=sys.stderr)
        return 2
    if args.platform == "kimi-code-cli" and shutil.which(args.kimi_bin) is None:
        print(f"kimi CLI not found: {args.kimi_bin}", file=sys.stderr)
        return 2
    if args.platform == "gemini-cli" and shutil.which(args.gemini_bin) is None:
        print(f"gemini CLI not found: {args.gemini_bin}", file=sys.stderr)
        return 2

    results: list[dict] = []
    with concurrent.futures.ThreadPoolExecutor(
        max_workers=max(1, args.workers)
    ) as pool:
        future_map = {pool.submit(run_case, c, args): c for c in cases}
        for fut in concurrent.futures.as_completed(future_map):
            case = future_map[fut]
            try:
                res = fut.result()
            except Exception as exc:
                res = {
                    "id": case["id"],
                    "skill": case["skill"],
                    "type": case["type"],
                    "prompt": case["prompt"],
                    "passed": False,
                    "target_triggered": False,
                    "triggered_skills": [],
                    "exit_code": None,
                    "timed_out": False,
                    "duration_s": 0,
                    "final_text_excerpt": "",
                    "stderr_excerpt": f"runner error: {exc}",
                }
            results.append(res)
            mark = "PASS" if res["passed"] else "FAIL"
            print(
                f"[{mark}] {res['id']} ({res['type']}) target_triggered={res['target_triggered']} "
                f"triggered={res['triggered_skills']} exit={res['exit_code']} {res['duration_s']}s"
            )
    order = {c["id"]: i for i, c in enumerate(cases)}
    results.sort(key=lambda r: order.get(r["id"], 999))
    summary = {
        "platform": args.platform,
        "platform_version": platform_version(args),
        "model": args.model
        or (
            f"{args.pi_provider}/{args.pi_model}"
            if args.platform == "pi"
            else (
                f"opencode-go/{args.claude_model}"
                if args.platform == "claude-code"
                else (
                    f"cursor/{args.cursor_model}"
                    if args.platform == "cursor"
                    else (
                        f"opencode-go/{args.qwen_model}"
                        if args.platform == "qwen-code"
                        else (
                            f"opencode-go/{args.cline_model}"
                            if args.platform == "cline"
                            else (
                                f"opencode-go/{args.kimi_model}"
                                if args.platform == "kimi-code-cli"
                                else (
                                    f"opencode-go/{args.gemini_model}"
                                    if args.platform == "gemini-cli"
                                    else ""
                                )
                            )
                        )
                    )
                )
            )
        ),
        "total": len(results),
        "passed": sum(1 for r in results if r["passed"]),
        "should_trigger_passed": sum(
            1 for r in results if r["type"] == "should_trigger" and r["passed"]
        ),
        "should_trigger_total": sum(
            1 for r in results if r["type"] == "should_trigger"
        ),
        "should_not_trigger_passed": sum(
            1 for r in results if r["type"] == "should_not_trigger" and r["passed"]
        ),
        "should_not_trigger_total": sum(
            1 for r in results if r["type"] == "should_not_trigger"
        ),
        "failed": [r["id"] for r in results if not r["passed"]],
    }
    payload = {"summary": summary, "results": results}
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"wrote: {out_path}")
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(
            f"SUMMARY: {summary['passed']}/{summary['total']} PASS "
            f"(should_trigger {summary['should_trigger_passed']}/{summary['should_trigger_total']}, "
            f"should_not_trigger {summary['should_not_trigger_passed']}/{summary['should_not_trigger_total']})"
        )
    return 0 if summary["passed"] == summary["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
