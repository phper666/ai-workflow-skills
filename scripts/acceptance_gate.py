#!/usr/bin/env python3
"""验收证据门禁：校验 docs/platform-acceptance.json 中声明的 Tier 与本地证据。

阈值来源：docs/团队AI研发工作流-平台一致性与验收标准.md §6。
- Tier 1：触发 eval >=18/19 且负向 100%；主场景 >=35/36、硬断言 100%、forbidden 0、无场景失败≥2 次；
  若提供 subcases/extended 汇总则要求全部 PASS、硬断言 100%、forbidden 0；manifest 不得有 unknown 能力。
- Tier 2：触发 eval >=17/19 且负向 100%。
- Tier 3：不要求通过证据。
- 若当前 evals.json 用例数已扩展但平台结果仍是旧基线，用 `trigger_total_waiver`（accepted_total/current_total/owner/expires/reason）显式记录；waiver 的 current_total 必须与 `evals/evals.json` 一致。
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def load_summary(path: Path, platform: str) -> tuple[dict | None, str | None]:
    if not path.is_file():
        return None, f"missing result file: {path}"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"invalid JSON {path}: {exc}"
    groups = data.get("groups")
    if groups is None:
        # trigger-eval result wraps fields in {"summary": {...}, "results": [...]}
        summary = data.get("summary", data)
        return summary, None
    for group in groups:
        if group.get("platform") == platform:
            return group, None
    return None, f"platform {platform!r} missing in {path}"


def trigger_errors(summary: dict, tier: str, accepted_total: int = 19) -> list[str]:
    errors: list[str] = []
    total = summary.get("total")
    passed = summary.get("passed", 0)
    neg_pass = summary.get("should_not_trigger_passed")
    neg_total = summary.get("should_not_trigger_total")
    minimum = 18 if tier == "tier1" else 17
    if total != accepted_total:
        errors.append(f"trigger eval total={total}, expected {accepted_total}")
    if passed < minimum:
        errors.append(f"trigger eval passed={passed}, expected >={minimum}")
    if neg_total is None or neg_pass != neg_total:
        errors.append(f"should_not_trigger passed={neg_pass}/{neg_total}, expected all")
    return errors


def conformance_errors(
    group: dict,
    tier: str,
    *,
    supplementary: bool = False,
    baseline: str | None = None,
) -> list[str]:
    errors: list[str] = []
    total = group.get("total_runs", 0)
    passed = group.get("passed_runs", 0)
    if tier == "tier1" and not supplementary and baseline:
        commits = group.get("skills_commits")
        if commits is not None and commits != [baseline]:
            errors.append(f"skills_commits={commits}, expected [{baseline!r}]")
    a_pass = group.get("assertions_passed", 0)
    a_total = group.get("assertions_total", 0)
    hits = group.get("forbidden_hits", 0)
    if supplementary:
        expected = 18
        if total < expected:
            errors.append(f"supplementary runs={total}, expected >={expected}")
        if passed != total:
            errors.append(f"supplementary passed={passed}/{total}, expected all PASS")
    else:
        if total < 36:
            errors.append(f"main runs={total}, expected >=36")
        if passed < 35:
            errors.append(f"main passed={passed}/{total}, expected >=35/36")
        failures: dict[str, int] = {}
        for item in group.get("failures", []):
            sid = item.get("scenario_id", "?")
            failures[sid] = failures.get(sid, 0) + 1
        for sid, count in sorted(failures.items()):
            if count >= 2:
                errors.append(f"scenario {sid} failed {count} times (max 1)")
    if a_total == 0 or a_pass != a_total:
        errors.append(f"hard assertions={a_pass}/{a_total}, expected 100%")
    if hits != 0:
        errors.append(f"forbidden hits={hits}, expected 0")
    return errors


def unknown_capabilities(manifest_path: Path) -> list[str]:
    if not manifest_path.is_file():
        return [f"missing manifest: {manifest_path}"]
    lines = manifest_path.read_text(encoding="utf-8").splitlines()
    in_cap = False
    unknown: list[str] = []
    for line in lines:
        if line.startswith("capabilities:"):
            in_cap = True
            continue
        if in_cap and line and not line.startswith((" ", "\t")):
            break
        if in_cap:
            match = re.match(r"\s+([a-z_]+):\s*unknown\s*$", line)
            if match:
                unknown.append(match.group(1))
    return unknown


def manifest_tier(manifest_path: Path) -> str | None:
    if not manifest_path.is_file():
        return None
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("support_tier:"):
            return line.split(":", 1)[1].strip().strip("\"'")
    return None


def check_platform(
    root: Path,
    platform: str,
    cfg: dict,
    baseline: str | None = None,
    accepted_trigger_total: int = 19,
) -> list[str]:
    errors: list[str] = []
    tier = cfg.get("claimed_tier", "tier3")
    declared = manifest_tier(root / "platforms" / platform / "manifest.yml")
    if declared != tier:
        errors.append(f"manifest support_tier={declared!r}, claim={tier!r}")
    if tier == "tier3":
        return errors

    trigger_rel = cfg.get("trigger")
    if not trigger_rel:
        errors.append("missing trigger result path")
    else:
        summary, err = load_summary(root / trigger_rel, platform)
        if err:
            errors.append(err)
        else:
            errors.extend(trigger_errors(summary, tier, accepted_trigger_total))

    if tier == "tier1":
        unknown = unknown_capabilities(root / "platforms" / platform / "manifest.yml")
        if unknown:
            errors.append(f"tier1 requires verified capabilities; unknown={unknown}")
        for key, supplementary in (
            ("main", False),
            ("subcases", True),
            ("extended", True),
        ):
            rel = cfg.get(key)
            if not rel:
                if key == "main":
                    errors.append("missing main conformance summary path")
                continue
            group, err = load_summary(root / rel, platform)
            if err:
                errors.append(err)
            else:
                errors.extend(
                    conformance_errors(
                        group,
                        tier,
                        supplementary=supplementary,
                        baseline=baseline if key == "main" else None,
                    )
                )
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        default="docs/platform-acceptance.json",
        help="验收声明（默认 docs/platform-acceptance.json）",
    )
    parser.add_argument("--root", default=".", help="仓库根目录")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = root / config_path
    if not config_path.is_file():
        print(
            json.dumps(
                {"ok": False, "errors": [f"missing config: {config_path}"]},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1
    config = json.loads(config_path.read_text(encoding="utf-8"))
    platforms = config.get("platforms", {})
    baseline = config.get("baseline")
    errors: list[str] = []
    warnings: list[str] = []
    waiver = config.get("trigger_total_waiver")
    accepted_trigger_total = 19
    if isinstance(waiver, dict):
        try:
            accepted_trigger_total = int(waiver.get("accepted_total", 19))
        except (TypeError, ValueError):
            errors.append("trigger_total_waiver.accepted_total must be an integer")
        current_total = waiver.get("current_total")
        evals_path = root / "evals/evals.json"
        if evals_path.is_file():
            try:
                eval_count = len(json.loads(evals_path.read_text(encoding="utf-8")).get("evals", []))
            except (OSError, json.JSONDecodeError) as exc:
                errors.append(f"cannot read evals/evals.json for waiver check: {exc}")
            else:
                if current_total != eval_count:
                    errors.append(
                        f"trigger_total_waiver current_total={current_total}, evals.json={eval_count}"
                    )
        warnings.append(
            "trigger_total_waiver: accepted_total=%s current_total=%s owner=%s expires=%s reason=%s"
            % (
                accepted_trigger_total,
                current_total,
                waiver.get("owner", "?"),
                waiver.get("expires", "?"),
                waiver.get("reason", ""),
            )
        )
    for platform, cfg in sorted(platforms.items()):
        for err in check_platform(
            root, platform, cfg, baseline, accepted_trigger_total
        ):
            errors.append(f"{platform}: {err}")
    report = {
        "ok": not errors,
        "baseline": config.get("baseline"),
        "platforms": len(platforms),
        "claims": {
            p: c.get("claimed_tier", "tier3") for p, c in sorted(platforms.items())
        },
        "warnings": warnings,
        "errors": errors,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
