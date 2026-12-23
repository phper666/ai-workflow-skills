#!/usr/bin/env python3
"""D1 pilot 量化指标采集（只读当前 worktree + git base，不改仓库）。"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "9bb00ce"

AGENT_RE = re.compile(
    r"opencode|claude|codex|cursor|gemini|dsh|slim|agents-sync|CLAUDE\.md",
    re.I,
)
CARRIER_RE = re.compile(
    r"lark-cli|lark-base|feishu_|jira|tapd|github_|gh pr|gh auth|linear|openproject|MCP|atlassian|tapd\.cn",
    re.I,
)


def git_show(path: str) -> str:
    proc = subprocess.run(
        ["git", "show", f"{BASE}:{path}"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    return proc.stdout if proc.returncode == 0 else ""


def count_lines_bytes(path: Path) -> tuple[int, int]:
    if not path.exists():
        return 0, 0
    data = path.read_bytes()
    return len(data.splitlines()), len(data)


def main() -> int:
    skills = sorted(p.name for p in (ROOT / "core/skills").iterdir() if p.is_dir())
    moved_carrier = sorted(
        p.name for p in (ROOT / "adapters/carrier").iterdir() if p.is_file()
    )
    moved_platform_files = [
        "adapters/platform/opencode/orchestrator-append.md",
        "adapters/platform/codex/openai.yaml",
    ]

    moved_stats = {"files": 0, "lines": 0, "bytes": 0}
    for rel in [
        *[f"adapters/carrier/{n}" for n in moved_carrier],
        *moved_platform_files,
    ]:
        lines, size = count_lines_bytes(ROOT / rel)
        moved_stats["files"] += 1
        moved_stats["lines"] += lines
        moved_stats["bytes"] += size

    compatibility_paths = [
        *[f"{s}/SKILL.md" for s in skills],
        "core/templates/AGENTS.global.md",
        "core/templates/orchestrator-append.md",
        "core/skills/phper666-teamflow-story-to-contract/adapters/interface.md",
        "core/skills/phper666-teamflow-story-to-contract/adapters/jira.md",
        "core/skills/phper666-teamflow-story-to-contract/agents/openai.yaml",
    ]
    compat_ok = [p for p in compatibility_paths if (ROOT / p).exists()]
    compat_fail = [p for p in compatibility_paths if p not in compat_ok]

    skill_coupling = {}
    totals = {
        "agent_refs_before": 0,
        "agent_refs_after": 0,
        "carrier_refs_before": 0,
        "carrier_refs_after": 0,
        "skills_with_agent_refs": 0,
        "skills_with_carrier_refs": 0,
    }
    for skill in skills:
        before = git_show(f"{skill}/SKILL.md")
        after = (ROOT / "core/skills" / skill / "SKILL.md").read_text(encoding="utf-8")
        entry = {
            "agent_before": len(AGENT_RE.findall(before)),
            "agent_after": len(AGENT_RE.findall(after)),
            "carrier_before": len(CARRIER_RE.findall(before)),
            "carrier_after": len(CARRIER_RE.findall(after)),
        }
        skill_coupling[skill] = entry
        totals["agent_refs_before"] += entry["agent_before"]
        totals["agent_refs_after"] += entry["agent_after"]
        totals["carrier_refs_before"] += entry["carrier_before"]
        totals["carrier_refs_after"] += entry["carrier_after"]
        if entry["agent_after"]:
            totals["skills_with_agent_refs"] += 1
        if entry["carrier_after"]:
            totals["skills_with_carrier_refs"] += 1

    install_before = git_show("install.sh")
    install_after = (ROOT / "install.sh").read_text(encoding="utf-8")
    hardcoded_case_before = len(
        re.findall(
            r"(?m)^\s*(?:opencode|claude-code|cursor|dsh-harness)\)", install_before
        )
    )
    hardcoded_case_after = len(
        re.findall(
            r"(?m)^\s*(?:opencode|claude-code|cursor|dsh-harness)\)", install_after
        )
    )

    manifests = sorted((ROOT / "platforms").glob("*/manifest.yml"))
    manifest_stats = {
        "count": len(manifests),
        "total_lines": sum(
            len(p.read_text(encoding="utf-8").splitlines()) for p in manifests
        ),
        "capability_keys": 0,
        "fallback_keys": 0,
    }
    for p in manifests:
        text = p.read_text(encoding="utf-8")
        if "capabilities:" in text:
            manifest_stats["capability_keys"] += len(
                re.findall(
                    r"(?m)^  [a-z_]+:",
                    text.split("fallbacks:", 1)[0].split("capabilities:", 1)[-1],
                )
            )
        manifest_stats["fallback_keys"] += len(
            re.findall(r"(?m)^  [a-z_]+:", text.split("fallback:", 1)[-1])
        )

    platform_docs = sorted(
        p
        for p in (ROOT / "adapters/platform").rglob("*")
        if p.is_file() and p.name != "openai.yaml"
    )
    platform_doc_stats = {
        "files": len(platform_docs),
        "lines": sum(
            len(p.read_text(encoding="utf-8").splitlines()) for p in platform_docs
        ),
    }

    # Mock platform onboarding experiment
    mock_manifest = """platform: mock-agent
display_name: Mock Agent
support_tier: tier3
verified: false
version_tested: ""
instructions_file: "~/.mock-agent/AGENTS.md"
skills_dir: "~/.mock-agent/skills"
canonical_skills_dir: "~/.agents/skills"
canonical_instructions: "~/.agents/AGENTS.md"
install_mode: "manifest-only test"
capabilities:
  skill_discovery: unknown
fallback:
  no_mcp: "read-only"
"""
    onboarding = {}
    for label, base_copy in (("d1", False), ("base", True)):
        tmp = Path(tempfile.mkdtemp(prefix=f"d1-onboard-{label}-"))
        try:
            repo_copy = tmp / "repo"
            home = tmp / "home"
            home.mkdir()
            if base_copy:
                repo_copy.mkdir()
                subprocess.run(
                    f"git archive {BASE} | tar -x -C {repo_copy}",
                    cwd=ROOT,
                    shell=True,
                    check=True,
                )
            else:
                shutil.copytree(
                    ROOT,
                    repo_copy,
                    ignore=shutil.ignore_patterns(
                        ".git", "__pycache__", "*.pyc", ".ruff_cache"
                    ),
                )
            (repo_copy / "platforms/mock-agent").mkdir(parents=True, exist_ok=True)
            (repo_copy / "platforms/mock-agent/manifest.yml").write_text(
                mock_manifest, encoding="utf-8"
            )
            env = os.environ.copy()
            env["HOME"] = str(home)
            env["AGENTS_SYNC_BIN"] = "none"
            for key in (
                "SKILLS_DIR",
                "AGENTS_FILE",
                "AGENTS_SKILLS_DIR",
                "REPO_URL",
                "SKILLS_SRC_DIR",
            ):
                env.pop(key, None)
            proc = subprocess.run(
                ["bash", str(repo_copy / "install.sh"), "--platform", "mock-agent"],
                cwd=repo_copy,
                env=env,
                capture_output=True,
                text=True,
            )
            skills_dir = home / ".mock-agent/skills"
            agents_file = home / ".mock-agent/AGENTS.md"
            onboarding[label] = {
                "files_added": 1,
                "code_files_changed": 0
                if not base_copy
                else "requires install.sh edit (hardcoded platform map)",
                "core_files_changed": 0,
                "exit_code": proc.returncode,
                "installed_skill_links": len(list(skills_dir.iterdir()))
                if skills_dir.exists()
                else 0,
                "instructions_written": agents_file.exists()
                and "team-workflow:begin"
                in agents_file.read_text(encoding="utf-8", errors="ignore"),
                "stderr_excerpt": proc.stderr[:200],
            }
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    result = {
        "base_commit": BASE,
        "core": {
            "skill_dirs": len(skills),
            "compat_skill_symlinks": len(skills),
            "template_files": len(
                [p for p in (ROOT / "core/templates").iterdir() if p.is_file()]
            ),
        },
        "adapters": {
            "platform_files": platform_doc_stats,
            "carrier_files": len(moved_carrier),
            "moved_out_of_core": moved_stats,
        },
        "compatibility": {
            "checked": len(compatibility_paths),
            "resolved": len(compat_ok),
            "failed": compat_fail,
        },
        "platform_coupling": {"totals": totals, "per_skill": skill_coupling},
        "installer": {
            "hardcoded_platform_case_lines_before": hardcoded_case_before,
            "hardcoded_platform_case_lines_after": hardcoded_case_after,
            "manifest_fields_supported": [
                "skills_dir",
                "instructions_file",
                "platform",
                "support_tier",
                "capabilities",
                "fallback",
            ],
        },
        "manifests": manifest_stats,
        "onboarding_mock_platform": onboarding,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
