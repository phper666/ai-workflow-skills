#!/usr/bin/env python3
"""真实需求完整流程 E2E driver（真实 agent + 确定性门禁）。

与 evals/workflow-behavior/run_eval.py（单 skill 隔离场景）互补：本驱动器在
**同一个真实仓库**上按阶段驱动完整研发流程，每阶段用真实 `opencode run` fresh session
读取仓库当前 SKILL.md，阶段之间保留真实产物与 git 历史，最后用确定性门禁链复检。

用法：
  python3 evals/full-chain-e2e/run_e2e.py --repo <目标仓库> --stage <stage> [--model <model>]
  python3 evals/full-chain-e2e/run_e2e.py --repo <目标仓库> --check

阶段提示词见同目录 prompts/*.md（{skill_root} 自动替换为本仓库根）。
--check 只跑离线确定性门禁，不调用模型/网络。
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
PROMPTS = HERE / "prompts"

GATES = [
    ("validate-intake", ["bash", str(REPO_ROOT / "scripts/validate/validate-intake.sh"), "docs/spec/inputs/{slug}.json", "."]),
    ("intake-index", [sys.executable, str(REPO_ROOT / "scripts/intake-index.py"), "check", "--repo", "."]),
    ("validate-consensus", ["bash", str(REPO_ROOT / "scripts/validate/validate-consensus.sh"), "docs/spec/共识-{module}-{slug}.md"]),
    ("validate-design", ["bash", str(REPO_ROOT / "scripts/validate/validate-design.sh"), "docs/design/M1-S1-{module}-{slug}-design.md"]),
    ("merge-readiness", [sys.executable, str(REPO_ROOT / "scripts/merge-readiness.py"), "--repo", ".", "--slug", "{slug}"]),
    ("pr-slug-gate", [sys.executable, str(REPO_ROOT / "scripts/pr-slug-gate.py"), "--repo", ".", "--base", "main"]),
    ("workflow-consistency", [sys.executable, str(REPO_ROOT / "scripts/validate-workflow-consistency.py"), "--repo", "."]),
    ("workflow-check", [sys.executable, str(REPO_ROOT / "scripts/workflow-check.py"), "--repo", "."]),
    ("project-tests", [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"]),
]


def check_gates(repo: Path, slug: str, module: str) -> int:
    results = []
    for name, cmd in GATES:
        rendered = [part.replace("{slug}", slug).replace("{module}", module) for part in cmd]
        proc = subprocess.run(rendered, cwd=repo, capture_output=True, text=True, timeout=180)
        ok = proc.returncode == 0
        results.append({"gate": name, "pass": ok, "exit": proc.returncode})
        print(f"[{'PASS' if ok else 'FAIL'}] {name} (exit={proc.returncode})")
        if not ok:
            print((proc.stdout + proc.stderr)[-1200:])
    passed = sum(1 for r in results if r["pass"])
    print(f"GATES: {passed}/{len(results)} PASS")
    return 0 if passed == len(results) else 1


def run_stage(repo: Path, stage: str, model: str, timeout: int, out: Path) -> int:
    prompt_file = PROMPTS / f"{stage}.md"
    if not prompt_file.is_file():
        print(f"missing prompt: {prompt_file}", file=sys.stderr)
        return 2
    prompt = prompt_file.read_text(encoding="utf-8").replace("{skill_root}", str(REPO_ROOT))
    cmd = [
        "opencode", "run", "--auto", "--format", "json",
        "--model", model, "--title", f"e2e-full-chain-{stage}", prompt,
    ]
    out.mkdir(parents=True, exist_ok=True)
    log_path = out / f"{stage}.log"
    t0 = time.time()
    proc = subprocess.Popen(cmd, cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        stdout, _ = proc.communicate(timeout=timeout)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        proc.kill()
        stdout, _ = proc.communicate()
        rc = 124
    log_path.write_text(stdout, encoding="utf-8")
    texts = []
    for line in stdout.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("type") == "text":
                part = event.get("part") or {}
                if isinstance(part.get("text"), str):
                    texts.append(part["text"])
    (out / f"{stage}.summary.txt").write_text("\n".join(texts), encoding="utf-8")
    print(f"STAGE={stage} EXIT={rc} ELAPSED={time.time()-t0:.1f}s LOG={log_path}")
    print("\n".join(texts)[-1500:])
    return rc


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="目标业务仓库本地克隆路径")
    ap.add_argument("--stage", choices=sorted(p.stem for p in PROMPTS.glob("*.md")) or None)
    ap.add_argument("--check", action="store_true", help="只跑离线确定性门禁链")
    ap.add_argument("--slug", default="m1")
    ap.add_argument("--module", default="order")
    ap.add_argument("--model", default="opencode/iceman-free")
    ap.add_argument("--timeout", type=int, default=1200)
    ap.add_argument("--out", type=Path, default=Path("/tmp/aiwf-full-chain-e2e"))
    args = ap.parse_args()
    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        print(f"repo not found: {repo}", file=sys.stderr)
        return 2
    if args.check:
        return check_gates(repo, args.slug, args.module)
    if not args.stage:
        ap.error("specify --stage or --check")
    return run_stage(repo, args.stage, args.model, args.timeout, args.out)


if __name__ == "__main__":
    sys.exit(main())
