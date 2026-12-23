#!/usr/bin/env python3
"""T0 文档一致性检查（D4，非 LLM）。

检查项：
- V0-1 skill 清单：仓库 SKILL.md 目录 = README 技能表 = install.sh SKILLS 列表
- V0-2 适配器清单：adapters/*.md = adapters/README.md = README = skill description
- V0-3 共识章节口径：模板 15 节 = README/落地/角色手册/Skill 规格口径
- V0-4 平台 manifest = 平台支持表 = install 路径映射
- V0-5 文档相对链接存在、无 TODO/FIXME、无过期适配器描述

用法：python3 scripts/validate-docs-consistency.py [--root <repo>]
退出码：0 通过；1 有 violations；JSON 报告输出到 stdout。
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from urllib.parse import unquote

REPO_ROOT = Path(__file__).resolve().parents[1]

ADAPTER_LABELS = {
    "feishu-task": ("lark-task", "飞书任务"),
    "github": ("github", "GitHub Issues"),
    "jira": ("jira", "Jira"),
    "linear": ("linear", "Linear"),
    "openproject": ("openproject", "OpenProject"),
    "tapd": ("tapd", "TAPD"),
}


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def frontmatter_description(text: str) -> str:
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not match:
        return ""
    for line in match.group(1).splitlines():
        if line.startswith("description:"):
            return line.split(":", 1)[1].strip()
    return ""


def parse_manifest(path: Path) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in read_text(path).splitlines():
        if not line or line.startswith((" ", "\t", "#", "-")):
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip().strip('"').strip("'")
    return fields


def run_checks(root: Path) -> dict:
    checks: list[dict] = []

    def add(check_id: str, name: str, violations: list[str]) -> None:
        checks.append(
            {
                "id": check_id,
                "name": name,
                "pass": not violations,
                "violations": violations,
            }
        )

    install_text = read_text(root / "install.sh")
    install_norm = install_text.replace("$HOME", "~")
    readme_text = read_text(root / "README.md")

    # V0-1 skill 清单一致
    v0_1: list[str] = []
    actual_skills = sorted(p.parent.name for p in root.glob("core/skills/phper666-*/SKILL.md"))
    m = re.search(r"(?m)^SKILLS=\(([^)]*)\)", install_text, re.S)
    install_skills = sorted(m.group(1).split()) if m else []
    section = re.search(r"(?ms)^##\s*包含的 Skills\s*$(.*?)(?=^##\s)", readme_text)
    readme_skills = (
        sorted(re.findall(r"(?m)^\|\s*`(phper666-[a-z0-9-]+)`\s*\|", section.group(1)))
        if section
        else []
    )
    if not actual_skills:
        v0_1.append("未找到 core/skills/phper666-*/SKILL.md")
    if actual_skills != install_skills:
        v0_1.append(
            f"install.sh SKILLS 与仓库 skill 不一致: missing={sorted(set(actual_skills) - set(install_skills))} extra={sorted(set(install_skills) - set(actual_skills))}"
        )
    if actual_skills != readme_skills:
        v0_1.append(
            f"README 技能表与仓库 skill 不一致: missing={sorted(set(actual_skills) - set(readme_skills))} extra={sorted(set(readme_skills) - set(actual_skills))}"
        )
    add("V0-1", "skill 清单一致（仓库=README=install.sh）", v0_1)

    # V0-2 适配器清单一致
    v0_2: list[str] = []
    adapter_dir = root / "core/skills/phper666-teamflow-story-to-contract" / "adapters"
    adapter_files = sorted(
        p.stem
        for p in adapter_dir.glob("*.md")
        if p.name not in ("README.md", "interface.md", "pr-tool.md", "setup.md")
    )
    expected_adapters = sorted(ADAPTER_LABELS)
    if adapter_files != expected_adapters:
        v0_2.append(
            f"adapters/*.md 与预期 6 载体不一致: actual={adapter_files} expected={expected_adapters}"
        )
    adapter_readme = read_text(adapter_dir / "README.md")
    table_files = {
        Path(name).stem
        for name in re.findall(
            r"(?m)^\|\s*[^|]+\|\s*`([a-z0-9-]+\.md)`\s*\|", adapter_readme
        )
    }
    if table_files != set(adapter_files):
        v0_2.append(
            f"adapters/README.md 表格与适配器文件不一致: missing={sorted(set(adapter_files) - table_files)} extra={sorted(table_files - set(adapter_files))}"
        )
    story_text = read_text(root / "core/skills/phper666-teamflow-story-to-contract" / "SKILL.md")
    story_desc = frontmatter_description(story_text)
    desc_enumerates_platforms = all(
        label in story_desc for _, label in ADAPTER_LABELS.values()
    )
    desc_points_to_adapter = "adapters/carrier" in story_desc or "PM 载体" in story_desc
    if not desc_enumerates_platforms and not desc_points_to_adapter:
        v0_2.append(
            "story-to-contract description 既未枚举适配器平台，也未指向 adapters/carrier"
        )
    for stem in expected_adapters:
        platform_id, label = ADAPTER_LABELS[stem]
        if stem not in adapter_readme:
            v0_2.append(f"adapters/README.md 缺少 {stem}.md")
        if label not in readme_text:
            v0_2.append(f"README 缺少适配器平台描述: {label}")
        if label not in adapter_readme:
            v0_2.append(f"adapters/README.md 缺少平台显示名: {label}")
    if "当前适配：Jira、TAPD。" in story_desc:
        v0_2.append("story-to-contract description 仍含过期适配器描述（Jira、TAPD）")
    add("V0-2", "适配器清单一致（6 载体=README=skill description）", v0_2)

    # V0-3 共识章节口径一致
    v0_3: list[str] = []
    template_text = read_text(
        root / "core/skills/phper666-teamflow-consensus-doc" / "references" / "模板-共识文档.md"
    )
    section_nums = re.findall(r"(?m)^##\s+(\d+)\.", template_text)
    if len(section_nums) != 15 or section_nums != [str(i) for i in range(1, 16)]:
        v0_3.append(
            f"共识模板章节应为 1..15，实际 count={len(section_nums)} nums={section_nums}"
        )
    if "15 节骨架" not in readme_text:
        v0_3.append("README 未声明「15 节骨架」")
    stale_docs = [
        root / "README.md",
        root / "docs/团队AI研发工作流-落地启动文档.md",
        root / "docs/团队AI研发工作流-角色使用手册.md",
        root / "docs/团队AI研发工作流-Skill规格文档.md",
        root / "docs/快速上手.md",
        root / "docs/团队AI研发工作流-配置说明.md",
    ]
    for path in stale_docs:
        text = read_text(path)
        if re.search(r"14\s*节", text):
            v0_3.append(f"{path.relative_to(root)} 仍出现过期口径「14 节」")
    add("V0-3", "共识章节口径一致（15 节）", v0_3)

    # V0-4 平台 manifest = 支持表 = install 映射
    v0_4: list[str] = []
    manifest_paths = sorted(root.glob("platforms/*/manifest.yml"))
    manifests: dict[str, dict[str, str]] = {}
    for path in manifest_paths:
        data = parse_manifest(path)
        pid = data.get("platform", "")
        if not pid:
            v0_4.append(f"{path.relative_to(root)} 缺少 platform 字段")
            continue
        manifests[pid] = data
        for field in (
            "display_name",
            "support_tier",
            "instructions_file",
            "skills_dir",
            "canonical_instructions",
            "install_mode",
        ):
            if not data.get(field):
                v0_4.append(f"{path.relative_to(root)} 缺少字段 {field}")
        manifest_driven = (
            "manifest_field skills_dir" in install_text
            and "manifest_field instructions_file" in install_text
        )
        if not manifest_driven:
            for path_field in ("skills_dir", "canonical_instructions"):
                value = data.get(path_field, "")
                if value and value not in install_norm:
                    v0_4.append(
                        f"{path.relative_to(root)} 的 {path_field}={value} 未出现在 install.sh 映射中"
                    )
        elif not data.get("skills_dir"):
            v0_4.append(f"{path.relative_to(root)} 缺少 skills_dir")
    if not manifests:
        v0_4.append("platforms/*/manifest.yml 为空")
    support_text = read_text(root / "docs/platform-support.md")
    support_ids = set(re.findall(r"(?m)^\|\s*`([a-z0-9-]+)`\s*\|", support_text))
    if set(manifests) != support_ids:
        v0_4.append(
            f"platforms manifest 与 docs/platform-support.md 不一致: manifests={sorted(manifests)} support={sorted(support_ids)}"
        )
    add("V0-4", "平台 manifest = 支持表 = install 映射", v0_4)

    # V0-5 链接/占位符/过期适配器描述
    v0_5: list[str] = []
    markdown_files = [root / "README.md"] + sorted((root / "docs").glob("*.md"))
    for path in markdown_files:
        text = read_text(path)
        for match in re.finditer(r"(?<!!)\[[^\]]*\]\(([^)]+)\)", text):
            raw = match.group(1).strip()
            if not raw or raw.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = raw.split("#", 1)[0].strip().strip("<>")
            if not target or "{" in target or "<" in target:
                continue
            decoded = unquote(target)
            candidate = (
                root / decoded[1:] if decoded.startswith("/") else path.parent / decoded
            )
            if not candidate.exists():
                v0_5.append(f"{path.relative_to(root)} 相对链接不存在: {raw}")
        if re.search(r"\b(TODO|FIXME)\b", text):
            v0_5.append(f"{path.relative_to(root)} 含未声明占位符 TODO/FIXME")
    if "当前适配：Jira、TAPD。" in story_desc:
        v0_5.append("story-to-contract description 仍含过期适配器描述")
    add("V0-5", "文档链接/占位符/过期描述检查", v0_5)

    violations = [
        f"{check['id']}: {item}" for check in checks for item in check["violations"]
    ]
    return {
        "ok": not violations,
        "root": str(root),
        "checks": checks,
        "violations": violations,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(REPO_ROOT))
    args = parser.parse_args(argv)
    result = run_checks(Path(args.root).resolve())
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
