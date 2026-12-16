#!/usr/bin/env python3
"""工具链能力配置校验 / preflight / provider 执行器（Python 3 stdlib 版）。

设计约束（见 phper666-teamflow-implement-discipline/references/tool-capabilities.md）：
- 绑定的是“能力槽位”（lint / typecheck / code_review / security_scan），不是工具品牌；
- `validate` 校验 docs/spec/tools.json；security_scan 永远不可豁免；
- `preflight` 按判级检查 required_for，缺省 provider 走 fallback，仍缺则退出码 2 阻断；
- `run` 执行已解析 provider：写原始日志到磁盘，stdout 只输出摘要 JSON，并落证据 JSON；
- 退出码：0 pass；1 fail（findings/非零失败）；2 配置/preflight/缺能力阻断；3 provider 执行/解析错误；
- 运行时：本文件仅用 Python 3 标准库（无 PyYAML）；与 toolchain.mjs 行为一致，由 toolchain 分发器择优执行。

依赖：Python 3（标准库）。
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

LEVELS = ("regular", "complex", "security_sensitive")
CAPABILITIES = ("lint", "typecheck", "code_review", "security_scan")
OUTPUT_TYPES = ("exit-code", "eslint-json", "semgrep-json", "tsc-text", "json")
SEVERITIES = ("BLOCKER", "MAJOR", "MINOR")
PROVIDER_ID_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
HELPER_VERSION = "1"
RUNTIME = "python3"
RUNTIME_VERSION = platform.python_version()

EXIT_PASS = 0
EXIT_FINDINGS = 1
EXIT_BLOCKED = 2
EXIT_TOOL_ERROR = 3


def runtime_info() -> dict[str, str]:
    return {
        "runtime": RUNTIME,
        "runtime_version": RUNTIME_VERSION,
        "helper_version": HELPER_VERSION,
    }


def load_config(path: Path) -> tuple[dict[str, Any] | None, list[str]]:
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        return None, [f"无法读取配置 {path}: {exc}"]
    try:
        config = json.loads(raw)
    except json.JSONDecodeError as exc:
        return None, [f"JSON 解析失败: {exc}"]
    return config, []


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_config(config: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(config, dict):
        return ["配置根必须是 mapping"]

    if config.get("version") != 1:
        errors.append("version 必须为 1")

    providers = config.get("providers", {})
    capabilities = config.get("capabilities", {})

    if not isinstance(providers, dict):
        errors.append("providers 必须是 mapping")
        providers = {}
    if not isinstance(capabilities, dict):
        errors.append("capabilities 必须是 mapping")
        capabilities = {}

    for provider_id, provider in providers.items():
        prefix = f"providers.{provider_id}"
        if not isinstance(provider_id, str) or not PROVIDER_ID_RE.match(provider_id):
            errors.append(f"{prefix}: provider id 需匹配 {PROVIDER_ID_RE.pattern}")
            continue
        if not isinstance(provider, dict):
            errors.append(f"{prefix}: 必须是 mapping")
            continue
        cap = provider.get("capability")
        if cap not in CAPABILITIES:
            errors.append(f"{prefix}.capability 必须是 {', '.join(CAPABILITIES)} 之一")
        for field in ("detect", "run"):
            value = provider.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{prefix}.{field} 必须是非空字符串")
        output = provider.get("output")
        if output not in OUTPUT_TYPES:
            errors.append(f"{prefix}.output 必须是 {', '.join(OUTPUT_TYPES)} 之一")
        timeout = provider.get("timeout", 300)
        if not _is_int(timeout) or timeout <= 0:
            errors.append(f"{prefix}.timeout 必须是正整数")
        version_regex = provider.get("version_regex")
        if version_regex is not None:
            if not isinstance(version_regex, str) or not version_regex:
                errors.append(f"{prefix}.version_regex 必须是非空字符串")
            else:
                try:
                    re.compile(version_regex)
                except re.error as exc:
                    errors.append(f"{prefix}.version_regex 非法: {exc}")
        severity_map = provider.get("severity_map")
        if severity_map is not None:
            if not isinstance(severity_map, dict):
                errors.append(f"{prefix}.severity_map 必须是 mapping")
            else:
                for key, value in severity_map.items():
                    if not isinstance(key, str) or value not in SEVERITIES:
                        errors.append(
                            f"{prefix}.severity_map.{key} 必须是 BLOCKER/MAJOR/MINOR"
                        )
        success_codes = provider.get("success_exit_codes")
        if success_codes is not None:
            if (
                not isinstance(success_codes, list)
                or not success_codes
                or any(not _is_int(code) for code in success_codes)
            ):
                errors.append(f"{prefix}.success_exit_codes 必须是非空整数列表")
        if output == "json":
            parse = provider.get("parse")
            if not isinstance(parse, dict) or not parse:
                errors.append(
                    f"{prefix}.parse: output=json 时必填，如 {{findings: summary.findings}}"
                )
            else:
                for key, value in parse.items():
                    if key not in ("errors", "warnings", "findings"):
                        errors.append(
                            f"{prefix}.parse.{key} 只支持 errors / warnings / findings"
                        )
                    if not isinstance(value, str) or not value.strip():
                        errors.append(f"{prefix}.parse.{key} 必须是非空路径字符串")

    if not isinstance(capabilities, dict):
        capabilities = {}

    extra_caps = sorted(set(capabilities) - set(CAPABILITIES))
    for cap in extra_caps:
        errors.append(
            f"capabilities.{cap}: 未知能力（仅支持 {', '.join(CAPABILITIES)}）"
        )

    for cap, cap_cfg in capabilities.items():
        if cap not in CAPABILITIES:
            continue
        prefix = f"capabilities.{cap}"
        if not isinstance(cap_cfg, dict):
            errors.append(f"{prefix}: 必须是 mapping")
            continue

        required_for = cap_cfg.get("required_for")
        if (
            not isinstance(required_for, list)
            or not required_for
            or any(level not in LEVELS for level in required_for)
            or len(set(required_for)) != len(required_for)
        ):
            errors.append(f"{prefix}.required_for 必须是 {LEVELS} 的非空无重复子集")
            required_for = []
        waiver = cap_cfg.get("waiver", "forbidden")
        if waiver not in ("allowed", "forbidden"):
            errors.append(f"{prefix}.waiver 只能是 allowed / forbidden")
        waived = cap_cfg.get("waived", False)
        if not isinstance(waived, bool):
            errors.append(f"{prefix}.waived 必须是布尔值")
            waived = False
        provider_id = cap_cfg.get("provider")
        fallback = cap_cfg.get("fallback", [])
        if (
            not isinstance(fallback, list)
            or any(not isinstance(item, str) for item in fallback)
            or len(set(fallback)) != len(fallback)
        ):
            errors.append(f"{prefix}.fallback 必须是字符串列表且无重复")
            fallback = []

        if cap == "security_scan":
            if "security_sensitive" not in required_for:
                errors.append(f"{prefix}.required_for 必须包含 security_sensitive")
            if waiver != "forbidden":
                errors.append(f"{prefix}.waiver 必须为 forbidden（安全扫描不可豁免）")
            if waived:
                errors.append(
                    f"{prefix}: security_scan 不可 waived（安全扫描不可豁免）"
                )

        if waived:
            if waiver != "allowed":
                errors.append(f"{prefix}: waiver=forbidden 时不可 waived")
            if (
                not isinstance(cap_cfg.get("waiver_reason"), str)
                or not cap_cfg.get("waiver_reason", "").strip()
            ):
                errors.append(f"{prefix}.waiver_reason: waived=true 时必须写明理由")
            if provider_id:
                errors.append(f"{prefix}: waived=true 时不要同时声明 provider")
            if fallback:
                errors.append(f"{prefix}: waived=true 时不要同时声明 fallback")
        else:
            if not isinstance(provider_id, str) or not provider_id:
                errors.append(
                    f"{prefix}.provider 必填（或非安全能力显式 waived=true + waiver_reason）"
                )
            elif provider_id not in providers:
                errors.append(
                    f"{prefix}.provider 引用了不存在的 provider: {provider_id}"
                )
            elif (
                isinstance(providers.get(provider_id), dict)
                and providers[provider_id].get("capability") != cap
            ):
                errors.append(
                    f"{prefix}.provider={provider_id} 的 capability 是 "
                    f"{providers[provider_id].get('capability')}，与 {cap} 不匹配"
                )
            for fb in fallback:
                if fb not in providers:
                    errors.append(f"{prefix}.fallback 引用了不存在的 provider: {fb}")
                elif (
                    isinstance(providers.get(fb), dict)
                    and providers[fb].get("capability") != cap
                ):
                    errors.append(
                        f"{prefix}.fallback={fb} 的 capability 是 "
                        f"{providers[fb].get('capability')}，与 {cap} 不匹配"
                    )
                elif fb == provider_id:
                    errors.append(f"{prefix}.fallback 不能与 provider 相同: {fb}")

    return errors


def display_path(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path)


def resolve_config_path(raw: str, root: Path) -> Path:
    path = Path(raw)
    if path.is_absolute():
        return path
    cwd_candidate = Path.cwd() / path
    if cwd_candidate.exists():
        return cwd_candidate
    return root / path


def parse_provider_output(
    provider: dict[str, Any], stdout: str, exit_code: int
) -> dict[str, Any]:
    output_type = provider["output"]
    success_codes = provider.get("success_exit_codes", [0])

    def error(message: str) -> dict[str, Any]:
        return {
            "status": "error",
            "counts": {},
            "severity_counts": {},
            "error": message,
        }

    def sev_map_get(mapping: dict[str, Any], key: str, default: str) -> str:
        lowered = {str(k).lower(): v for k, v in mapping.items()}
        return str(lowered.get(key.lower(), default))

    try:
        if output_type == "exit-code":
            return {
                "status": "pass" if exit_code in success_codes else "fail",
                "counts": {},
                "severity_counts": {},
            }

        if output_type == "eslint-json":
            data = json.loads(stdout)
            items = data if isinstance(data, list) else [data]
            errors = warnings = 0
            for item in items:
                if not isinstance(item, dict):
                    raise ValueError("eslint json 项必须是对象")
                errors += int(item.get("errorCount", 0) or 0) + int(
                    item.get("fatalErrorCount", 0) or 0
                )
                warnings += int(item.get("warningCount", 0) or 0)
            smap = provider.get("severity_map") or {
                "error": "BLOCKER",
                "warning": "MAJOR",
            }
            severity_counts: dict[str, int] = {}
            if errors:
                sev = sev_map_get(smap, "error", "BLOCKER")
                severity_counts[sev] = severity_counts.get(sev, 0) + errors
            if warnings:
                sev = sev_map_get(smap, "warning", "MAJOR")
                severity_counts[sev] = severity_counts.get(sev, 0) + warnings
            status = "fail" if errors > 0 or exit_code not in success_codes else "pass"
            return {
                "status": status,
                "counts": {"errors": errors, "warnings": warnings},
                "severity_counts": severity_counts,
            }

        if output_type == "tsc-text":
            errors = len(re.findall(r"error TS\d+", stdout))
            smap = provider.get("severity_map") or {"error": "BLOCKER"}
            severity_counts = {}
            if errors:
                sev = sev_map_get(smap, "error", "BLOCKER")
                severity_counts[sev] = errors
            status = "fail" if errors > 0 or exit_code not in success_codes else "pass"
            return {
                "status": status,
                "counts": {"errors": errors},
                "severity_counts": severity_counts,
            }

        if output_type == "semgrep-json":
            data = json.loads(stdout)
            if not isinstance(data, dict):
                raise ValueError("semgrep json 根必须是对象")
            results = data.get("results", [])
            tool_errors = data.get("errors", [])
            if not isinstance(results, list) or not isinstance(tool_errors, list):
                raise ValueError("semgrep results/errors 必须是数组")
            smap = provider.get("severity_map") or {
                "ERROR": "BLOCKER",
                "WARNING": "MAJOR",
                "INFO": "MINOR",
            }
            severity_counts = {}
            for result in results:
                extra = result.get("extra", {}) if isinstance(result, dict) else {}
                sev_raw = str(extra.get("severity", "")).upper() or "MAJOR"
                mapped = sev_map_get(
                    smap, sev_raw, sev_raw if sev_raw in SEVERITIES else "MAJOR"
                )
                severity_counts[mapped] = severity_counts.get(mapped, 0) + 1
            findings = len(results)
            errors_count = len(tool_errors)
            status = (
                "fail"
                if findings > 0 or errors_count > 0 or exit_code not in success_codes
                else "pass"
            )
            return {
                "status": status,
                "counts": {"findings": findings, "errors": errors_count},
                "severity_counts": severity_counts,
            }

        if output_type == "json":
            data = json.loads(stdout)
            parse = provider["parse"]
            counts: dict[str, int] = {}
            for key, path in parse.items():
                value: Any = data
                for part in str(path).split("."):
                    if isinstance(value, dict) and part in value:
                        value = value[part]
                    elif (
                        isinstance(value, list)
                        and part.isdigit()
                        and int(part) < len(value)
                    ):
                        value = value[int(part)]
                    else:
                        raise ValueError(f"parse 路径不存在: {path}")
                if isinstance(value, list):
                    counts[key] = len(value)
                elif _is_int(value):
                    counts[key] = value
                else:
                    raise ValueError(f"parse 路径不是计数或数组: {path}")
            status = (
                "fail"
                if counts.get("errors", 0) > 0
                or counts.get("findings", 0) > 0
                or exit_code not in success_codes
                else "pass"
            )
            return {"status": status, "counts": counts, "severity_counts": {}}

        return error(f"不支持的 output: {output_type}")
    except (json.JSONDecodeError, ValueError, TypeError, KeyError) as exc:
        return error(f"provider 输出解析失败: {exc}")


def run_detect(provider: dict[str, Any], root: Path) -> dict[str, Any]:
    timeout = min(int(provider.get("timeout", 300)), 30)
    try:
        completed = subprocess.run(
            provider["detect"],
            shell=True,
            cwd=root,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "version": None,
            "exit_code": 124,
            "reason": "detect timeout",
        }
    except OSError as exc:
        return {"ok": False, "version": None, "exit_code": 127, "reason": str(exc)}
    combined = f"{completed.stdout or ''}\n{completed.stderr or ''}"
    version = None
    version_regex = provider.get("version_regex")
    if version_regex:
        match = re.search(version_regex, combined)
        if match:
            version = match.group(1) if match.groups() else match.group(0)
    return {
        "ok": completed.returncode == 0,
        "version": version,
        "exit_code": completed.returncode,
        "reason": None
        if completed.returncode == 0
        else f"detect exit {completed.returncode}",
    }


def resolve_capability(
    capability: str, config: dict[str, Any], root: Path
) -> dict[str, Any]:
    cap_cfg = config["capabilities"][capability]
    if cap_cfg.get("waived"):
        return {
            "status": "waived",
            "capability": capability,
            "waiver_reason": cap_cfg.get("waiver_reason", ""),
        }

    provider_ids = [cap_cfg["provider"], *cap_cfg.get("fallback", [])]
    tried = []
    for index, provider_id in enumerate(provider_ids):
        provider = config["providers"][provider_id]
        detection = run_detect(provider, root)
        tried.append(
            {
                "provider": provider_id,
                "detect_command": provider["detect"],
                "exit_code": detection["exit_code"],
                "ok": detection["ok"],
                **({"reason": detection["reason"]} if detection.get("reason") else {}),
            }
        )
        if detection["ok"]:
            return {
                "status": "resolved",
                "capability": capability,
                "provider": provider_id,
                "version": detection["version"],
                "fallback_used": index > 0,
                "detect_command": provider["detect"],
                "tried": tried,
            }
    cap_cfg_provider = cap_cfg["provider"]
    fallbacks = cap_cfg.get("fallback", [])
    hint = (
        f"安装或绑定 {capability} provider（当前 {cap_cfg_provider}"
        + (f"；fallback: {', '.join(fallbacks)}" if fallbacks else "")
        + "），并更新 docs/spec/tools.json；安全敏感能力不可豁免"
        if capability == "security_scan"
        else f"安装或绑定 {capability} provider（当前 {cap_cfg_provider}"
        + (f"；fallback: {', '.join(fallbacks)}" if fallbacks else "")
        + "），并更新 docs/spec/tools.json"
    )
    return {
        "status": "missing",
        "capability": capability,
        "tried": tried,
        "hint": hint,
    }


def emit(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False))


def cmd_validate(args: argparse.Namespace, root: Path) -> int:
    config_path = resolve_config_path(args.config, root)
    config, errors = load_config(config_path)
    if not errors and config is not None:
        errors = validate_config(config)
    providers = (
        sorted(config.get("providers", {}).keys())
        if isinstance(config, dict) and isinstance(config.get("providers"), dict)
        else []
    )
    capabilities = (
        sorted(config.get("capabilities", {}).keys())
        if isinstance(config, dict) and isinstance(config.get("capabilities"), dict)
        else []
    )
    emit(
        {
            "ok": not errors,
            "config": str(config_path),
            "capabilities": capabilities,
            "providers": providers,
            "errors": errors,
            **runtime_info(),
        }
    )
    return EXIT_PASS if not errors else EXIT_BLOCKED


def cmd_runtime(args: argparse.Namespace, root: Path) -> int:
    emit(runtime_info())
    return EXIT_PASS


def cmd_preflight(args: argparse.Namespace, root: Path) -> int:
    config_path = resolve_config_path(args.config, root)
    config, errors = load_config(config_path)
    if not errors and config is not None:
        errors = validate_config(config)
    if errors or config is None:
        emit({"ok": False, "level": args.level, "errors": errors})
        return EXIT_BLOCKED

    summary: dict[str, Any] = {
        "ok": True,
        "level": args.level,
        "config": str(config_path),
        "resolved": [],
        "blocked": [],
        "waived": [],
        "not_required": [],
        "not_configured": [],
        **runtime_info(),
    }
    for capability in CAPABILITIES:
        cap_cfg = config.get("capabilities", {}).get(capability)
        if cap_cfg is None:
            summary["not_configured"].append({"capability": capability})
            continue
        if args.level not in cap_cfg["required_for"]:
            summary["not_required"].append({"capability": capability})
            continue
        result = resolve_capability(capability, config, root)
        if result["status"] == "resolved":
            summary["resolved"].append(
                {
                    "capability": capability,
                    "provider": result["provider"],
                    "version": result["version"],
                    "fallback_used": result["fallback_used"],
                }
            )
        elif result["status"] == "waived":
            summary["waived"].append(
                {
                    "capability": capability,
                    "waiver_reason": result["waiver_reason"],
                }
            )
        else:
            summary["blocked"].append(
                {
                    "capability": capability,
                    "tried": result["tried"],
                    "hint": result["hint"],
                }
            )

    summary["ok"] = not summary["blocked"]
    emit(summary)
    return EXIT_PASS if summary["ok"] else EXIT_BLOCKED


def cmd_run(args: argparse.Namespace, root: Path) -> int:
    config_path = resolve_config_path(args.config, root)
    config, errors = load_config(config_path)
    if not errors and config is not None:
        errors = validate_config(config)
    if errors or config is None:
        emit(
            {
                "ok": False,
                "capability": args.capability,
                "status": "blocked",
                "errors": errors,
            }
        )
        return EXIT_BLOCKED

    capability = args.capability
    if capability not in config.get("capabilities", {}):
        emit(
            {
                "ok": False,
                "capability": capability,
                "status": "blocked",
                "errors": [f"{capability} 未配置（docs/spec/tools.json 未绑定该能力）"],
            }
        )
        return EXIT_BLOCKED
    cap_cfg = config["capabilities"][capability]
    if cap_cfg.get("waived"):
        emit(
            {
                "ok": False,
                "capability": capability,
                "status": "blocked",
                "errors": [
                    f"{capability} 已 waived，无法运行（安全扫描不可豁免）"
                    if capability == "security_scan"
                    else f"{capability} 已 waived，无法运行"
                ],
            }
        )
        return EXIT_BLOCKED

    resolution = resolve_capability(capability, config, root)
    if resolution["status"] != "resolved":
        emit(
            {
                "ok": False,
                "capability": capability,
                "status": "blocked",
                "resolution": resolution,
            }
        )
        return EXIT_BLOCKED

    provider_id = resolution["provider"]
    provider = config["providers"][provider_id]
    evidence_dir = Path(args.evidence_dir)
    if not evidence_dir.is_absolute():
        evidence_dir = root / evidence_dir
    raw_dir = evidence_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_stdout = raw_dir / f"{capability}.stdout.log"
    raw_stderr = raw_dir / f"{capability}.stderr.log"
    evidence_file = evidence_dir / f"{capability}.json"

    timeout = int(provider.get("timeout", 300))
    parse_error: str | None = None
    counts: dict[str, int] = {}
    severity_counts: dict[str, int] = {}
    status = "error"
    tool_exit = 127
    stdout = ""
    stderr = ""

    try:
        completed = subprocess.run(
            provider["run"],
            shell=True,
            cwd=root,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        stdout = completed.stdout or ""
        stderr = completed.stderr or ""
        tool_exit = completed.returncode
    except subprocess.TimeoutExpired as exc:
        out = (
            exc.stdout
            if isinstance(exc.stdout, str)
            else (exc.stdout or b"").decode(errors="replace")
        )
        err = (
            exc.stderr
            if isinstance(exc.stderr, str)
            else (exc.stderr or b"").decode(errors="replace")
        )
        stdout, stderr = out or "", err or ""
        tool_exit = 124
        parse_error = f"provider 执行超时（{timeout}s）"
    except OSError as exc:
        parse_error = f"provider 执行失败: {exc}"

    raw_stdout.write_text(stdout, encoding="utf-8")
    raw_stderr.write_text(stderr, encoding="utf-8")

    if parse_error is None:
        parsed = parse_provider_output(provider, stdout, tool_exit)
        status = parsed["status"]
        counts = parsed.get("counts", {})
        severity_counts = parsed.get("severity_counts", {})
        parse_error = parsed.get("error")
    else:
        status = "error"

    evidence = {
        "version": 1,
        "capability": capability,
        "level": args.level,
        "provider": provider_id,
        "version_number": resolution["version"],
        "detect_command": provider["detect"],
        "command": provider["run"],
        "fallback_used": resolution["fallback_used"],
        "exit_code": tool_exit,
        "status": status,
        "counts": counts,
        "severity_counts": severity_counts,
        "raw_log": display_path(raw_stdout, root),
        "raw_stderr": display_path(raw_stderr, root),
        "checked_at": datetime.now(timezone.utc).isoformat(),
        **runtime_info(),
        **({"parse_error": parse_error} if parse_error else {}),
    }
    evidence_file.parent.mkdir(parents=True, exist_ok=True)
    evidence_file.write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    summary = {
        "ok": status == "pass",
        "capability": capability,
        "level": args.level,
        "provider": provider_id,
        "version": resolution["version"],
        "fallback_used": resolution["fallback_used"],
        "status": status,
        "exit_code": tool_exit,
        "counts": counts,
        "severity_counts": severity_counts,
        "raw_log": display_path(raw_stdout, root),
        "raw_stderr": display_path(raw_stderr, root),
        "evidence_file": display_path(evidence_file, root),
        **runtime_info(),
        **({"parse_error": parse_error} if parse_error else {}),
    }
    emit(summary)
    if status == "pass":
        return EXIT_PASS
    if status == "fail":
        return EXIT_FINDINGS
    return EXIT_TOOL_ERROR


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="toolchain.py",
        description="工具链能力槽位校验、preflight 与 provider 执行器（配置：docs/spec/tools.json）",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    runtime_cmd = subparsers.add_parser("runtime", help="输出当前运行器与版本（JSON）")
    runtime_cmd.add_argument("--root", default=None)

    validate = subparsers.add_parser(
        "validate", help="校验 tools.json schema / 安全规则"
    )
    validate.add_argument(
        "--config", required=True, help="配置路径，如 docs/spec/tools.json"
    )
    validate.add_argument("--root", default=None, help="项目根目录（默认 cwd）")

    preflight = subparsers.add_parser(
        "preflight", help="按判级检查 required_for 能力是否已绑定可用"
    )
    preflight.add_argument("--config", required=True)
    preflight.add_argument("--root", default=None)
    preflight.add_argument(
        "--level",
        required=True,
        choices=LEVELS,
        help="regular / complex / security_sensitive",
    )

    run = subparsers.add_parser(
        "run", help="解析并运行一个能力 provider，写原始日志与证据，stdout 只回摘要"
    )
    run.add_argument("--config", required=True)
    run.add_argument("--root", default=None)
    run.add_argument("--level", required=True, choices=LEVELS)
    run.add_argument("--capability", required=True, choices=CAPABILITIES)
    run.add_argument(
        "--evidence-dir",
        default=".workflow/evidence",
        help="证据目录（相对项目根或绝对路径），默认 .workflow/evidence",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = Path(args.root).resolve() if getattr(args, "root", None) else Path.cwd()
    if args.command == "runtime":
        return cmd_runtime(args, root)
    if args.command == "validate":
        return cmd_validate(args, root)
    if args.command == "preflight":
        return cmd_preflight(args, root)
    if args.command == "run":
        return cmd_run(args, root)
    parser.error("unknown command")
    return EXIT_BLOCKED


if __name__ == "__main__":
    raise SystemExit(main())
