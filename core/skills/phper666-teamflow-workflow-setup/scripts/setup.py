#!/usr/bin/env python3
"""workflow-setup 确定性脚手架（stdlib only）。

负责接入流程中不需要用户决策的确定性部分：
- 创建目录 docs/spec docs/api docs/qa docs/quality；
- seed 代码质量基线（缺失时从 core/templates 渲染并写 provenance，不覆盖已有文件）；
- 写入/检查项目 AGENTS.md 的 team-workflow 标记段（保留已有内容，不覆盖已有标记）；
- 模板漂移检查（委托 template_sync.py：check / update 由独立命令完成）。

不负责：团队配置取值（载体/角色/模式）、规则索引内容、外部 PM 操作、Phase 0.9 代码仓路径选择。

用法：
  python3 setup.py plan --repo <project> [--templates-dir <dir>]
  python3 setup.py apply --repo <project> --confirm [--templates-dir <dir>]
  python3 setup.py verify --repo <project> [--strict] [--templates-dir <dir>]

输出 JSON；退出码：0 通过；1 校验/执行错误；2 用法/环境错误。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# 与 template_sync.py 同目录；直接执行脚本时 sys.path[0] 即 scripts 目录
from template_sync import (  # noqa: E402
    DEFAULT_TEMPLATES_DIR,
    load_templates,
    render_copy,
    scan_repo,
)

REQUIRED_DIRS = (
    "docs/spec",
    "docs/spec/inputs",
    "docs/api",
    "docs/qa",
    "docs/quality",
    "docs/prd",
    "docs/prototype",
    "docs/ui",
)
QUALITY_SEEDS = (
    ("code-quality-standard", "docs/quality/代码质量标准.md"),
    ("code-quality-checklist", "docs/quality/代码审查清单.md"),
)
AGENTS_SECTION = """<!-- team-workflow:begin -->
## AI 研发工作流（已接入）

- 流程定义见全局 AGENTS.md `team-workflow` 段；未加载 → 跑 phper666-teamflow-workflow-setup 或按 README 加载
- 文档地图：docs/spec/（共识/规则索引/团队配置/tools.json/变更摘要）、docs/spec/inputs/<slug>.json（输入元数据）、docs/spec/输入索引.md（由 inputs 生成）、docs/api/（契约）、docs/qa/、docs/quality/、docs/design/、docs/prd/、docs/prototype/、docs/ui/、docs/lessons/
- 载体：Q-items 见 docs/spec/团队配置.md；工具配置见 docs/spec/tools.json（未配置/未验证风险会记录）
- 设计与评审（Design-first）：所有产品需求必产共识/契约/QA/Design Review 四件套；新需求使用 `phper666-teamflow-tech-design/references/design-review-template.md`（含流程图/数据库表字段设计/API 接口与数据结构/依赖服务与上下游）；评审通过/frozen 后再冻结契约；开发前 Design Review 文档与契约均须 frozen；外部接口固定可 Contract-first
- 项目专属：<只写跨人一致的稳定约定/红线与布局（mode/docs_root）；禁止写本机路径或「本机无代码仓/某角色暂未接入」等单机或易变状态，接入状态用 layout_setup.py status 查>
<!-- team-workflow:end -->"""


def agents_status(text: str) -> str:
    begin = text.count("<!-- team-workflow:begin")
    end = text.count("<!-- team-workflow:end")
    if (
        begin == 1
        and end == 1
        and text.find("<!-- team-workflow:begin") < text.find("<!-- team-workflow:end")
    ):
        return "present"
    if begin == 0 and end == 0:
        if "## AI 研发工作流" in text or "team-workflow" in text:
            return "manual_unmarked"
        return "append"
    return "malformed"


def build_plan(repo: Path, templates_dir: Path) -> dict:
    repo = repo.resolve()
    templates = load_templates(templates_dir)
    agents_path = repo / "AGENTS.md"
    agents_text = (
        agents_path.read_text(encoding="utf-8") if agents_path.is_file() else ""
    )
    status = agents_status(agents_text) if agents_path.is_file() else "create"
    dirs_missing = [rel for rel in REQUIRED_DIRS if not (repo / rel).is_dir()]
    seed_actions: list[dict] = []
    for template_id, rel in QUALITY_SEEDS:
        target = repo / rel
        source = templates.get(template_id)
        if target.exists():
            seed_actions.append(
                {"op": "keep_existing", "path": rel, "template_id": template_id}
            )
        elif source and source["exists"]:
            seed_actions.append(
                {"op": "create_template", "path": rel, "template_id": template_id}
            )
        else:
            seed_actions.append(
                {"op": "missing_template", "path": rel, "template_id": template_id}
            )
    manual_steps: list[str] = []
    if not (repo / "docs/spec/团队配置.md").is_file():
        manual_steps.append("docs/spec/团队配置.md（载体/角色/模式需按用户回答填写）")
    if not (repo / "docs/spec/规则索引.md").is_file():
        manual_steps.append("docs/spec/规则索引.md（Phase 3 创建）")
    onboarded = status == "present" or (repo / "docs/spec/团队配置.md").is_file()
    return {
        "repo": str(repo),
        "templates_dir": str(templates_dir),
        "onboarded": onboarded,
        "actions": {
            "mkdir": dirs_missing,
            "seeds": seed_actions,
            "agents": status,
        },
        "manual_steps": manual_steps,
        "warnings": [],
    }


def cmd_plan(args: argparse.Namespace) -> int:
    repo = Path(args.repo)
    templates_dir = Path(args.templates_dir)
    plan = build_plan(repo, templates_dir)
    payload = {"ok": True, "applied": False, "plan": plan}
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def cmd_apply(args: argparse.Namespace) -> int:
    repo = Path(args.repo)
    templates_dir = Path(args.templates_dir)
    plan = build_plan(repo, templates_dir)
    if not args.confirm:
        print(
            json.dumps(
                {
                    "ok": True,
                    "applied": False,
                    "changed": False,
                    "plan": plan,
                    "message": "dry-run; pass --confirm to write",
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    repo.mkdir(parents=True, exist_ok=True)
    operations: list[dict] = []
    warnings: list[str] = []
    errors: list[str] = []
    for rel in plan["actions"]["mkdir"]:
        (repo / rel).mkdir(parents=True, exist_ok=True)
        operations.append({"op": "mkdir", "path": rel})
    for seed in plan["actions"]["seeds"]:
        if seed["op"] == "create_template":
            try:
                text = render_copy(seed["template_id"], templates_dir)
            except FileNotFoundError as exc:
                errors.append(str(exc))
                continue
            target = repo / seed["path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
            operations.append(
                {
                    "op": "create_template",
                    "path": seed["path"],
                    "template_id": seed["template_id"],
                }
            )
        elif seed["op"] == "missing_template":
            errors.append(f"template missing: {seed['template_id']}")
    status = plan["actions"]["agents"]
    agents_path = repo / "AGENTS.md"
    if status == "create":
        agents_path.write_text("# 项目\n\n" + AGENTS_SECTION + "\n", encoding="utf-8")
        operations.append({"op": "create_agents", "path": "AGENTS.md"})
    elif status == "append":
        existing = agents_path.read_text(encoding="utf-8")
        suffix = "" if not existing or existing.endswith("\n") else "\n"
        agents_path.write_text(
            existing + suffix + "\n" + AGENTS_SECTION + "\n", encoding="utf-8"
        )
        operations.append({"op": "append_agents", "path": "AGENTS.md"})
    elif status == "present":
        operations.append({"op": "keep_agents", "path": "AGENTS.md"})
    elif status == "manual_unmarked":
        warnings.append(
            "AGENTS.md has workflow text without markers; manual migration required"
        )
        operations.append({"op": "skip_agents_unmarked", "path": "AGENTS.md"})
    else:
        warnings.append(
            "AGENTS.md team-workflow markers malformed; manual repair required"
        )
        operations.append({"op": "skip_agents_malformed", "path": "AGENTS.md"})
    payload = {
        "ok": not errors,
        "applied": True,
        "changed": bool(
            operations and any(op["op"] not in {"keep_agents"} for op in operations)
        ),
        "operations": operations,
        "warnings": warnings,
        "errors": errors,
        "plan": plan,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


def build_verify(repo: Path, templates_dir: Path, strict: bool) -> dict:
    repo = repo.resolve()
    errors: list[str] = []
    warnings: list[str] = []
    missing_dirs = [rel for rel in REQUIRED_DIRS if not (repo / rel).is_dir()]
    if missing_dirs:
        errors.append(f"missing directories: {', '.join(missing_dirs)}")
    missing_seeds: list[str] = []
    for _template_id, rel in QUALITY_SEEDS:
        if not (repo / rel).is_file():
            missing_seeds.append(rel)
    if missing_seeds:
        errors.append(f"missing quality baseline files: {', '.join(missing_seeds)}")
    agents_path = repo / "AGENTS.md"
    if not agents_path.is_file():
        errors.append("missing AGENTS.md")
        agents_state = "missing"
    else:
        text = agents_path.read_text(encoding="utf-8")
        agents_state = agents_status(text)
        if agents_state != "present":
            errors.append(
                f"AGENTS.md team-workflow markers not present/valid ({agents_state})"
            )
    for rel in ("docs/spec/团队配置.md", "docs/spec/规则索引.md"):
        if not (repo / rel).is_file():
            warnings.append(f"not created yet: {rel}")
    entries = scan_repo(repo, templates_dir)
    for entry in entries:
        if entry["status"] != "up_to_date":
            msg = f"template drift: {entry['path']} ({entry['status']})"
            if entry["status"] == "unmanaged":
                msg += "；旧副本可用 template_sync.py adopt --repo . --confirm 迁入受管"
            if entry["status"] in {"outdated", "outdated_customized", "missing_source"}:
                if strict:
                    errors.append(msg)
                else:
                    warnings.append(msg)
            else:
                warnings.append(msg)
    return {
        "ok": not errors,
        "repo": str(repo),
        "templates_dir": str(templates_dir),
        "checks": {
            "missing_dirs": missing_dirs,
            "missing_quality_files": missing_seeds,
            "agents": agents_state,
            "template_status": {e["path"]: e["status"] for e in entries},
        },
        "errors": errors,
        "warnings": warnings,
    }


def cmd_verify(args: argparse.Namespace) -> int:
    payload = build_verify(Path(args.repo), Path(args.templates_dir), args.strict)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["ok"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--templates-dir",
        default=str(DEFAULT_TEMPLATES_DIR),
        help="模板源目录（默认 core/templates）",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_plan = sub.add_parser("plan", help="只读检查并输出将执行的确定性操作")
    p_plan.add_argument("--repo", default=".", help="项目根目录")
    p_plan.add_argument("--templates-dir", default=argparse.SUPPRESS)
    p_plan.set_defaults(func=cmd_plan)

    p_apply = sub.add_parser("apply", help="幂等执行确定性脚手架操作")
    p_apply.add_argument("--repo", default=".", help="项目根目录")
    p_apply.add_argument(
        "--confirm", action="store_true", help="实际写入；否则仅 dry-run"
    )
    p_apply.set_defaults(func=cmd_apply)

    p_verify = sub.add_parser("verify", help="校验确定性接入产物与模板漂移")
    p_verify.add_argument("--repo", default=".", help="项目根目录")
    p_verify.add_argument(
        "--strict", action="store_true", help="把模板 outdated 漂移视为错误"
    )
    p_verify.set_defaults(func=cmd_verify)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
