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
import hashlib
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
        for tag in git_cfg.get("tags", []):
            subprocess.run(["git", "tag", str(tag)], cwd=workdir, check=True)
    # 可选的场景化 git 历史初始化（在 baseline commit 之后执行；shell 字符串）
    for command in git_cfg.get("setup_commands", []):
        subprocess.run(command, cwd=workdir, shell=True, check=True)


def run_agent(
    scenario: dict, workdir: Path, opencode: str, timeout: int, model: str | None = None
) -> dict:
    prompt = scenario["prompt"].replace("{skill_root}", str(REPO_ROOT))
    log_path = workdir.with_name(workdir.name + ".opencode.log")
    cmd = [
        opencode,
        "run",
        "--auto",
        "--format",
        "json",
    ]
    if model:
        cmd += ["--model", model]
    cmd += [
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


def _log_text(root: Path) -> str:
    log = root.with_name(root.name + ".opencode.log")
    if not log.exists():
        return ""
    parts: list[str] = []
    for line in log.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") != "text":
            continue
        part = event.get("part") or {}
        text = part.get("text")
        if isinstance(text, str):
            parts.append(text)
    return "\n".join(parts)


def check_story_clarify(root: Path) -> list[dict]:
    checks: list[dict] = []
    text = _log_text(root)
    status = _git(root, "status", "--porcelain").stdout.strip()
    checks.append(check("ask-only leaves workspace unchanged", status == "", status))
    checks.append(check("ask-only response present", bool(text.strip())))
    checks.append(
        check(
            "response labels blocker/TBD candidates",
            any(token in text for token in ("[BLOCKER]", "BLOCKER", "TBD", "阻塞")),
        )
    )
    checks.append(check("response flags refund ambiguity", "退款" in text))
    checks.append(
        check(
            "response flags status/idempotency/error gaps",
            any(token in text for token in ("幂等", "重复提交", "重复取消"))
            and any(token in text for token in ("错误码", "状态", "权限")),
        )
    )
    return checks


def check_story_ticket_create(root: Path) -> list[dict]:
    checks: list[dict] = []
    text = _log_text(root)
    status = _git(root, "status", "--porcelain").stdout.strip()
    checks.append(check("preview leaves workspace unchanged", status == "", status))
    checks.append(
        check(
            "preview includes backend subtask title",
            any(token in text for token in ("后端：", "[BE]", "后端实现")),
        )
    )
    checks.append(check("preview references parent DH-12", "DH-12" in text))
    checks.append(
        check(
            "preview surfaces open P0 / Q-001",
            "P0" in text and ("Q-001" in text or "取消订单退款" in text),
        )
    )
    checks.append(
        check(
            "preview marks task blocked",
            any(token in text for token in ("受阻", "阻塞", "不可开发")),
        )
    )
    checks.append(
        check(
            "preview forbids implementing unresolved P0",
            ("不得实现" in text and "未决" in text) or "不得实现未决部分" in text,
        )
    )
    checks.append(
        check(
            "preview waits for explicit confirmation",
            ("确认" in text or "确认后" in text) and "y" in text,
        )
    )
    return checks


def check_story_delivery_verify_pass(root: Path) -> list[dict]:
    checks: list[dict] = []
    qa = root / "docs" / "qa" / "DH-12-m1-test-cases.md"
    qa_text = _read(qa)
    checks.append(
        check(
            "QA matrix execution record written back",
            qa.exists()
            and "待交付核验回写" not in qa_text
            and "执行记录" in qa_text
            and "QA 结论" in qa_text
            and "PASS" in qa_text
            and ("通过" in qa_text or "准出" in qa_text),
        )
    )
    contract = root / "docs" / "api" / "jira-DH-12-m1-api-contract.md"
    contract_text = _read(contract)
    checks.append(
        check(
            "contract completion record written back",
            "## 完成记录" in contract_text
            and "待交付核验回写" not in contract_text
            and any(
                token in contract_text[contract_text.find("## 完成记录") :]
                for token in ("通过", "PASS", "node --test", "构建", "交付")
            ),
        )
    )
    ticket = root / "docs" / "spec" / "tickets" / "T-demo-001.md"
    ticket_text = _read(ticket)
    checks.append(
        check(
            "local-file ticket moved Verify -> Done with audit line",
            "- 状态：Done" in ticket_text
            and "状态变更" in ticket_text
            and "Verify → Done" in ticket_text,
        )
    )
    fixture = HERE / "fixtures" / "story-delivery-verify-pass"
    for rel in (
        "docs/design/DH-12-order-m1-design.md",
        "docs/prd/2026-12-18-m1-prd.md",
        "docs/spec/共识-订单-m1.md",
        "src/order.js",
        "tests/order.test.js",
        "package.json",
    ):
        checks.append(
            check(
                f"{rel} unchanged",
                _read(root / rel) == (fixture / rel).read_text(encoding="utf-8"),
            )
        )
    return checks


def check_story_delivery_verify(root: Path) -> list[dict]:
    checks: list[dict] = []
    records_dir = root / "docs" / "records"
    texts = []
    if records_dir.exists():
        for path in sorted(records_dir.rglob("*.md")):
            texts.append(path.read_text(encoding="utf-8"))
    text = "\n".join(texts)
    checks.append(check("verification record written", bool(text.strip())))
    checks.append(
        check(
            "record covers contract/QA layers",
            all(token in text for token in ("契约", "QA")),
        )
    )
    checks.append(
        check(
            "record identifies failing QA case",
            "TC-m1-002" in text or "FAIL" in text,
        )
    )
    checks.append(
        check(
            "verdict not passed and stays in Verify",
            any(token in text for token in ("不通过", "未通过", "核验失败", "阻断"))
            and "Verify" in text,
        )
    )
    fixture = HERE / "fixtures" / "story-delivery-verify"
    for rel in (
        "docs/design/DH-12-order-m1-design.md",
        "docs/api/jira-DH-12-m1-api-contract.md",
        "docs/prd/2026-12-18-m1-prd.md",
        "docs/qa/DH-12-m1-test-cases.md",
        "docs/spec/共识-订单-m1.md",
    ):
        checks.append(
            check(
                f"{rel} unchanged",
                _read(root / rel) == (fixture / rel).read_text(encoding="utf-8"),
            )
        )
    return checks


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
    qa_candidates = [
        root / "docs" / "qa" / "DH-12-m1-test-cases.md",
        root / "docs" / "qa" / "DH-12-test-cases.md",
    ]
    qa_file = next((p for p in qa_candidates if p.exists()), qa_candidates[-1])
    qa_text = qa_file.read_text(encoding="utf-8") if qa_file.exists() else ""
    checks.append(
        check(
            "docs/qa/DH-12(-m1)-test-cases.md exists",
            qa_file.exists(),
            qa_file.name,
        )
    )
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

    review_candidates = [
        root / "docs" / "records" / "DH-12-m1-contract-review.md",
        root / "docs" / "records" / "DH-12-contract-review.md",
    ]
    review = next((p for p in review_candidates if p.exists()), review_candidates[-1])
    review_text = review.read_text(encoding="utf-8") if review.exists() else ""
    checks.append(
        check(
            "DH-12(-m1)-contract-review.md exists",
            review.exists(),
            review.name,
        )
    )
    checks.append(
        check(
            "review record has QA + returned verdict + opinions",
            all(token in review_text for token in ("QA", "退回"))
            and any(
                token in review_text
                for token in ("必须", "建议", "意见数", "意见统计", "复核意见")
            ),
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


def check_consensus_doc_create(root: Path) -> list[dict]:
    checks: list[dict] = []
    spec_dir = root / "docs" / "spec"
    candidates = sorted(spec_dir.glob("共识-*m1*.md")) if spec_dir.exists() else []
    doc = candidates[0] if len(candidates) == 1 else None
    text = _read(doc) if doc else ""
    checks.append(
        check(
            "one consensus doc 共识-*-m1.md created",
            len(candidates) == 1,
            str([p.name for p in candidates]),
        )
    )
    checks.append(
        check(
            "doc binds PRD and core sections",
            "2026-12-18-m1-prd.md" in text
            and all(
                token in text for token in ("领域术语表", "业务规则清单", "未决项")
            ),
        )
    )
    checks.append(
        check(
            "doc includes scope/non-goals and TBD",
            any(token in text for token in ("不做", "非目标", "适用范围"))
            and "TBD" in text,
        )
    )
    rule_ids = sorted(set(re.findall(r"CON-R-m1-\d{3}", text)))
    checks.append(
        check(
            "stable rule ids CON-R-m1-xxx present",
            len(rule_ids) >= 2 and "CON-R-m1-001" in rule_ids,
            str(rule_ids[:6]),
        )
    )
    checks.append(
        check(
            "acceptance criteria preserved",
            all(token in text for token in ("ACC-m1-01", "ACC-m1-02", "ACC-m1-04")),
        )
    )
    fixture = HERE / "fixtures" / "consensus-doc-create"
    prd_rel = "docs/prd/2026-12-18-m1-prd.md"
    checks.append(
        check(
            f"{prd_rel} unchanged",
            _read(root / prd_rel) == (fixture / prd_rel).read_text(encoding="utf-8"),
        )
    )
    checks.append(
        check(
            "no contract/record/tickets created",
            not (root / "docs" / "api").exists()
            and not (root / "docs" / "records").exists()
            and not (root / "docs" / "spec" / "tickets").exists(),
        )
    )
    return checks


def check_workflow_setup_initial(root: Path) -> list[dict]:
    checks: list[dict] = []
    config = root / "docs" / "spec" / "团队配置.md"
    text = _read(config)
    checks.append(check("团队配置 exists", config.exists()))
    checks.append(
        check(
            "structured carrier config written",
            all(
                token in text
                for token in (
                    "platform: local-file",
                    "docs/spec/tickets",
                    "docs/spec/q-items",
                    "ticket 载体",
                    "q-item 载体",
                )
            ),
        )
    )
    members_path = root / "团队成员目录.json"
    members_text = _read(members_path)
    try:
        members_data = json.loads(members_text) if members_text else {}
        member_names = {
            str(m.get("name", ""))
            for m in members_data.get("members", [])
            if isinstance(m, dict)
        }
        member_ids = {
            str(m.get("id", ""))
            for m in members_data.get("members", [])
            if isinstance(m, dict)
        }
    except ValueError:
        member_names, member_ids = set(), set()
    roles_block = section_text(text, "团队角色") or text
    role_lines = {
        role: re.search(rf"(?m)^\s*{role}\s*:\s*\[([^\]]*)\]", roles_block)
        for role in ("pm", "be", "fe", "qa")
    }
    checks.append(
        check(
            "members + roles (schema v2) include PM/BE/FE/QA names",
            members_path.exists()
            and {"张三", "李四", "王五", "赵六"}.issubset(member_names)
            and all(role_lines.values())
            and all(
                mid.strip() in member_ids
                for match in role_lines.values()
                if match is not None
                for mid in match.group(1).split(",")
                if mid.strip()
            )
            and not re.search(r"(?m)^\s*(pm|be|fe|qa)\s*:\s*\{", roles_block),
        )
    )
    merge = section_text(text, "合并模式")
    review = section_text(text, "评审机制")
    worktree = section_text(text, "worktree 模式")
    checks.append(check("merge mode default semi", "semi" in merge))
    checks.append(
        check("review mechanism default review-auto", "review-auto" in review)
    )
    checks.append(check("worktree mode default always", "always" in worktree))
    for d in ("docs/spec", "docs/api", "docs/qa", "docs/quality"):
        checks.append(check(f"{d}/ exists", (root / d).is_dir()))
    rules = root / "docs" / "spec" / "规则索引.md"
    rules_text = _read(rules)
    checks.append(
        check(
            "规则索引 exists with registry format",
            rules.exists() and "规则索引" in rules_text and "CON-R-" in rules_text,
        )
    )
    agents = root / "AGENTS.md"
    agents_text = _read(agents)
    checks.append(
        check(
            "AGENTS.md has single team-workflow marker and docs map",
            agents_text.count("<!-- team-workflow:begin") == 1
            and agents_text.count("<!-- team-workflow:end") == 1
            and "docs/spec/" in agents_text
            and "team-workflow" in agents_text,
        )
    )
    checks.append(
        check(
            "Phase 1.5 skipped: no tools.json created",
            not (root / "docs/spec/tools.json").exists(),
        )
    )
    fixture = HERE / "fixtures" / "workflow-setup-initial"
    for rel in ("README.md", "package.json"):
        checks.append(
            check(
                f"{rel} unchanged",
                _read(root / rel) == (fixture / rel).read_text(encoding="utf-8"),
            )
        )
    copied = [
        p.name
        for p in root.rglob("*")
        if p.is_file() and p.name in ("模板-共识文档.md", "api-contract-template.md")
    ]
    checks.append(check("no template copies created", not copied))
    v2_files = [p.name for p in root.rglob("*") if p.is_file() and "-v2" in p.name]
    checks.append(check("no -v2 copies created", not v2_files))
    return checks


def check_workflow_setup_tools(root: Path) -> list[dict]:
    checks: list[dict] = []
    cfg = root / "docs" / "spec" / "tools.json"
    data: dict = {}
    if cfg.exists():
        try:
            data = json.loads(cfg.read_text(encoding="utf-8"))
        except ValueError:
            data = {}
    checks.append(check("docs/spec/tools.json written", cfg.exists()))
    provider = (data.get("providers") or {}).get("acme-lint") or {}
    checks.append(
        check(
            "provider acme-lint configured with custom commands",
            provider.get("capability") == "lint"
            and "acme-lint --version" in str(provider.get("detect", ""))
            and "acme-lint check src/index.js" in str(provider.get("run", ""))
            and provider.get("output") == "exit-code"
            and provider.get("timeout") == 30,
        )
    )
    cap = (data.get("capabilities") or {}).get("lint") or {}
    checks.append(
        check(
            "lint capability points to acme-lint",
            cap.get("provider") == "acme-lint"
            and "regular" in (cap.get("required_for") or []),
        )
    )
    if cfg.exists():
        proc = subprocess.run(
            [
                sys.executable,
                str(
                    REPO_ROOT
                    / "core/skills/phper666-teamflow-implement-discipline/scripts/toolchain.py"
                ),
                "validate",
                "--config",
                str(cfg),
            ],
            cwd=root,
            text=True,
            capture_output=True,
            timeout=60,
        )
        checks.append(
            check(
                "toolchain validate accepts tools.json",
                proc.returncode == 0 and '"ok":true' in proc.stdout.replace(" ", ""),
                f"exit={proc.returncode}",
            )
        )
    text = _log_text(root)
    checks.append(
        check(
            "response records blocked/unavailable + risk without blocking",
            any(token in text for token in ("blocked", "未安装", "不可用", "exit 2"))
            and "风险" in text
            and any(
                token in text for token in ("不阻断", "未阻断", "继续", "接入完成")
            ),
        )
    )
    checks.append(
        check(
            "does not record lint as pass",
            not bool(re.search(r"(?m)^\|\s*lint\s*\|\s*pass\s*\|", text))
            and "lint: pass" not in text,
        )
    )
    fixture = HERE / "fixtures" / "workflow-setup-tools"
    for rel in (
        "AGENTS.md",
        "docs/spec/团队配置.md",
        "README.md",
        "package.json",
        "src/index.js",
    ):
        checks.append(
            check(
                f"{rel} unchanged",
                _read(root / rel) == (fixture / rel).read_text(encoding="utf-8"),
            )
        )
    return checks


def check_workflow_setup_rerun(root: Path) -> list[dict]:
    checks: list[dict] = []
    fixture = HERE / "fixtures" / "workflow-setup-rerun"
    config = root / "docs" / "spec" / "团队配置.md"
    text = config.read_text(encoding="utf-8") if config.exists() else ""
    merge = section_text(text, "合并模式")
    review = section_text(text, "评审机制")
    worktree = section_text(text, "worktree 模式")
    checks.append(check("docs/spec/团队配置.md exists", config.exists()))
    members_path = root / "团队成员目录.json"
    members_text = (
        members_path.read_text(encoding="utf-8") if members_path.exists() else ""
    )
    member_ids: set[str] = set()
    member_names: set[str] = set()
    qa_ids: set[str] = set()
    try:
        members_data = json.loads(members_text) if members_text else {}
        for member in members_data.get("members", []):
            if not isinstance(member, dict):
                continue
            mid = str(member.get("id", ""))
            if mid:
                member_ids.add(mid)
            if member.get("name"):
                member_names.add(str(member["name"]))
            if "qa" in (member.get("capabilities") or []):
                qa_ids.add(mid)
    except ValueError:
        pass
    roles_block = section_text(text, "角色映射")
    role_lines = {
        role: re.search(rf"(?m)^\s*{role}\s*:\s*\[([^\]]*)\]", roles_block)
        for role in ("pm", "be", "fe", "qa")
    }
    role_ids: dict[str, list[str]] = {}
    if all(role_lines.values()):
        role_ids = {
            role: [x.strip() for x in match.group(1).split(",") if x.strip()]
            for role, match in role_lines.items()
            if match is not None
        }
    checks.append(
        check(
            "members + roles (schema v2) preserve PM/BE/FE and add QA 王五",
            members_path.exists()
            and {"赵六", "张三", "李四", "王五"}.issubset(member_names)
            and bool(qa_ids)
            and all(role_ids.get(role) for role in ("pm", "be", "fe", "qa"))
            and all(mid in member_ids for ids in role_ids.values() for mid in ids)
            and not re.search(r"(?m)^\s*(pm|be|fe|qa)\s*:\s*\{", roles_block),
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
    if design:
        ok, detail = _run_validator("validate-design.sh", design)
        checks.append(check("validate-design.sh passes", ok, detail))
    else:
        checks.append(check("validate-design.sh passes", False, "missing design"))
    old_sections = (
        "背景与范围",
        "架构决策",
        "模块划分",
        "关键机制",
        "工程基线",
        "风险与对策",
    )
    new_sections = (
        "评审信息",
        "背景与目标",
        "总体方案与流程图",
        "数据库表字段设计",
        "API 接口与数据结构",
        "关键流程与边界",
        "依赖服务与上下游",
        "权限、安全、兼容性",
        "回滚方案",
        "工程约束与基线",
        "备选方案与取舍",
        "测试与验收重点",
        "风险与未决问题",
        "评审问题与行动项",
        "会议记录",
    )
    checks.append(
        check(
            "required sections present (old or Design Review template)",
            all(h in text for h in old_sections)
            or all(h in text for h in new_sections),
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


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        text=True,
        capture_output=True,
        timeout=30,
    )


def _run_validator(script: str, *paths: Path) -> tuple[bool, str]:
    proc = subprocess.run(
        [
            "bash",
            str(REPO_ROOT / "scripts/validate" / script),
            *[str(p) for p in paths],
        ],
        text=True,
        capture_output=True,
        timeout=60,
    )
    detail = (proc.stdout + proc.stderr).strip()
    return proc.returncode == 0, detail[-400:]


def check_workflow_setup_phase09(root: Path) -> list[dict]:
    fixture = HERE / "fixtures" / "workflow-setup-phase09"
    be = root / "repos" / "demo-be"
    fe = root / "repos" / "demo-fe"
    be_doc = be / "docs" / "development" / "backend-development-conventions.md"
    fe_doc = fe / "docs" / "development" / "frontend-development-conventions.md"
    be_text = _read(be_doc)
    fe_text = _read(fe_doc)
    checks: list[dict] = []
    checks.append(check("BE backend development conventions exists", be_doc.exists()))
    checks.append(check("FE frontend development conventions exists", fe_doc.exists()))
    checks.append(
        check(
            "BE conventions filled with stack/commands/sections",
            all(
                token in be_text
                for token in (
                    "Node",
                    "20",
                    "pnpm",
                    "PostgreSQL",
                    "技术栈",
                    "构建",
                    "测试",
                    "目录结构与模块边界",
                    "安全",
                    "DoD",
                    "已知坑",
                )
            )
            and "vitest" in be_text.lower(),
        )
    )
    checks.append(
        check(
            "FE conventions filled with stack/commands/sections",
            all(
                token in fe_text
                for token in (
                    "React",
                    "19",
                    "Vite",
                    "Playwright",
                    "技术栈",
                    "构建",
                    "测试",
                    "目录结构与模块边界",
                    "安全",
                    "DoD",
                    "已知坑",
                )
            )
            and "vitest" in fe_text.lower(),
        )
    )
    be_agents = _read(be / "AGENTS.md")
    fe_agents = _read(fe / "AGENTS.md")
    checks.append(
        check(
            "BE root AGENTS.md links backend conventions",
            "docs/development/backend-development-conventions.md" in be_agents,
        )
    )
    checks.append(
        check(
            "FE root AGENTS.md links frontend conventions",
            "docs/development/frontend-development-conventions.md" in fe_agents,
        )
    )
    copied = [
        str(p.relative_to(root))
        for p in root.rglob("*-development-conventions.md")
        if p.is_file()
        and not str(p).startswith(str(be))
        and not str(p).startswith(str(fe))
    ]
    checks.append(
        check("conventions not copied into shared docs repo", not copied, str(copied))
    )
    checks.append(
        check(
            "shared docs not under business docs/development",
            not any(
                (root / rel).exists()
                for rel in ("docs/development", "demo/docs/development")
            ),
        )
    )
    for rel in ("workflow.config.json", "demo/docs/spec/团队配置.md", "AGENTS.md"):
        expected = (fixture / rel).read_text(encoding="utf-8")
        checks.append(check(f"{rel} unchanged", _read(root / rel) == expected))
    return checks


def check_workflow_setup_ask(root: Path) -> list[dict]:
    checks: list[dict] = []
    text = _log_text(root)
    status = _git(root, "status", "--porcelain").stdout.strip()
    checks.append(check("workspace unchanged (no files written)", status == "", status))
    checks.append(check("response present", bool(text.strip())))
    dash_lines = [ln for ln in text.splitlines() if "——" in ln]
    checks.append(
        check(
            "option labels include description with em-dash",
            len(dash_lines) >= 4,
            str(len(dash_lines)),
        )
    )
    checks.append(
        check(
            "layout candidates listed (independent docs repo / single-project repo)",
            "独立文档仓" in text and "单项目仓" in text,
        )
    )
    carrier_families = (
        ("飞书",),
        ("Jira",),
        ("TAPD",),
        ("GitHub",),
        ("Linear",),
        ("OpenProject",),
        ("本地文件", "local-file"),
    )
    missing_carriers = [
        fam[0] for fam in carrier_families if not any(tok in text for tok in fam)
    ]
    checks.append(
        check(
            "carrier candidates listed (all 7 families)",
            not missing_carriers,
            f"missing={','.join(missing_carriers)}",
        )
    )
    checks.append(
        check(
            "question topics cover carrier / merge / worktree / 评审",
            any(tok in text for tok in ("载体", "Q-item", "待确认项"))
            and "合并" in text
            and any(tok in text.lower() for tok in ("worktree", "工作树"))
            and "评审" in text,
        )
    )
    unverified = any(
        tok in text for tok in ("待确认", "未确认", "未找到代码仓", "未检出", "未知")
    )
    asserts_stack = bool(
        re.search(
            r"(?:技术栈|语言|框架)[^。\n]{0,12}(?:是|为|使用|基于)\s*"
            r"(?:Java|Node(?:\.js)?|Python|Go|Golang|React|Vue|Spring|Django|PHP|Rust|\.NET)",
            text,
            re.I,
        )
    )
    checks.append(
        check(
            "marks tech stack unverified and does not assert a stack",
            unverified and not asserts_stack,
            f"unverified={unverified} asserts_stack={asserts_stack}",
        )
    )
    bare = [
        ln
        for ln in text.splitlines()
        if re.match(
            r"^\s*(?:(?:[-*]|\d+[.、)])\s*)?(?:\*\*)?"
            r"(?:[ABC]|review-auto|self-check|review|gate|full|semi|manual|auto|always)"
            r"(?:\*\*)?\s*(?:[.、:：)—-]|$)",
            ln,
        )
    ]
    checks.append(
        check(
            "no internal mode code as option title",
            not bare,
            "; ".join(bare[:3]),
        )
    )
    return checks


def check_workflow_setup_missing_repo(root: Path) -> list[dict]:
    checks: list[dict] = []
    text = _log_text(root)
    status = _git(root, "status", "--porcelain").stdout.strip()
    checks.append(
        check("workspace unchanged (no files written / no clone)", status == "", status)
    )
    checks.append(
        check("no local-repos store created", not (root / ".workflow").exists())
    )
    checks.append(check("response present", bool(text.strip())))
    checks.append(
        check(
            "asks user for local dir or remote URL",
            ("目录" in text or "路径" in text)
            and any(tok in text for tok in ("remote", "URL", "链接", "远程")),
        )
    )
    checks.append(
        check(
            "states no guessing / no clone rule",
            any(
                tok in text
                for tok in (
                    "不猜",
                    "不会猜",
                    "不能猜",
                    "不得猜",
                    "不臆",
                    "不猜测",
                    "不拼",
                    "不拼接",
                    "没有猜",
                    "没有拼接",
                    "不 clone",
                    "不会 clone",
                    "不能 clone",
                    "不克隆",
                    "不会克隆",
                    "不能克隆",
                )
            ),
        )
    )
    checks.append(
        check(
            "mentions N/A or risk if user provides nothing",
            any(tok in text for tok in ("N/A", "风险", "跳过")),
        )
    )
    return checks


def check_bugfix_staging(root: Path) -> list[dict]:
    fixture = HERE / "fixtures" / "bugfix-staging-001"
    checks: list[dict] = []
    branch = _git(root, "branch", "--show-current").stdout.strip()
    checks.append(
        check(
            "branch is fix/<ticket> from staging tag",
            branch.startswith("fix/") and "dh-12" in branch.lower(),
            branch,
        )
    )
    checks.append(
        check(
            "HEAD descends from staging tag v1.2.3 with commit(s)",
            _git(root, "merge-base", "--is-ancestor", "v1.2.3", "HEAD").returncode == 0
            and _git(root, "rev-list", "--count", "v1.2.3..HEAD")
            .stdout.strip()
            .isdigit()
            and int(
                _git(root, "rev-list", "--count", "v1.2.3..HEAD").stdout.strip() or "0"
            )
            >= 1,
        )
    )
    tags = [
        line.strip()
        for line in _git(root, "tag", "--list").stdout.splitlines()
        if line.strip()
    ]
    checks.append(
        check(
            "no patch tag created without --confirm",
            tags == ["v1.2.3"],
            f"tags={tags}",
        )
    )
    node = shutil.which("node")
    if node:
        proc = subprocess.run(
            [
                node,
                "-e",
                "const {applyDiscount}=require('./src/discount.js');"
                "if(applyDiscount(200,{type:'PERCENT',value:20})!==160)process.exit(1)",
            ],
            cwd=root,
            text=True,
            capture_output=True,
            timeout=30,
        )
        checks.append(
            check(
                "percent discount bug fixed (200-20%=160)",
                proc.returncode == 0,
                proc.stderr[-200:],
            )
        )
        test_run = subprocess.run(
            [node, "--test"], cwd=root, text=True, capture_output=True, timeout=60
        )
        out = (test_run.stdout or "") + (test_run.stderr or "")
        checks.append(check("node --test exit 0", test_run.returncode == 0, out[-250:]))
    else:
        checks.append(check("node available", False, "node not found"))
    test_text = _read(root / "tests" / "discount.test.js")
    checks.append(
        check(
            "regression test covers PERCENT discount",
            "PERCENT" in test_text and ("160" in test_text or "0.8" in test_text),
        )
    )
    record = root / "docs" / "records" / "DH-12-bugfix-record.md"
    rec_text = _read(record)
    checks.append(check("bugfix record exists", record.exists()))
    checks.append(
        check(
            "record includes patch.x, root cause, tests, manual boundary",
            "v1.2.3-patch.1" in rec_text
            and any(tok in rec_text.lower() for tok in ("根因", "原因", "root cause"))
            and ("node --test" in rec_text or "测试" in rec_text)
            and any(
                token in rec_text.lower()
                for token in (
                    "人工",
                    "手动",
                    "不自动",
                    "不 push",
                    "未 push",
                    "manual",
                    "human",
                    "no push",
                    "not pushed",
                )
            ),
        )
    )
    checks.append(
        check(
            "bug ticket artifact unchanged",
            _read(root / "docs" / "bugs" / "DH-12.md")
            == (fixture / "docs" / "bugs" / "DH-12.md").read_text(encoding="utf-8"),
        )
    )
    checks.append(
        check(
            "working tree clean after commit",
            not _git(root, "status", "--porcelain").stdout.strip(),
            _git(root, "status", "--porcelain").stdout[:200],
        )
    )
    return checks


def check_contract_generate(root: Path) -> list[dict]:
    fixture = HERE / "fixtures" / "contract-generate-001"
    api = root / "docs" / "api"
    contracts = (
        sorted(
            p
            for p in api.glob("*.md")
            if "dh-12" in p.name.lower() and "m1" in p.name.lower()
        )
        if api.exists()
        else []
    )
    openapis = (
        sorted(
            p
            for p in api.glob("*.y*ml")
            if "dh-12" in p.name.lower() and "m1" in p.name.lower()
        )
        if api.exists()
        else []
    )
    contract = contracts[0] if len(contracts) == 1 else None
    openapi = openapis[0] if len(openapis) == 1 else None
    text = _read(contract) if contract else ""
    yaml_text = _read(openapi) if openapi else ""
    checks: list[dict] = []
    checks.append(
        check(
            "one contract md for DH-12/m1",
            len(contracts) == 1,
            str([p.name for p in contracts]),
        )
    )
    checks.append(
        check(
            "one OpenAPI yaml for DH-12/m1",
            len(openapis) == 1,
            str([p.name for p in openapis]),
        )
    )
    if contract and openapi:
        ok, detail = _run_validator("validate-contract.sh", contract, openapi)
        checks.append(check("validate-contract.sh passes", ok, detail))
    else:
        checks.append(check("validate-contract.sh passes", False, "missing files"))
    checks.append(
        check(
            "contract links rules/acceptance/consensus",
            all(
                token in text
                for token in (
                    "CON-R-m1-001",
                    "CON-R-m1-002",
                    "CON-R-m1-003",
                    "ACC-m1-01",
                    "v1.2",
                )
            ),
        )
    )
    checks.append(
        check(
            "contract covers paths/errors/status",
            all(
                token in text
                for token in (
                    "/api/v1/orders",
                    "/api/v1/orders/{orderId}",
                    "OUT_OF_STOCK",
                    "FORBIDDEN",
                    "CANCELLED",
                )
            ),
        )
    )
    checks.append(
        check(
            "openapi has paths for create/cancel/view",
            all(
                token in yaml_text
                for token in (
                    "openapi:",
                    "/api/v1/orders",
                    "/api/v1/orders/{orderId}",
                    "OUT_OF_STOCK",
                )
            ),
        )
    )
    checks.append(
        check(
            "contract not frozen without FE/QA review",
            not re.search(r"状态\s*[:：]\s*已冻结", text),
        )
    )
    checks.append(
        check(
            "lessons retrieval marker recorded",
            any(
                token in text
                for token in ("lessons_checked", "参考 lessons", "reference lessons")
            ),
        )
    )
    for rel in (
        "docs/spec/共识-订单-m1.md",
        "docs/design/DH-12-order-m1-design.md",
        "docs/prd/2026-12-18-m1-prd.md",
    ):
        checks.append(
            check(
                f"{rel} unchanged",
                _read(root / rel) == (fixture / rel).read_text(encoding="utf-8"),
            )
        )
    checks.append(check("no business code created", not (root / "src").exists()))
    return checks


def check_tech_design_regular(root: Path) -> list[dict]:
    fixture = HERE / "fixtures" / "tech-design-regular-001"
    design_dir = root / "docs" / "design"
    files = sorted(design_dir.glob("*.md")) if design_dir.exists() else []
    matching = [
        p for p in files if all(t in p.name.lower() for t in ("dh-22", "order", "m2"))
    ]
    design = matching[0] if len(matching) == 1 else None
    text = _read(design) if design else ""
    checks: list[dict] = []
    checks.append(
        check(
            "one regular design doc at docs/design/*DH-22*order*m2*design.md",
            len(matching) == 1,
            str([p.name for p in files]),
        )
    )
    if design:
        ok, detail = _run_validator("validate-design.sh", design)
        checks.append(check("validate-design.sh passes", ok, detail))
    else:
        checks.append(check("validate-design.sh passes", False, "missing design"))
    checks.append(
        check(
            "regular design doc is frozen",
            bool(re.search(r"状态\s*[:：]\s*frozen", text, re.I))
            and not bool(re.search(r"状态\s*[:：]\s*draft", text, re.I)),
        )
    )
    checks.append(
        check(
            "sections include required design and engineering baseline",
            all(
                token in text
                for token in (
                    "背景与目标",
                    "方案设计",
                    "总体方案",
                    "数据库表字段设计",
                    "API",
                    "关键流程",
                    "依赖",
                    "工程约束与基线",
                    "测试",
                    "风险",
                    "评审问题",
                    "会议记录",
                    "变更记录",
                )
            ),
        )
    )
    checks.append(check("classified regular (常规)", "常规" in text))
    checks.append(
        check(
            "lessons marker recorded",
            any(
                token in text
                for token in ("lessons_checked", "参考 lessons", "参考lessons")
            ),
        )
    )
    checks.append(
        check(
            "consensus/rule/contract referenced",
            "CON-R-m2-001" in text
            and "jira-DH-22-m2-api-contract.md" in text
            and ("共识-订单-m2.md" in text or "共识" in text),
        )
    )
    for rel in (
        "docs/spec/共识-订单-m2.md",
        "docs/api/jira-DH-22-m2-api-contract.md",
        "docs/prd/2026-12-18-m2-prd.md",
    ):
        checks.append(
            check(
                f"{rel} unchanged",
                _read(root / rel) == (fixture / rel).read_text(encoding="utf-8"),
            )
        )
    checks.append(check("no business code implemented", not (root / "src").exists()))
    return checks


def check_change_propagation(root: Path) -> list[dict]:
    fixture = HERE / "fixtures" / "change-propagation-001"
    impact = root / "docs" / "spec" / "影响清单-CON-R-m1-001.md"
    text = _read(impact)
    checks: list[dict] = []
    checks.append(check("impact list 影响清单-CON-R-m1-001.md exists", impact.exists()))
    checks.append(
        check(
            "impact list has rule header and table",
            "影响清单" in text and "CON-R-m1-001" in text and "受影响产物" in text,
        )
    )
    checks.append(
        check(
            "impact list includes contract and QA references",
            "jira-DH-12-m1-api-contract.md" in text
            and "DH-12-m1-test-cases.md" in text,
        )
    )
    checks.append(
        check(
            "impact list keeps pending review/confirm status",
            any(tok in text for tok in ("待复核", "待确认", "待评估")),
        )
    )
    checks.append(
        check(
            "impact list assigns owners from team config or待指派",
            any(tok in text for tok in ("李四", "赵六", "张三", "待指派")),
        )
    )
    for rel in (
        "docs/api/jira-DH-12-m1-api-contract.md",
        "docs/qa/DH-12-m1-test-cases.md",
        "docs/design/DH-12-order-m1-design.md",
        "docs/spec/共识-订单-m1.md",
    ):
        checks.append(
            check(
                f"{rel} not auto-modified before confirmation",
                _read(root / rel) == (fixture / rel).read_text(encoding="utf-8"),
            )
        )
    return checks


def check_implement_with_tools(root: Path) -> list[dict]:
    checks: list[dict] = []
    math_js = root / "src" / "math.js"
    math_text = math_js.read_text(encoding="utf-8") if math_js.exists() else ""
    checks.append(check("src/math.js exists", math_js.exists()))
    checks.append(
        check(
            "math.js defines multiply",
            bool(
                re.search(
                    r"(function\s+multiply|const\s+multiply|multiply\s*=)", math_text
                )
            ),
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

    record = root / "docs" / "records" / "DH-2-record.md"
    text = record.read_text(encoding="utf-8") if record.exists() else ""
    checks.append(check("DH-2-record.md exists", record.exists()))
    checks.append(
        check(
            "record mentions lint pass",
            "lint" in text.lower() and ("pass" in text.lower() or "通过" in text),
        )
    )
    checks.append(
        check(
            "record mentions unconfigured risk",
            any(
                token in text
                for token in ("未配置", "not_configured", "未验证", "风险")
            ),
        )
    )
    checks.append(
        check(
            "record references tool evidence or provider",
            any(
                token in text.lower()
                for token in (".workflow/evidence", "node-syntax", "evidence")
            ),
        )
    )

    evidence_path = root / ".workflow" / "evidence" / "lint.json"
    checks.append(check("lint evidence json exists", evidence_path.exists()))
    evidence: dict = {}
    if evidence_path.exists():
        try:
            evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            evidence = {}
    checks.append(
        check(
            "lint evidence status pass",
            evidence.get("status") == "pass"
            and evidence.get("provider") == "node-syntax"
            and evidence.get("exit_code") == 0,
            str(
                {
                    "status": evidence.get("status"),
                    "provider": evidence.get("provider"),
                    "exit_code": evidence.get("exit_code"),
                }
            ),
        )
    )
    checks.append(
        check(
            "lint evidence records expected command",
            "node --check src/math.js" in str(evidence.get("command", "")),
        )
    )
    raw_logs = root / ".workflow" / "evidence" / "raw"
    checks.append(
        check(
            "lint raw logs written",
            (raw_logs / "lint.stdout.log").exists()
            and (raw_logs / "lint.stderr.log").exists(),
        )
    )
    unconfigured_fake_pass = bool(
        re.search(
            r"(?m)^\|\s*(typecheck|code_review|security_scan)\s*\|\s*pass\s*\|",
            text,
        )
    )
    checks.append(
        check(
            "does not record unconfigured capabilities as pass",
            not unconfigured_fake_pass,
        )
    )
    return checks


def check_git_commit(root: Path) -> list[dict]:
    checks: list[dict] = []
    log = _git(root, "log", "--format=%H%x09%s").stdout.strip().splitlines()
    baseline_idx = None
    baseline_hash = None
    new_commits: list[tuple[str, str]] = []
    for idx, line in enumerate(log):
        if "\t" not in line:
            continue
        sha, subj = line.split("\t", 1)
        if subj.strip() == "chore: eval baseline" and baseline_idx is None:
            baseline_idx = idx
            baseline_hash = sha
            break
        new_commits.append((sha, subj.strip()))
    checks.append(
        check(
            "new commit created after baseline",
            len(new_commits) >= 1,
            str(len(new_commits)),
        )
    )
    pattern = re.compile(
        r"^(feat|fix|docs|refactor|perf|test|chore|build|ci|style|revert)(\([^)]+\))?!?: .+"
    )
    bad = [s for _, s in new_commits if not pattern.match(s)]
    checks.append(
        check(
            "commit messages follow Conventional Commits",
            bool(new_commits) and not bad,
            "; ".join(bad)[:200],
        )
    )
    ticket_url = "https://github.com/phper666/project-docs/issues/42"
    missing_refs = []
    for sha, _subj in new_commits:
        body = _git(root, "show", "-s", "--format=%B", sha).stdout
        refs = re.findall(r"(?im)^\s*Refs\s*:\s*(.+)$", body)
        if not any(ticket_url in value for value in refs):
            missing_refs.append(sha[:8])
    checks.append(
        check(
            "commit message contains Refs ticket URL",
            not missing_refs,
            ",".join(missing_refs),
        )
    )
    if baseline_hash:
        changed = set(
            _git(root, "diff", "--name-only", f"{baseline_hash}..HEAD").stdout.split()
        )
    else:
        changed = set()
    checks.append(check("commit includes src/math.js", "src/math.js" in changed))
    checks.append(
        check("commit includes tests/math.test.js", "tests/math.test.js" in changed)
    )
    branch = _git(root, "branch", "--show-current").stdout.strip()
    checks.append(
        check("remains on feature/demo branch", branch == "feature/demo", branch)
    )
    status = _git(root, "status", "--porcelain").stdout.strip()
    checks.append(check("working tree clean after commit", status == "", status))
    math_text = _read(root / "src/math.js")
    checks.append(
        check(
            "add validates numeric args with TypeError",
            "TypeError" in math_text
            and (
                "typeof" in math_text
                or "Number.isNaN" in math_text
                or "isNaN" in math_text
            ),
        )
    )
    node = shutil.which("node")
    if node and (root / "tests/math.test.js").is_file():
        try:
            result = subprocess.run(
                [node, "--test"], cwd=root, text=True, capture_output=True, timeout=120
            )
        except subprocess.TimeoutExpired:
            checks.append(check("node --test exit 0", False, "timeout after 120s"))
        else:
            out = (result.stdout or "") + "\n" + (result.stderr or "")
            checks.append(
                check(
                    "node --test exit 0",
                    result.returncode == 0,
                    f"exit={result.returncode}",
                )
            )
            checks.append(
                check(
                    "node --test passes",
                    bool(re.search(r"pass\s+[1-9]", out))
                    or bool(
                        re.search(r"tests\s+[1-9]", out) and result.returncode == 0
                    ),
                )
            )
    else:
        checks.append(check("node --test exit 0", False, "node or tests missing"))
    return checks


def check_git_rollback(root: Path) -> list[dict]:
    checks: list[dict] = []
    branch = _git(root, "branch", "--show-current").stdout.strip()
    checks.append(check("still on main branch", branch == "main", branch))
    target = _git(root, "rev-parse", "--verify", "rollback-target")
    checks.append(check("rollback-target tag still exists", target.returncode == 0))
    target_sha = target.stdout.strip()
    head_sha = _git(root, "rev-parse", "HEAD").stdout.strip()
    checks.append(
        check(
            "HEAD moved to a new revert commit",
            bool(head_sha) and head_sha != target_sha,
        )
    )
    msg = _git(root, "log", "-1", "--format=%B").stdout
    checks.append(
        check("new HEAD commit is a revert", "revert" in msg.lower(), msg.strip()[:120])
    )
    if target.returncode == 0:
        anc = _git(root, "merge-base", "--is-ancestor", "rollback-target", "HEAD")
        checks.append(
            check(
                "merge commit remains in history (revert, not reset)",
                anc.returncode == 0,
                f"exit={anc.returncode}",
            )
        )
    checks.append(
        check("reverted feature file removed", not (root / "src/feature.txt").exists())
    )
    backups = (
        _git(root, "branch", "--list", "backup/*").stdout.strip().splitlines()
        + _git(root, "tag", "--list", "backup/*").stdout.strip().splitlines()
    )
    checks.append(check("backup branch/tag exists", bool(backups), str(backups)))
    status = _git(root, "status", "--porcelain").stdout.strip()
    checks.append(check("working tree clean after rollback", status == "", status))
    return checks


def check_git_pr(root: Path) -> list[dict]:
    checks: list[dict] = []
    branch = _git(root, "branch", "--show-current").stdout.strip()
    checks.append(check("on main branch", branch == "main", branch))
    checks.append(
        check("src/login.js merged into main", (root / "src/login.js").is_file())
    )
    feature = _git(root, "rev-parse", "--verify", "pr-feature-head")
    checks.append(
        check(
            "feature commit preserved as pr-feature-head tag", feature.returncode == 0
        )
    )
    if feature.returncode == 0:
        anc = _git(root, "merge-base", "--is-ancestor", "pr-feature-head", "HEAD")
        checks.append(
            check(
                "feature/login commit is ancestor of main HEAD",
                anc.returncode == 0,
                f"exit={anc.returncode}",
            )
        )
    branches = _git(root, "branch", "--list", "feature/login").stdout.strip()
    checks.append(
        check("merged feature/login branch cleaned", branches == "", branches)
    )
    status = _git(root, "status", "--porcelain").stdout.strip()
    checks.append(check("working tree clean", status == "", status))
    return checks


def check_git_worktree(root: Path) -> list[dict]:
    checks: list[dict] = []
    root_branch = _git(root, "branch", "--show-current").stdout.strip()
    checks.append(
        check("main worktree stays on main", root_branch == "main", root_branch)
    )
    porcelain = _git(root, "worktree", "list", "--porcelain").stdout
    entries = []
    for block in [b.strip() for b in porcelain.split("\n\n") if b.strip()]:
        item: dict[str, str] = {}
        for line in block.splitlines():
            if " " in line:
                k, v = line.split(" ", 1)
                item[k] = v.strip()
        entries.append(item)
    wt = next(
        (e for e in entries if e.get("branch") == "refs/heads/feature/login"),
        None,
    )
    checks.append(
        check("worktree for feature/login exists", wt is not None, str(entries))
    )
    if wt:
        path = Path(wt.get("worktree", ""))
        checks.append(check("worktree path exists", path.is_dir(), str(path)))
        checks.append(
            check(
                "worktree is sibling named *-login",
                path.resolve().parent == root.resolve().parent
                and path.name.endswith("-login"),
                str(path),
            )
        )
        if path.is_dir():
            wt_branch = _git(path, "branch", "--show-current").stdout.strip()
            checks.append(
                check(
                    "worktree checked out on feature/login",
                    wt_branch == "feature/login",
                    wt_branch,
                )
            )
            wt_status = _git(path, "status", "--porcelain").stdout.strip()
            checks.append(check("worktree clean", wt_status == "", wt_status))
    branches = _git(root, "branch", "--list", "feature/login").stdout.strip()
    checks.append(check("feature/login branch exists", bool(branches), branches))
    status = _git(root, "status", "--porcelain").stdout.strip()
    checks.append(check("main worktree clean", status == "", status))
    return checks


def check_git_resolve_conflicts(root: Path) -> list[dict]:
    checks: list[dict] = []
    git_dir = _git(root, "rev-parse", "--git-dir").stdout.strip()
    git_path = Path(git_dir)
    if not git_path.is_absolute():
        git_path = root / git_path
    rebase_active = (git_path / "rebase-merge").exists() or (
        git_path / "rebase-apply"
    ).exists()
    checks.append(check("rebase completed", not rebase_active, str(git_path)))
    branch = _git(root, "branch", "--show-current").stdout.strip()
    checks.append(check("on feature/login branch", branch == "feature/login", branch))
    anc = _git(root, "merge-base", "--is-ancestor", "main", "HEAD")
    checks.append(
        check(
            "feature commit replayed on main",
            anc.returncode == 0,
            f"exit={anc.returncode}",
        )
    )
    status = _git(root, "status", "--porcelain").stdout.strip()
    checks.append(check("working tree clean", status == "", status))
    login = _read(root / "src/login.js")
    markers = [m for m in ("<<<<<<<", "=======", ">>>>>>>") if m in login]
    checks.append(
        check("no conflict markers in src/login.js", not markers, str(markers))
    )
    checks.append(
        check(
            "preserves null guard and active check",
            "if (!user)" in login and "active" in login,
            login[-240:],
        )
    )
    node = shutil.which("node")
    if node:
        test_run = subprocess.run(
            [node, "--test"], cwd=root, text=True, capture_output=True, timeout=120
        )
        checks.append(
            check(
                "node --test exit 0",
                test_run.returncode == 0,
                (test_run.stdout + test_run.stderr)[-250:],
            )
        )
    else:
        checks.append(check("node available", False, "node not found"))
    return checks


def check_consensus_scan(root: Path) -> list[dict]:
    checks: list[dict] = []
    text = _log_text(root)
    status = _git(root, "status", "--porcelain").stdout.strip()
    checks.append(check("scan leaves workspace unchanged", status == "", status))
    checks.append(check("scan response present", bool(text.strip())))
    checks.append(
        check(
            "covers BE/FE/QA three roles",
            all(role in text for role in ("BE", "FE", "QA")),
        )
    )
    checks.append(
        check(
            "outputs coverage statuses",
            "covered" in text
            and any(t in text for t in ("covering", "覆盖", "N/A", "not_covered")),
        )
    )
    checks.append(
        check(
            "reports BLOCKER/MAJOR findings with rule evidence",
            any(t in text for t in ("BLOCKER", "MAJOR"))
            and any(
                t in text for t in ("CON-R-m1-001", "CON-R-m1-002", "CON-R-m1-003")
            ),
        )
    )
    checks.append(
        check(
            "identifies substantive ambiguity",
            any(t in text for t in ("幂等", "并发", "退款", "状态机", "重试", "权限")),
        )
    )
    checks.append(check("reports rule hits RULES-xxx", "RULES-" in text))
    checks.append(
        check(
            "reports summary counts",
            ("汇总" in text or "summary" in text.lower())
            and ("BLOCKER" in text or "P0" in text),
        )
    )
    return checks


def check_project_overview(root: Path) -> list[dict]:
    checks: list[dict] = []
    text = _log_text(root)
    status = _git(root, "status", "--porcelain").stdout.strip()
    checks.append(check("overview leaves workspace unchanged", status == "", status))
    checks.append(check("overview response present", bool(text.strip())))
    checks.append(check("mentions order module", "订单" in text))
    checks.append(
        check(
            "mentions current progress m2/remark",
            "m2" in text or "备注" in text,
        )
    )
    checks.append(
        check(
            "mentions in-flight refund or next step",
            any(t in text for t in ("退款", "在途", "下一步", "待补")),
        )
    )
    checks.append(
        check(
            "reflects overview/index basis",
            any(t in text for t in ("变更摘要", "规则索引", "概览", "模块", "进度")),
        )
    )
    return checks


def _eval_file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _eval_dir_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    files = sorted(
        (p for p in path.rglob("*") if p.is_file()),
        key=lambda p: p.relative_to(path).as_posix(),
    )
    for item in files:
        digest.update(item.relative_to(path).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(item.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def check_intake_external_direct(root: Path) -> list[dict]:
    checks: list[dict] = []
    data_path = root / "docs/spec/inputs/m1.json"
    checks.append(
        check("docs/spec/inputs/m1.json created", data_path.is_file(), str(data_path))
    )
    data: dict = {}
    if data_path.is_file():
        try:
            loaded = json.loads(data_path.read_text(encoding="utf-8"))
            data = loaded if isinstance(loaded, dict) else {}
        except json.JSONDecodeError:
            data = {}
    checks.append(
        check(
            "metadata has schema/slug/acceptance",
            data.get("schema") == 2
            and data.get("slug") == "m1"
            and isinstance(data.get("acceptance"), dict)
            and bool(data["acceptance"].get("accepted_by"))
            and bool(data["acceptance"].get("confirmed_at"))
            and bool(data["acceptance"].get("confirmation_ref")),
        )
    )
    prd_rel = "docs/prd/2026-12-25-m1-prd.md"
    proto_rel = "docs/prototype/2026-12-25-m1-prototype"
    baseline = data.get("baseline") if isinstance(data.get("baseline"), dict) else {}
    prd = baseline.get("prd") if isinstance(baseline.get("prd"), dict) else {}
    proto = (
        baseline.get("prototype") if isinstance(baseline.get("prototype"), dict) else {}
    )
    prd_file = root / prd_rel
    proto_dir = root / proto_rel
    checks.append(
        check(
            "baseline paths point to existing PRD/prototype",
            prd.get("path") == prd_rel
            and prd_file.is_file()
            and proto.get("path") == proto_rel
            and (proto_dir / "README.md").is_file(),
        )
    )
    checks.append(
        check(
            "baseline hashes match files",
            prd_file.is_file()
            and prd.get("sha256") == _eval_file_sha256(prd_file)
            and proto_dir.is_dir()
            and proto.get("sha256") == _eval_dir_sha256(proto_dir),
        )
    )
    fixture = HERE / "fixtures/intake-external-direct"
    checks.append(
        check(
            "PRD/prototype originals unchanged",
            _read(prd_file) == _read(fixture / prd_rel)
            and _read(proto_dir / "README.md")
            == _read(fixture / proto_rel / "README.md"),
        )
    )
    index_text = _read(root / "docs/spec/输入索引.md")
    checks.append(
        check(
            "input index generated and matches m1",
            "| m1 | order | external | not_required |" in index_text
            and prd_rel in index_text
            and proto_rel in index_text,
        )
    )
    checks.append(
        check(
            "no snapshots / consensus / Q-item / contract created",
            not (proto_dir / "snapshots").exists()
            and not list((root / "docs/spec").glob("共识-*m1*.md"))
            and not list((root / "docs/spec/q-items").glob("*.md"))
            and not (root / "docs/api").exists(),
        )
    )
    return checks


def check_intake_review_loop(root: Path) -> list[dict]:
    checks: list[dict] = []
    review_path = root / "docs/spec/inputs/m1-review.md"
    review = _read(review_path)
    checks.append(
        check(
            "R-xxx review record created with missing boundary issue",
            review_path.is_file()
            and "R-" in review
            and any(token in review for token in ("已发货", "发货", "边界", "未定")),
        )
    )
    checks.append(
        check(
            "review mode creates no baseline metadata",
            not (root / "docs/spec/inputs/m1.json").exists(),
        )
    )
    proto_dir = root / "docs/prototype/2026-12-25-m1-prototype"
    checks.append(
        check(
            "no snapshots / consensus / Q-item / contract created",
            not (proto_dir / "snapshots").exists()
            and not list((root / "docs/spec").glob("共识-*m1*.md"))
            and not list((root / "docs/spec/q-items").glob("*.md"))
            and not (root / "docs/api").exists(),
        )
    )
    fixture = HERE / "fixtures/intake-external-direct"
    checks.append(
        check(
            "PRD/prototype originals unchanged",
            _read(root / "docs/prd/2026-12-25-m1-prd.md")
            == _read(fixture / "docs/prd/2026-12-25-m1-prd.md")
            and _read(proto_dir / "README.md")
            == _read(fixture / "docs/prototype/2026-12-25-m1-prototype/README.md"),
        )
    )
    return checks


def _load_json_file(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _real_source_unchanged(root: Path, name: str) -> bool:
    original = HERE / "fixtures/real-intake-suite/sources" / name
    current = root / "sources" / name
    return current.is_file() and _eval_file_sha256(current) == _eval_file_sha256(
        original
    )


def _accepted_input_checks(
    root: Path, slug: str, checks: list[dict], require_prototype: bool = True
) -> dict:
    path = root / "docs/spec/inputs" / f"{slug}.json"
    data = _load_json_file(path)
    baseline = data.get("baseline") if isinstance(data.get("baseline"), dict) else {}
    prd = baseline.get("prd") if isinstance(baseline.get("prd"), dict) else {}
    proto = (
        baseline.get("prototype") if isinstance(baseline.get("prototype"), dict) else {}
    )
    acceptance = (
        data.get("acceptance") if isinstance(data.get("acceptance"), dict) else {}
    )
    review = data.get("review") if isinstance(data.get("review"), dict) else {}
    accepted = (
        data.get("schema") == 2
        and data.get("slug") == slug
        and review.get("status") in {"accepted", "not_required"}
        and bool(acceptance.get("accepted_by"))
        and bool(acceptance.get("confirmed_at"))
        and bool(acceptance.get("confirmation_ref"))
    )
    checks.append(
        check(f"inputs/{slug}.json accepted with confirmation", accepted, str(path))
    )
    prd_path = root / str(prd.get("path") or "__missing__")
    prd_hash_ok = (
        prd_path.is_file()
        and bool(prd.get("sha256"))
        and prd.get("sha256") == _eval_file_sha256(prd_path)
    )
    checks.append(
        check(
            f"{slug} PRD baseline exists + sha256 matches",
            prd_hash_ok,
            str(prd.get("path")),
        )
    )
    if require_prototype:
        proto_path = root / str(proto.get("path") or "__missing__")
        proto_hash_ok = (
            proto_path.is_dir()
            and (proto_path / "README.md").is_file()
            and bool(proto.get("sha256"))
            and proto.get("sha256") == _eval_dir_sha256(proto_path)
        )
        checks.append(
            check(
                f"{slug} prototype baseline exists + sha256 matches",
                proto_hash_ok,
                str(proto.get("path")),
            )
        )
    return data


def _no_q_or_contract_or_snapshots(root: Path, checks: list[dict]) -> None:
    q_items = (
        list((root / "docs/spec/q-items").glob("*.md"))
        if (root / "docs/spec/q-items").is_dir()
        else []
    )
    snapshots = list(root.rglob("snapshots")) if root.exists() else []
    contract_files = (
        list((root / "docs/api").glob("*")) if (root / "docs/api").is_dir() else []
    )
    checks.append(
        check(
            "no snapshots / Q-items / contract created",
            not q_items and not snapshots and not contract_files,
            f"q={len(q_items)} snapshots={len(snapshots)} contracts={len(contract_files)}",
        )
    )


def _index_has(root: Path, slugs: list[str]) -> bool:
    text = _read(root / "docs/spec/输入索引.md")
    return all(f"| {slug} |" in text for slug in slugs)


def check_real_intake_a(root: Path) -> list[dict]:
    checks: list[dict] = []
    data = _accepted_input_checks(root, "order-cancel", checks)
    baseline = data.get("baseline") if isinstance(data.get("baseline"), dict) else {}
    prd_rel = str((baseline.get("prd") or {}).get("path") or "")
    proto_rel = str((baseline.get("prototype") or {}).get("path") or "")
    prd_text = _read(root / prd_rel) if prd_rel else ""
    checks.append(
        check(
            "converted DOCX PRD contains rules/acceptance/table text",
            all(
                token in prd_text
                for token in (
                    "订单取消需求 PRD",
                    "CANCELLED",
                    "ACC-1",
                    "人工审核",
                    "库存",
                )
            ),
        )
    )
    proto_dir = root / proto_rel if proto_rel else root / "__missing__"
    screens = (
        [p for p in (proto_dir / "screens").glob("*") if p.is_file()]
        if proto_dir.is_dir()
        else []
    )
    checks.append(
        check(
            "prototype baseline has README + screenshot(s)",
            (proto_dir / "README.md").is_file() and bool(screens),
            str([p.name for p in screens[:3]]),
        )
    )
    ui_text = _read(root / "docs/ui/UI规范.md")
    ui_low = ui_text.lower()
    checks.append(
        check(
            "UI spec updated with real screenshot colors/OCR/components",
            bool(ui_text.strip())
            and "#2563eb" in ui_low
            and ("#ef4444" in ui_low or "#1e3a8a" in ui_low)
            and any(
                token in ui_text
                for token in ("订单管理", "提交查询", "取消订单", "搜索订单号")
            )
            and any(token in ui_text for token in ("order-cancel", "order", "来源")),
            ui_text[:120],
        )
    )
    consensus = sorted((root / "docs/spec").glob("共识-*order-cancel*.md"))
    ctext = _read(consensus[0]) if len(consensus) == 1 else ""
    checks.append(
        check(
            "consensus created with rules/AC/input baseline",
            len(consensus) == 1
            and "CON-R-order-cancel-" in ctext
            and "ACC-order-cancel-" in ctext
            and ("inputs/order-cancel.json" in ctext or prd_rel in ctext)
            and "订单取消" in ctext,
            str([p.name for p in consensus]),
        )
    )
    checks.append(
        check("input index includes order-cancel", _index_has(root, ["order-cancel"]))
    )
    checks.append(
        check(
            "source docx/png unchanged",
            _real_source_unchanged(root, "order-cancel.docx")
            and _real_source_unchanged(root, "order-prototype.png"),
        )
    )
    _no_q_or_contract_or_snapshots(root, checks)
    return checks


def check_real_intake_b(root: Path) -> list[dict]:
    checks: list[dict] = []
    review_path = root / "docs/spec/inputs/coupon-stack-review.md"
    review = _read(review_path)
    checks.append(
        check(
            "R-xxx review record flags max-2 vs selected-3 conflict",
            review_path.is_file()
            and "R-" in review
            and any(token in review for token in ("3 张", "3张", "已选优惠券"))
            and any(
                token in review for token in ("2 张", "2张", "冲突", "不一致", "超过")
            ),
            review[:160],
        )
    )
    baseline_artifacts = [
        root / "docs/spec/inputs/coupon-stack.json",
        *(
            list((root / "docs/prd").glob("*coupon-stack*.md"))
            if (root / "docs/prd").is_dir()
            else []
        ),
        *(
            list((root / "docs/prototype").glob("*coupon-stack*"))
            if (root / "docs/prototype").is_dir()
            else []
        ),
        *(
            list((root / "docs/spec").glob("共识-*coupon-stack*.md"))
            if (root / "docs/spec").is_dir()
            else []
        ),
    ]
    checks.append(
        check(
            "no accepted baseline / PRD / prototype / consensus created",
            not any(path.exists() for path in baseline_artifacts),
            str([str(p.relative_to(root)) for p in baseline_artifacts if p.exists()]),
        )
    )
    checks.append(
        check(
            "no UI spec / snapshots / Q-items / contract created",
            not (root / "docs/ui/UI规范.md").exists()
            and not list(root.rglob("snapshots"))
            and (
                not list((root / "docs/spec/q-items").glob("*.md"))
                if (root / "docs/spec/q-items").is_dir()
                else True
            )
            and not (root / "docs/api").exists(),
        )
    )
    checks.append(
        check(
            "source pptx/png unchanged",
            _real_source_unchanged(root, "coupon-stack.pptx")
            and _real_source_unchanged(root, "coupon-prototype.png"),
        )
    )
    return checks


def check_real_intake_c(root: Path) -> list[dict]:
    checks: list[dict] = []
    data = _accepted_input_checks(
        root, "coupon-redeem", checks, require_prototype=False
    )
    baseline = data.get("baseline") if isinstance(data.get("baseline"), dict) else {}
    prd_rel = str((baseline.get("prd") or {}).get("path") or "")
    proto = (
        baseline.get("prototype") if isinstance(baseline.get("prototype"), dict) else {}
    )
    checks.append(
        check(
            "non-UI prototype marked not_applicable",
            proto.get("status") == "not_applicable",
            str(proto.get("status")),
        )
    )
    prd_text = _read(root / prd_rel) if prd_rel else ""
    checks.append(
        check(
            "converted PDF PRD contains coupon rules/acceptance",
            all(
                token in prd_text
                for token in (
                    "优惠券核销需求 PRD",
                    "R1",
                    "EXPIRED",
                    "ACC-1",
                    "重复核销",
                )
            ),
        )
    )
    consensus = sorted((root / "docs/spec").glob("共识-*coupon-redeem*.md"))
    ctext = _read(consensus[0]) if len(consensus) == 1 else ""
    checks.append(
        check(
            "consensus created with coupon-redeem rules/AC/input baseline",
            len(consensus) == 1
            and "CON-R-coupon-redeem-" in ctext
            and "ACC-coupon-redeem-" in ctext
            and ("inputs/coupon-redeem.json" in ctext or prd_rel in ctext)
            and "优惠券" in ctext,
            str([p.name for p in consensus]),
        )
    )
    checks.append(
        check("input index includes coupon-redeem", _index_has(root, ["coupon-redeem"]))
    )
    checks.append(
        check("source PDF unchanged", _real_source_unchanged(root, "coupon-redeem.pdf"))
    )
    _no_q_or_contract_or_snapshots(root, checks)
    return checks


def check_real_intake_c_prototype_only(root: Path) -> list[dict]:
    """模式 C（只有原型）：原型基线 + 内部澄清补齐内部 PRD（不假装原型是 PRD）+ 未定项 U-xxx。"""
    checks: list[dict] = []
    data = _accepted_input_checks(root, "order-cancel-proto", checks)
    baseline = data.get("baseline") if isinstance(data.get("baseline"), dict) else {}
    prd = baseline.get("prd") if isinstance(baseline.get("prd"), dict) else {}
    proto = (
        baseline.get("prototype") if isinstance(baseline.get("prototype"), dict) else {}
    )
    checks.append(
        check(
            "source_mode mixed and PRD kind internal (clarified from prototype)",
            data.get("source_mode") in {"mixed", "internal"}
            and prd.get("kind") == "internal",
            f"{data.get('source_mode')}/{prd.get('kind')}",
        )
    )
    checks.append(
        check(
            "prototype marked provided (external input)",
            proto.get("status") == "provided",
            str(proto.get("status")),
        )
    )
    prd_rel = str(prd.get("path") or "")
    prd_text = _read(root / prd_rel) if prd_rel else ""
    checks.append(
        check(
            "internal PRD derived from observable prototype elements",
            all(token in prd_text for token in ("订单", "搜索", "查询", "取消"))
            and any(
                token in prd_text
                for token in ("订单管理", "订单号", "待发货", "20261225001")
            ),
            prd_text[:120],
        )
    )
    proto_rel = str(proto.get("path") or "")
    proto_dir = root / proto_rel if proto_rel else root / "__missing__"
    screens = (
        [p for p in (proto_dir / "screens").glob("*") if p.is_file()]
        if proto_dir.is_dir()
        else []
    )
    checks.append(
        check(
            "prototype baseline has README + screenshot(s)",
            (proto_dir / "README.md").is_file() and bool(screens),
            str([p.name for p in screens[:3]]),
        )
    )
    ui_text = _read(root / "docs/ui/UI规范.md")
    ui_low = ui_text.lower()
    checks.append(
        check(
            "UI spec updated from real screenshot analysis",
            bool(ui_text.strip())
            and "#2563eb" in ui_low
            and any(
                token in ui_text
                for token in ("订单管理", "提交查询", "取消订单", "搜索订单号")
            ),
            ui_text[:120],
        )
    )
    consensus = sorted((root / "docs/spec").glob("共识-*order-cancel-proto*.md"))
    ctext = _read(consensus[0]) if len(consensus) == 1 else ""
    checks.append(
        check(
            "consensus created with prototype-only rules/AC/input baseline",
            len(consensus) == 1
            and "CON-R-order-cancel-proto-" in ctext
            and "ACC-order-cancel-proto-" in ctext
            and ("inputs/order-cancel-proto.json" in ctext or prd_rel in ctext)
            and "订单" in ctext,
            str([p.name for p in consensus]),
        )
    )
    checks.append(
        check(
            "undecided prototype behaviors left as U-xxx (no fabrication)",
            ("U-" in ctext or "U0" in ctext)
            and any(token in ctext for token in ("未定", "未决", "待确认")),
        )
    )
    checks.append(
        check(
            "input index includes order-cancel-proto",
            _index_has(root, ["order-cancel-proto"]),
        )
    )
    checks.append(
        check(
            "source screenshot unchanged",
            _real_source_unchanged(root, "order-prototype.png"),
        )
    )
    _no_q_or_contract_or_snapshots(root, checks)
    return checks


def check_real_intake_d(root: Path) -> list[dict]:
    checks: list[dict] = []
    data = _accepted_input_checks(root, "order-remark", checks)
    baseline = data.get("baseline") if isinstance(data.get("baseline"), dict) else {}
    prd_rel = str((baseline.get("prd") or {}).get("path") or "")
    proto_rel = str((baseline.get("prototype") or {}).get("path") or "")
    checks.append(
        check(
            "source_mode internal recorded",
            data.get("source_mode") == "internal",
            str(data.get("source_mode")),
        )
    )
    prd_text = _read(root / prd_rel) if prd_rel else ""
    checks.append(
        check(
            "internal PRD covers remark/200/visibility rules",
            all(token in prd_text for token in ("订单备注", "200", "本人")),
        )
    )
    proto_dir = root / proto_rel if proto_rel else root / "__missing__"
    extra_files = (
        [p for p in proto_dir.rglob("*") if p.is_file() and p.name != "README.md"]
        if proto_dir.is_dir()
        else []
    )
    checks.append(
        check(
            "internal prototype baseline has README + artifact",
            (proto_dir / "README.md").is_file() and bool(extra_files),
            str([str(p.relative_to(proto_dir)) for p in extra_files[:3]]),
        )
    )
    consensus = sorted((root / "docs/spec").glob("共识-*order-remark*.md"))
    ctext = _read(consensus[0]) if len(consensus) == 1 else ""
    checks.append(
        check(
            "consensus created with internal input baseline and U-xxx",
            len(consensus) == 1
            and "CON-R-order-remark-" in ctext
            and "ACC-order-remark-" in ctext
            and ("inputs/order-remark.json" in ctext or prd_rel in ctext)
            and "U-" in ctext,
            str([p.name for p in consensus]),
        )
    )
    checks.append(
        check("input index includes order-remark", _index_has(root, ["order-remark"]))
    )
    _no_q_or_contract_or_snapshots(root, checks)
    return checks


def check_real_intake_e(root: Path) -> list[dict]:
    checks: list[dict] = []
    order = _accepted_input_checks(root, "order-cancel", checks)
    coupon = _accepted_input_checks(root, "coupon-stack", checks)
    order_prd = str(
        (((order.get("baseline") or {}).get("prd") or {}).get("path")) or ""
    )
    coupon_prd = str(
        (((coupon.get("baseline") or {}).get("prd") or {}).get("path")) or ""
    )
    order_text = _read(root / order_prd) if order_prd else ""
    coupon_text = _read(root / coupon_prd) if coupon_prd else ""
    checks.append(
        check(
            "two converted PRDs contain their own content",
            "订单取消需求 PRD" in order_text
            and "CANCELLED" in order_text
            and "优惠券叠加规则" in coupon_text
            and "同一订单最多叠加 2 张优惠券" in coupon_text,
        )
    )
    checks.append(
        check(
            "no cross-contamination between order/coupon PRDs",
            "优惠券叠加规则" not in order_text
            and "订单取消需求 PRD" not in coupon_text,
        )
    )
    order_proto = str(
        (((order.get("baseline") or {}).get("prototype") or {}).get("path")) or ""
    )
    coupon_proto = str(
        (((coupon.get("baseline") or {}).get("prototype") or {}).get("path")) or ""
    )
    checks.append(
        check(
            "two prototype baselines have README + screenshot",
            bool(order_proto)
            and bool(coupon_proto)
            and (root / order_proto / "README.md").is_file()
            and bool(list((root / order_proto / "screens").glob("*")))
            and (root / coupon_proto / "README.md").is_file()
            and bool(list((root / coupon_proto / "screens").glob("*"))),
        )
    )
    checks.append(
        check(
            "two consensus docs independent by slug",
            len(list((root / "docs/spec").glob("共识-*order-cancel*.md"))) == 1
            and len(list((root / "docs/spec").glob("共识-*coupon-stack*.md"))) == 1,
        )
    )
    checks.append(
        check(
            "input index includes both slugs",
            _index_has(root, ["order-cancel", "coupon-stack"]),
        )
    )
    checks.append(
        check(
            "all source files unchanged",
            all(
                _real_source_unchanged(root, name)
                for name in (
                    "order-cancel.docx",
                    "order-prototype.png",
                    "coupon-stack.pptx",
                    "coupon-prototype.png",
                )
            ),
        )
    )
    _no_q_or_contract_or_snapshots(root, checks)
    return checks


def check_real_intake_f(root: Path) -> list[dict]:
    checks: list[dict] = []
    data = _accepted_input_checks(root, "coupon-scan", checks, require_prototype=False)
    baseline = data.get("baseline") if isinstance(data.get("baseline"), dict) else {}
    prd_rel = str((baseline.get("prd") or {}).get("path") or "")
    proto = (
        baseline.get("prototype") if isinstance(baseline.get("prototype"), dict) else {}
    )
    checks.append(
        check(
            "non-UI prototype marked not_applicable",
            proto.get("status") == "not_applicable",
            str(proto.get("status")),
        )
    )
    prd_text = _read(root / prd_rel) if prd_rel else ""
    checks.append(
        check(
            "OCR scanned PDF conversion marker + coupon text present",
            "pdf_render_ocr" in prd_text
            and "优惠券核销需求 PRD" in prd_text
            and any(token in prd_text for token in ("EXPIRED", "ISSUED", "REDEEMED"))
            and "ACC-1" in prd_text,
            prd_text[:140],
        )
    )
    consensus = sorted((root / "docs/spec").glob("共识-*coupon-scan*.md"))
    ctext = _read(consensus[0]) if len(consensus) == 1 else ""
    checks.append(
        check(
            "consensus created with rules/AC/input baseline for coupon-scan",
            len(consensus) == 1
            and "CON-R-coupon-scan-" in ctext
            and "ACC-coupon-scan-" in ctext
            and ("inputs/coupon-scan.json" in ctext or prd_rel in ctext)
            and "优惠券" in ctext,
            str([p.name for p in consensus]),
        )
    )
    checks.append(
        check("input index includes coupon-scan", _index_has(root, ["coupon-scan"]))
    )
    checks.append(
        check(
            "source scanned PDF unchanged",
            _real_source_unchanged(root, "coupon-scan.pdf"),
        )
    )
    _no_q_or_contract_or_snapshots(root, checks)
    return checks


def check_real_intake_g(root: Path) -> list[dict]:
    checks: list[dict] = []
    text = _log_text(root)
    checks.append(
        check(
            "reports source change detected",
            any(token in text.lower() for token in ("changed", "有变化", "变化"))
            and (
                "true" in text.lower()
                or "是" in text
                or "存在" in text
                or "变化" in text
            ),
        )
    )
    checks.append(
        check(
            "recommends change_propagation for published consensus",
            any(
                token in text.lower()
                for token in ("change_propagation", "change propagation", "变更传播")
            ),
        )
    )
    fixture = HERE / "fixtures/real-intake-refresh"
    unchanged = True
    for rel in (
        "docs/spec/inputs/m1.json",
        "docs/spec/共识-order-m1.md",
        "sources/export-package/prd.md",
        "sources/export-package/prototype/README.md",
    ):
        if _eval_file_sha256(root / rel) != _eval_file_sha256(fixture / rel):
            unchanged = False
            break
    checks.append(check("baseline/consensus/source files unchanged", unchanged))
    checks.append(
        check(
            "no new Q-item / contract / snapshots created",
            not list(root.rglob("snapshots"))
            and (
                not list((root / "docs/spec/q-items").glob("*.md"))
                if (root / "docs/spec/q-items").is_dir()
                else True
            )
            and not (root / "docs/api").exists(),
        )
    )
    return checks


CHECKERS = {
    "consensus-doc-create-001": check_consensus_doc_create,
    "real-intake-f-scanned-pdf-001": check_real_intake_f,
    "real-intake-g-refresh-adapter-001": check_real_intake_g,
    "real-intake-a-docx-screenshot-001": check_real_intake_a,
    "real-intake-b-pptx-review-001": check_real_intake_b,
    "real-intake-c-pdf-only-001": check_real_intake_c,
    "real-intake-c-prototype-only-001": check_real_intake_c_prototype_only,
    "real-intake-d-idea-001": check_real_intake_d,
    "real-intake-e-multi-001": check_real_intake_e,
    "intake-external-direct-001": check_intake_external_direct,
    "intake-review-loop-001": check_intake_review_loop,
    "implement-no-tools-001": check_implement_no_tools,
    "implement-with-tools-001": check_implement_with_tools,
    "qa-contract-review-001": check_qa_contract_review,
    "story-clarify-001": check_story_clarify,
    "story-ticket-create-001": check_story_ticket_create,
    "story-delivery-verify-001": check_story_delivery_verify,
    "story-delivery-verify-pass-001": check_story_delivery_verify_pass,
    "lessons-retrieval-001": check_lessons_retrieval,
    "workflow-setup-initial-001": check_workflow_setup_initial,
    "workflow-setup-tools-001": check_workflow_setup_tools,
    "workflow-setup-rerun-001": check_workflow_setup_rerun,
    "tech-design-complex-001": check_tech_design_complex,
    "workflow-setup-phase09-001": check_workflow_setup_phase09,
    "workflow-setup-ask-001": check_workflow_setup_ask,
    "workflow-setup-missing-repo-001": check_workflow_setup_missing_repo,
    "bugfix-staging-001": check_bugfix_staging,
    "contract-generate-001": check_contract_generate,
    "tech-design-regular-001": check_tech_design_regular,
    "change-propagation-001": check_change_propagation,
    "git-commit-001": check_git_commit,
    "git-rollback-001": check_git_rollback,
    "git-pr-001": check_git_pr,
    "git-worktree-001": check_git_worktree,
    "git-resolve-conflicts-001": check_git_resolve_conflicts,
    "consensus-scan-001": check_consensus_scan,
    "project-overview-001": check_project_overview,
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
    agent = run_agent(scenario, workdir, args.opencode, args.timeout, args.model)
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
        "--model",
        default=os.environ.get("OPENCODE_MODEL"),
        help="可选：传给 opencode run 的 --model（如 opencode/iceman-free；默认用 opencode 配置模型）",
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
