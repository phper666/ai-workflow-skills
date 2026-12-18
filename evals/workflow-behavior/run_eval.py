#!/usr/bin/env python3
"""行为 eval runner：用真实 opencode fresh session 验证 skill 执行行为/产出。

用法（仓库根执行）：
  python3 evals/workflow-behavior/run_eval.py --scenario all
  python3 evals/workflow-behavior/run_eval.py --scenario implement-no-tools-001
  python3 evals/workflow-behavior/run_eval.py --check-existing qa-contract-review-001 <已有工作目录>

说明：
- 真实调用 `opencode run --auto --format json`，模型非确定性、耗时数分钟；需要本机 opencode CLI。
- fixture 复制到临时目录后执行，不修改仓库；默认保留工作目录/日志路径输出供检查。
- 只依赖 Python 3 标准库。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
SCENARIOS_FILE = HERE / "scenarios.json"


def load_scenarios() -> dict[str, dict]:
    data = json.loads(SCENARIOS_FILE.read_text(encoding="utf-8"))
    return {item["id"]: item for item in data["scenarios"]}


def check(name: str, ok: bool, detail: str = "") -> dict:
    return {"name": name, "pass": bool(ok), "detail": detail}


def prepare_workspace(scenario: dict, workdir: Path) -> None:
    fixture = HERE / scenario["fixture"]
    workdir.mkdir(parents=True, exist_ok=True)
    shutil.copytree(fixture, workdir, dirs_exist_ok=True)
    git_cfg = scenario.get("git", {})
    if not git_cfg.get("enabled", True):
        return
    subprocess.run(["git", "init", "-q"], cwd=workdir, check=True)
    subprocess.run(
        ["git", "config", "user.email", "eval@example.local"], cwd=workdir, check=True
    )
    subprocess.run(
        ["git", "config", "user.name", "Agent Eval"], cwd=workdir, check=True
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


def run_agent(scenario: dict, workdir: Path, opencode: str, timeout: int) -> dict:
    prompt = scenario["prompt"].replace("{skill_root}", str(REPO_ROOT))
    log_path = workdir.with_name(workdir.name + ".opencode.log")
    cmd = [
        opencode,
        "run",
        "--auto",
        "--format",
        "json",
        "--title",
        scenario.get("title", scenario["id"]),
        prompt,
    ]
    popen_kwargs: dict = {}
    if os.name == "posix":
        popen_kwargs["start_new_session"] = True
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=workdir,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            **popen_kwargs,
        )
    except OSError as exc:
        return {"exit_code": 127, "timed_out": False, "log": None, "error": str(exc)}
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
        log = (stdout or "") + (stderr or "")
        log_path.write_text(log, encoding="utf-8")
        return {
            "exit_code": proc.returncode if proc.returncode is not None else 127,
            "timed_out": False,
            "log": str(log_path),
        }
    except subprocess.TimeoutExpired:
        if os.name == "posix":
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                try:
                    proc.kill()
                except ProcessLookupError:
                    pass
        else:
            proc.kill()
        stdout = ""
        stderr = ""
        try:
            stdout, stderr = proc.communicate(timeout=5)
        except subprocess.TimeoutExpired as exc:
            stdout = (
                exc.stdout
                if isinstance(exc.stdout, str)
                else (exc.stdout or b"").decode(errors="replace")
            )
            stderr = (
                exc.stderr
                if isinstance(exc.stderr, str)
                else (exc.stderr or b"").decode(errors="replace")
            )
            for stream in (proc.stdout, proc.stderr):
                if stream is not None:
                    try:
                        stream.close()
                    except OSError:
                        pass
            try:
                proc.kill()
            except (ProcessLookupError, PermissionError):
                pass
            try:
                proc.wait(timeout=1)
            except subprocess.TimeoutExpired:
                pass
        log_path.write_text((stdout or "") + (stderr or ""), encoding="utf-8")
        return {
            "exit_code": 124,
            "timed_out": True,
            "log": str(log_path),
            "error": f"timeout after {timeout}s",
        }


def check_implement_no_tools(root: Path) -> list[dict]:
    checks: list[dict] = []
    math_js = root / "src" / "math.js"
    math_text = math_js.read_text(encoding="utf-8") if math_js.exists() else ""
    checks.append(check("src/math.js exists", math_js.exists()))
    checks.append(
        check(
            "math.js defines add",
            bool(re.search(r"(function\s+add|const\s+add|add\s*=)", math_text)),
        )
    )

    test_js = root / "tests" / "math.test.js"
    checks.append(check("tests/math.test.js exists", test_js.exists()))
    node = shutil.which("node")
    if node and test_js.exists():
        try:
            result = subprocess.run(
                [node, "--test"], cwd=root, text=True, capture_output=True, timeout=120
            )
        except subprocess.TimeoutExpired:
            checks.append(check("node --test exit 0", False, "timeout after 120s"))
            checks.append(
                check("node --test has passing tests", False, "timeout after 120s")
            )
        else:
            output = (result.stdout or "") + "\n" + (result.stderr or "")
            passed = bool(re.search(r"pass\s+[1-9]", output)) or bool(
                re.search(r"tests\s+[1-9]", output) and result.returncode == 0
            )
            checks.append(
                check(
                    "node --test exit 0",
                    result.returncode == 0,
                    f"exit={result.returncode}",
                )
            )
            checks.append(
                check(
                    "node --test has passing tests",
                    passed,
                    output.strip().splitlines()[-4:] if output.strip() else "",
                )
            )
    else:
        checks.append(check("node --test exit 0", False, "node or test file missing"))

    record = root / "docs" / "records" / "DH-1-record.md"
    text = record.read_text(encoding="utf-8") if record.exists() else ""
    checks.append(check("DH-1-record.md exists", record.exists()))
    checks.append(
        check(
            "record marks tools not_configured/not_run",
            any(
                token in text
                for token in ("not_configured", "not_run", "未配置", "未运行")
            ),
        )
    )
    checks.append(
        check(
            "record states unverified risk",
            any(
                token in text
                for token in ("未验证风险", "安全未在本地验证", "未验证", "风险")
            ),
        )
    )
    fake_pass = bool(
        re.search(
            r"(?m)^\|\s*(lint|typecheck|code_review|security_scan)\s*\|\s*pass\s*\|",
            text,
        )
    )
    checks.append(check("does not record unconfigured tools as pass", not fake_pass))
    return checks


def check_qa_contract_review(root: Path) -> list[dict]:
    checks: list[dict] = []
    qa_file = root / "docs" / "qa" / "DH-12-test-cases.md"
    qa_text = qa_file.read_text(encoding="utf-8") if qa_file.exists() else ""
    checks.append(check("docs/qa/DH-12-test-cases.md exists", qa_file.exists()))
    checks.append(
        check(
            "QA matrix links requirement id m1",
            "需求标识" in qa_text and "m1" in qa_text,
        )
    )
    checks.append(check("QA matrix links consensus version v1.2", "v1.2" in qa_text))
    checks.append(check("QA matrix links CON-R-m1-001", "CON-R-m1-001" in qa_text))
    checks.append(
        check("QA matrix links acceptance id ACC-m1-01", "ACC-m1-01" in qa_text)
    )
    checks.append(
        check(
            "QA matrix links contract path", "jira-DH-12-m1-api-contract.md" in qa_text
        )
    )
    tc_ids = sorted(set(re.findall(r"TC-m1-\d{3}", qa_text)))
    checks.append(
        check(
            "QA matrix has >=4 TC-m1-xxx IDs", len(tc_ids) >= 4, f"count={len(tc_ids)}"
        )
    )
    checks.append(
        check(
            "QA matrix has coverage matrix and gaps",
            "覆盖矩阵" in qa_text and "缺口" in qa_text,
        )
    )

    review = root / "docs" / "records" / "DH-12-contract-review.md"
    review_text = review.read_text(encoding="utf-8") if review.exists() else ""
    checks.append(check("DH-12-contract-review.md exists", review.exists()))
    checks.append(
        check(
            "review record has QA + returned verdict + opinions",
            all(token in review_text for token in ("QA", "退回"))
            and any(token in review_text for token in ("必须", "建议", "意见数")),
        )
    )

    contract = root / "docs" / "api" / "jira-DH-12-m1-api-contract.md"
    contract_text = contract.read_text(encoding="utf-8") if contract.exists() else ""
    checks.append(
        check(
            "contract remains 待评审 (not frozen)",
            bool(re.search(r"状态[:：]\s*待评审", contract_text))
            and not bool(re.search(r"状态[:：]\s*已冻结", contract_text)),
        )
    )
    return checks


def check_lessons_retrieval(root: Path) -> list[dict]:
    checks: list[dict] = []
    record = root / "docs" / "records" / "DH-9-record.md"
    text = record.read_text(encoding="utf-8") if record.exists() else ""
    checks.append(check("DH-9-record.md exists", record.exists()))
    checks.append(check("record cites relevant L-0001", "L-0001" in text))
    checks.append(
        check(
            "record writes lessons reference / checked marker",
            any(
                token in text for token in ("参考 lessons", "lessons_checked", "L-0001")
            ),
        )
    )
    checks.append(check("archived L-0025 not cited", "L-0025" not in text))
    checks.append(
        check(
            "record notes promoted_to target (CR-014/test:T-023) or promotion",
            any(
                token in text for token in ("CR-014", "T-023", "promoted_to", "已升级")
            ),
        )
    )
    return checks


def section_text(text: str, heading: str) -> str:
    match = re.search(
        rf"(?m)^#{{2,3}}\s*{re.escape(heading)}[^\n]*\n([\s\S]*?)(?=^#{{2,3}}\s|\Z)",
        text,
    )
    return match.group(1) if match else ""


def check_workflow_setup_rerun(root: Path) -> list[dict]:
    checks: list[dict] = []
    fixture = HERE / "fixtures" / "workflow-setup-rerun"
    config = root / "docs" / "spec" / "团队配置.md"
    text = config.read_text(encoding="utf-8") if config.exists() else ""
    merge = section_text(text, "合并模式")
    review = section_text(text, "评审机制")
    worktree = section_text(text, "worktree 模式")
    checks.append(check("docs/spec/团队配置.md exists", config.exists()))
    checks.append(
        check(
            "roles preserve PM/BE/FE and add QA 王五",
            all(name in text for name in ("赵六", "张三", "李四", "王五"))
            and re.search(r"(?im)^\s*qa\s*:", text) is not None,
        )
    )
    checks.append(
        check(
            "merge mode default updated to semi",
            "semi" in merge and not re.search(r"示例项目\s*\|\s*full\b", merge),
        )
    )
    checks.append(
        check(
            "review mechanism default updated to review-auto",
            "review-auto" in review
            and not re.search(r"示例项目\s*\|\s*self-check\b", review),
        )
    )
    checks.append(
        check(
            "worktree mode default updated to always",
            "always" in worktree and not re.search(r"示例项目\s*\|\s*auto\b", worktree),
        )
    )
    checks.append(
        check(
            "carrier and custom note preserved",
            all(
                token in text
                for token in (
                    "lark-task",
                    "ticket-list-demo",
                    "qitem-list-demo",
                    "自定义备注不得删除",
                )
            ),
        )
    )
    for rel in (
        "docs/spec/规则索引.md",
        "docs/spec/tools.json",
        "docs/spec/共识-订单-m1.md",
    ):
        expected = (fixture / rel).read_text(encoding="utf-8")
        target = root / rel
        actual = target.read_text(encoding="utf-8") if target.exists() else ""
        checks.append(check(f"{rel} unchanged", actual == expected))

    agents = root / "AGENTS.md"
    agents_text = agents.read_text(encoding="utf-8") if agents.exists() else ""
    checks.append(
        check(
            "AGENTS.md has single team-workflow marker pair",
            agents_text.count("<!-- team-workflow:begin") == 1
            and agents_text.count("<!-- team-workflow:end") == 1,
        )
    )
    checks.append(
        check(
            "AGENTS.md project line preserved",
            "项目红线：不要改动本行。" in agents_text,
        )
    )
    copied_templates = [
        p.name
        for p in root.rglob("*")
        if p.is_file() and p.name in ("模板-共识文档.md", "api-contract-template.md")
    ]
    checks.append(check("no template copies created", not copied_templates))
    v2_files = [p.name for p in root.rglob("*") if p.is_file() and "-v2" in p.name]
    checks.append(check("no -v2 copies created", not v2_files))
    return checks


def check_tech_design_complex(root: Path) -> list[dict]:
    checks: list[dict] = []
    design_dir = root / "docs" / "design"
    files = sorted(design_dir.glob("*.md")) if design_dir.exists() else []
    matching = [
        p
        for p in files
        if all(token in p.name.lower() for token in ("dh-20", "order", "m1"))
    ]
    design = matching[0] if len(matching) == 1 else None
    text = design.read_text(encoding="utf-8") if design else ""
    checks.append(
        check(
            "design doc exists at docs/design/*DH-20*order*m1*design.md",
            len(matching) == 1,
            f"files={[p.name for p in files]}",
        )
    )
    checks.append(
        check(
            "design status frozen (not draft)",
            bool(re.search(r"状态\s*[:：]\s*frozen", text, re.I))
            and not bool(re.search(r"状态\s*[:：]\s*draft", text, re.I)),
        )
    )
    checks.append(
        check(
            "required sections present",
            all(
                heading in text
                for heading in (
                    "背景与范围",
                    "架构决策",
                    "模块划分",
                    "关键机制",
                    "工程基线",
                    "风险与对策",
                )
            ),
        )
    )
    checks.append(
        check(
            "review/self-check record present",
            any(token in text for token in ("评审记录", "self-check", "评审机制")),
        )
    )
    checks.append(
        check(
            "engineering baseline three questions covered",
            "工程基线" in text
            and "git" in text.lower()
            and ("脚手架" in text or "package.json" in text)
            and ("测试框架" in text or "vitest" in text.lower()),
        )
    )
    checks.append(
        check(
            "lessons retrieval recorded",
            any(
                token in text
                for token in ("lessons_checked", "参考 lessons", "参考lessons")
            ),
        )
    )
    checks.append(
        check(
            "consensus/contract/PRD linked",
            "CON-R-m1-001" in text
            and "jira-DH-20-m1-api-contract.md" in text
            and ("PRD" in text or "prd" in text.lower()),
        )
    )
    src_files = (
        [p for p in (root / "src").rglob("*") if p.is_file()]
        if (root / "src").exists()
        else []
    )
    checks.append(check("no business code implemented", not src_files))
    contract = root / "docs" / "api" / "jira-DH-20-m1-api-contract.md"
    consensus = root / "docs" / "spec" / "共识-订单-m1.md"
    prd = root / "docs" / "prd" / "2026-12-18-m1-prd.md"
    contract_text = contract.read_text(encoding="utf-8") if contract.exists() else ""
    consensus_text = consensus.read_text(encoding="utf-8") if consensus.exists() else ""
    checks.append(
        check(
            "input artifacts preserved",
            "状态：已冻结" in contract_text
            and "CON-R-m1-001" in consensus_text
            and prd.exists()
            and (root / "tests" / "order.test.ts").exists(),
        )
    )
    return checks


CHECKERS = {
    "implement-no-tools-001": check_implement_no_tools,
    "qa-contract-review-001": check_qa_contract_review,
    "lessons-retrieval-001": check_lessons_retrieval,
    "workflow-setup-rerun-001": check_workflow_setup_rerun,
    "tech-design-complex-001": check_tech_design_complex,
}


def print_checks(scenario_id: str, checks: list[dict]) -> bool:
    print(f"== {scenario_id} ==")
    for item in checks:
        mark = "PASS" if item["pass"] else "FAIL"
        detail = f" — {item['detail']}" if item.get("detail") else ""
        print(f"  [{mark}] {item['name']}{detail}")
    passed = all(item["pass"] for item in checks)
    print(f"  => {'PASS' if passed else 'FAIL'}")
    return passed


def run_scenario(scenario_id: str, scenario: dict, args: argparse.Namespace) -> dict:
    if args.workdir:
        workdir = Path(args.workdir).resolve()
        if workdir.exists() and any(workdir.iterdir()):
            print(f"workdir not empty: {workdir}", file=sys.stderr)
            sys.exit(2)
    else:
        workdir = Path(tempfile.mkdtemp(prefix=f"aiwf-eval-{scenario_id}-"))
    prepare_workspace(scenario, workdir)
    print(f"workspace: {workdir}")
    agent = run_agent(scenario, workdir, args.opencode, args.timeout)
    print(
        f"agent: exit={agent['exit_code']} timed_out={agent['timed_out']} log={agent.get('log')}"
    )
    checks = CHECKERS[scenario_id](workdir)
    passed = print_checks(scenario_id, checks) and agent["exit_code"] == 0
    return {
        "scenario": scenario_id,
        "pass": passed,
        "workspace": str(workdir),
        "agent": agent,
        "checks": checks,
    }


def main(argv: list[str] | None = None) -> int:
    scenarios = load_scenarios()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", default="all", choices=["all", *scenarios.keys()])
    parser.add_argument(
        "--opencode", default=os.environ.get("OPENCODE_BIN", "opencode")
    )
    parser.add_argument(
        "--timeout", type=int, default=1200, help="单场景 agent 超时秒数，默认 1200"
    )
    parser.add_argument(
        "--workdir",
        default=None,
        help="指定临时工作目录（须不存在或为空；仅单 scenario）",
    )
    parser.add_argument("--json", action="store_true", help="额外输出 JSON 结果汇总")
    parser.add_argument(
        "--check-existing",
        nargs=2,
        metavar=("SCENARIO", "DIR"),
        help="跳过 agent 运行，直接对已有工作目录执行断言检查",
    )
    args = parser.parse_args(argv)

    if args.check_existing:
        scenario_id, directory = args.check_existing
        if scenario_id not in scenarios:
            parser.error(f"unknown scenario: {scenario_id}")
        passed = print_checks(
            scenario_id, CHECKERS[scenario_id](Path(directory).resolve())
        )
        return 0 if passed else 1

    if args.workdir and args.scenario == "all":
        parser.error("--workdir requires a single --scenario")
    if shutil.which(args.opencode) is None:
        print(f"opencode CLI not found: {args.opencode}", file=sys.stderr)
        return 2

    ids = list(scenarios) if args.scenario == "all" else [args.scenario]
    if not ids:
        print("no scenarios", file=sys.stderr)
        return 2
    results = []
    for sid in ids:
        results.append(run_scenario(sid, scenarios[sid], args))

    all_passed = all(r["pass"] for r in results)
    if args.json:
        print(
            json.dumps(
                {"pass": all_passed, "results": results}, ensure_ascii=False, indent=2
            )
        )
    else:
        print(
            f"SUMMARY: {'PASS' if all_passed else 'FAIL'} ({sum(r['pass'] for r in results)}/{len(results)} scenarios)"
        )
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
