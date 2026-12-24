#!/usr/bin/env python3
"""D3 确定性校验器（非 LLM）：consensus / contract / design / record / change / scope。

CLI 约定：成功 exit 0 + JSON summary；失败 exit !=0 + JSON violations。
由 scripts/validate/validate-*.sh 包装调用。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SENSITIVE_KEYWORDS = (
    "权限",
    "鉴权",
    "凭据",
    "租户",
    "pii",
    "幂等",
    "事务",
    "审计",
    "隔离",
    "安全",
)


def violation(code: str, message: str, location: str = "") -> dict:
    return {"code": code, "message": message, "location": location}


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def section(text: str, number: int) -> str:
    match = re.search(rf"(?ms)^##\s+{number}\.\s*[^\n]*\n(.*?)(?=^##\s+\d+\.|\Z)", text)
    return match.group(1) if match else ""


def validate_consensus(path: Path) -> list[dict]:
    text = read(path)
    if not text:
        return [violation("FILE_NOT_FOUND", "文件不存在或为空", str(path))]
    out: list[dict] = []
    headings = [int(n) for n in re.findall(r"(?m)^##\s+(\d+)\.", text)]
    if headings != list(range(1, 16)):
        out.append(
            violation(
                "CONSENSUS_SECTIONS",
                f"共识文档需要完整 1..15 节，实际为 {headings}",
                "章节结构",
            )
        )
    meta = re.search(r"(?m)^>\s*版本：\s*v(\d+\.\d+)", text)
    if not meta:
        out.append(
            violation(
                "CONSENSUS_VERSION", "缺少 `> 版本：vX.Y` 元信息", "§1 文档元信息"
            )
        )
    status = re.search(r"(?m)^>.*?状态：\s*(\S+)", text)
    if not status or status.group(1) not in ("草稿", "已发布", "评审中", "已冻结"):
        out.append(
            violation(
                "CONSENSUS_STATUS",
                "缺少合法状态（草稿/已发布/评审中/已冻结）",
                "§1 文档元信息",
            )
        )
    sec8 = section(text, 8)
    rule_rows = re.findall(r"(?m)^\|\s*`?(CON-R-[^|\s`]+)`?\s*\|", sec8)
    if not rule_rows:
        out.append(
            violation(
                "CONSENSUS_RULES",
                "§8 业务规则清单未登记规则编号（CON-R-<需求标识>-<序号>）",
                "§8 业务规则清单",
            )
        )
    seen: set[str] = set()
    for rid in rule_rows:
        if not re.fullmatch(r"CON-R-[A-Za-z0-9][A-Za-z0-9_-]*-\d{3}", rid):
            out.append(
                violation(
                    "CONSENSUS_RULE_FORMAT",
                    f"规则编号格式不合法: {rid}（应为 CON-R-<需求标识>-<三位序号>）",
                    "§8 业务规则清单",
                )
            )
        if rid in seen:
            out.append(
                violation(
                    "CONSENSUS_RULE_DUPLICATE",
                    f"规则编号重复: {rid}",
                    "§8 业务规则清单",
                )
            )
        seen.add(rid)

    ac_rows = re.findall(r"(?m)^\|\s*`?(ACC-[^|\s`]+)`?\s*\|", sec8)
    if not ac_rows:
        out.append(
            violation(
                "CONSENSUS_ACCEPTANCE",
                "§8 未登记验收标准编号（ACC-<需求标识>-<两位/三位序号>）",
                "§8 验收标准（AC）",
            )
        )
    seen_ac: set[str] = set()
    for aid in ac_rows:
        if not re.fullmatch(r"ACC-[A-Za-z0-9][A-Za-z0-9_-]*-\d{2,3}", aid):
            out.append(
                violation(
                    "CONSENSUS_AC_FORMAT",
                    f"验收标准编号格式不合法: {aid}（应为 ACC-<需求标识>-<两位/三位序号>，如 ACC-m1-01）",
                    "§8 验收标准（AC）",
                )
            )
        if aid in seen_ac:
            out.append(
                violation(
                    "CONSENSUS_AC_DUPLICATE",
                    f"验收标准编号重复: {aid}",
                    "§8 验收标准（AC）",
                )
            )
        seen_ac.add(aid)
    return out


def md_sections(text: str) -> list[str]:
    return [m.strip() for m in re.findall(r"(?m)^##\s+(.+?)\s*$", text)]


def contract_kind(text: str, out: list[dict]) -> str:
    match = re.search(
        r"(?m)^\s*[-*]?\s*(?:接口形态|接口类型|interfaceKind|interface_kind)\s*[:：]\s*`?([A-Za-z0-9_-]+)",
        text,
        re.IGNORECASE,
    )
    if not match:
        return "http"
    kind = match.group(1).lower()
    if kind not in ("http", "library", "cli"):
        out.append(
            violation(
                "CONTRACT_KIND",
                f"接口形态不合法: {kind}（应为 http / library / cli）",
                "§契约信息",
            )
        )
        return "http"
    return kind


def parse_openapi_ops(yaml_text: str) -> set[tuple[str, str]]:
    ops: set[tuple[str, str]] = set()
    in_paths = False
    current_path: str | None = None
    path_indent = 0
    method_indent: int | None = None
    for line in yaml_text.splitlines():
        if re.match(r"^paths:\s*$", line):
            in_paths = True
            current_path = None
            path_indent = 0
            method_indent = None
            continue
        if (
            in_paths
            and line
            and not line[0].isspace()
            and not line.lstrip().startswith("#")
        ):
            break
        if not in_paths:
            continue
        path_match = re.match(r"^(\s+)(/[^:]+):\s*$", line)
        if path_match:
            current_path = path_match.group(2).strip("'\"")
            path_indent = len(path_match.group(1))
            method_indent = None
            continue
        if current_path is None or not line.strip() or line.lstrip().startswith("#"):
            continue
        method_match = re.match(
            r"^(\s+)(get|post|put|patch|delete|head|options):\s*", line
        )
        if method_match:
            indent = len(method_match.group(1))
            if method_indent is None:
                method_indent = indent
            if indent > path_indent and indent == method_indent:
                ops.add((method_match.group(2).upper(), current_path))
    return ops


def validate_contract(md_path: Path, yaml_path: Path | None) -> list[dict]:
    md = read(md_path)
    out: list[dict] = []
    if not md:
        out.append(
            violation("FILE_NOT_FOUND", "契约 Markdown 不存在或为空", str(md_path))
        )
        return out

    kind = contract_kind(md, out)
    yaml = read(yaml_path) if yaml_path else ""
    if kind == "http" and not yaml:
        out.append(
            violation(
                "FILE_NOT_FOUND",
                "OpenAPI YAML 不存在或为空（HTTP 契约必需；library/cli 可省略）",
                str(yaml_path or ""),
            )
        )

    sections = md_sections(md)
    required_sections = [
        "契约信息",
        "需求与共识追踪",
        "范围与非目标",
        "业务流程与状态",
        "接口清单",
        "Schema 与枚举",
        "接口详情",
        "联调与测试场景",
        "开放问题",
        "协调事项",
        "完成记录",
        "决策与踩坑",
        "变更记录",
        "自检记录",
    ]
    for req in required_sections:
        if not any(req in s for s in sections):
            out.append(
                violation(
                    "CONTRACT_SECTION",
                    f"缺少固定骨架章节: {req}",
                    "契约顶级章节",
                )
            )
    status_match = re.search(r"(?m)^\s*[-*]?\s*(?:契约)?状态\s*[:：]\s*(\S+)", md)
    status = status_match.group(1) if status_match else ""
    if status not in ("草案", "待评审", "已冻结"):
        out.append(
            violation(
                "CONTRACT_STATUS",
                "契约信息缺少合法状态（草案/待评审/已冻结）",
                "§契约信息",
            )
        )

    md_interface_section = ""
    for m in re.finditer(
        r"(?ms)^##\s+(?:\d+\.\s*)?接口清单\s*\n(.*?)(?=^##\s+|\Z)", md
    ):
        md_interface_section = m.group(1)
        break
    md_paths: list[str] = []
    md_ops: set[tuple[str, str]] = set()
    md_identifiers: list[str] = []
    for line in md_interface_section.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4:
            continue
        if not re.fullmatch(r"\d+", cells[0]):
            continue
        row_status = cells[1]
        if kind == "http":
            method, path = cells[2], cells[3].strip("` ")
            if method.upper() not in {
                "GET",
                "POST",
                "PUT",
                "PATCH",
                "DELETE",
                "HEAD",
                "OPTIONS",
            }:
                out.append(
                    violation(
                        "CONTRACT_METHOD",
                        f"接口清单方法不合法: {method}",
                        f"接口清单第 {cells[0]} 行",
                    )
                )
            if not path.startswith("/"):
                out.append(
                    violation(
                        "CONTRACT_PATH",
                        f"接口清单路径必须以 / 开头: {path}",
                        f"接口清单第 {cells[0]} 行",
                    )
                )
            md_paths.append(path)
            md_ops.add((method.upper(), path))
        else:
            identifier = cells[2].strip("` ")
            entry = cells[3].strip("` ")
            if not identifier or re.search(r"\s", identifier):
                out.append(
                    violation(
                        "CONTRACT_IDENTIFIER",
                        f"接口清单接口标识不合法: {identifier or '(空)'}",
                        f"接口清单第 {cells[0]} 行",
                    )
                )
            if not entry:
                out.append(
                    violation(
                        "CONTRACT_ENTRY",
                        f"接口清单入口/导出不能为空（第 {cells[0]} 行）",
                        f"接口清单第 {cells[0]} 行",
                    )
                )
            md_identifiers.append(identifier)
        if status == "已冻结" and row_status != "已冻结":
            out.append(
                violation(
                    "CONTRACT_FROZEN_ROW",
                    f"契约已冻结，但接口清单第 {cells[0]} 行状态为 {row_status}",
                    "接口清单",
                )
            )
    if kind == "http" and not md_paths:
        out.append(
            violation(
                "CONTRACT_INTERFACE_LIST", "接口清单未解析到任何接口行", "接口清单"
            )
        )
    if kind != "http" and not md_identifiers:
        out.append(
            violation(
                "CONTRACT_INTERFACE_LIST", "接口清单未解析到任何接口行", "接口清单"
            )
        )

    if kind == "http" and yaml:
        if not re.search(r"(?m)^openapi:\s*['\"]?3(?:\.\d+)?", yaml):
            out.append(
                violation(
                    "OPENAPI_VERSION",
                    "OpenAPI yaml 缺少顶层 `openapi: 3.x` 声明",
                    str(yaml_path),
                )
            )
        info_match = re.search(r"(?ms)^info:\s*(.*?)(?=^[A-Za-z_][\w-]*:|\Z)", yaml)
        info_block = info_match.group(1) if info_match else ""
        if not info_match or "title" not in info_block or "version" not in info_block:
            out.append(
                violation(
                    "OPENAPI_INFO",
                    "OpenAPI yaml 缺少 info.title / info.version",
                    str(yaml_path),
                )
            )
        yaml_paths: list[str] = []
        in_paths = False
        for line in yaml.splitlines():
            if re.match(r"^paths:\s*$", line):
                in_paths = True
                continue
            if in_paths:
                if line and not line[0].isspace() and not line.lstrip().startswith("#"):
                    break
                m = re.match(r"^\s+(/[^:]+):\s*$", line)
                if m:
                    yaml_paths.append(m.group(1).strip("'\""))
        if not yaml_paths:
            out.append(
                violation(
                    "CONTRACT_OPENAPI_PATHS",
                    "OpenAPI paths 为空或无法解析",
                    str(yaml_path),
                )
            )
        missing_in_yaml = sorted(set(md_paths) - set(yaml_paths))
        missing_in_md = sorted(set(yaml_paths) - set(md_paths))
        if missing_in_yaml:
            out.append(
                violation(
                    "CONS_02_MD_ONLY",
                    f"CONS-02 不一致：Markdown 接口清单有但 OpenAPI paths 缺少: {missing_in_yaml}",
                    "接口清单 vs OpenAPI paths",
                )
            )
        if missing_in_md:
            out.append(
                violation(
                    "CONS_02_YAML_ONLY",
                    f"CONS-02 不一致：OpenAPI paths 有但 Markdown 接口清单缺少: {missing_in_md}",
                    "接口清单 vs OpenAPI paths",
                )
            )
        if not missing_in_yaml and not missing_in_md:
            yaml_ops = parse_openapi_ops(yaml)
            only_md = sorted(md_ops - yaml_ops)
            only_yaml = sorted(yaml_ops - md_ops)
            if only_md or only_yaml:
                out.append(
                    violation(
                        "CONS_02_METHOD_MISMATCH",
                        f"CONS-02 方法/路径不一致：仅 Markdown={only_md}；仅 OpenAPI={only_yaml}",
                        "接口清单 vs OpenAPI operations",
                    )
                )
    for placeholder in ("{模块名称}", "{YYYY-MM-DD}", "{ISSUE_KEY}", "{ISSUE_URL}"):
        if placeholder in md:
            out.append(
                violation(
                    "CONTRACT_PLACEHOLDER",
                    f"最终契约仍含模板占位符: {placeholder}",
                    "契约正文",
                )
            )
    return out


def validate_design(path: Path) -> list[dict]:
    text = read(path)
    if not text:
        return [violation("FILE_NOT_FOUND", "文件不存在或为空", str(path))]
    out: list[dict] = []
    if not path.name.endswith("-design.md"):
        out.append(
            violation(
                "DESIGN_FILENAME",
                "技术方案文件名应以 -design.md 结尾（<id>-<module>-{prd_slug}-design.md）",
                str(path.name),
            )
        )
    headings = re.findall(r"(?m)^#{2,3}\s+(.+?)\s*$", text)
    if any("评审信息" in heading for heading in headings) and any(
        "方案设计" in heading for heading in headings
    ):
        required_groups = [
            ("评审信息", {"评审信息"}),
            ("背景与目标", {"背景与目标"}),
            ("总体方案与流程图", {"总体方案"}),
            ("数据库表字段设计", {"数据库表字段设计", "表字段设计"}),
            ("API 接口与数据结构", {"API 接口与数据结构", "接口与数据结构"}),
            ("关键流程与边界", {"关键流程与边界"}),
            ("依赖服务与上下游", {"依赖服务与上下游", "依赖服务"}),
            ("权限、安全、兼容性", {"权限、安全、兼容性", "权限、安全"}),
            ("回滚方案", {"回滚方案"}),
            ("工程约束与基线", {"工程约束与基线", "工程约束"}),
            ("备选方案与取舍", {"备选方案与取舍", "备选方案"}),
            ("测试与验收重点", {"测试与验收", "测试与验收重点"}),
            ("风险与未决问题", {"风险与未决问题"}),
            ("评审问题与行动项", {"评审问题与行动项", "评审问题"}),
            ("会议记录", {"会议记录"}),
        ]
    else:
        required_groups = [
            ("背景与范围（或 背景与目标）", {"背景与范围", "背景与目标"}),
            (
                "架构决策（或 方案设计/备选方案与取舍）",
                {"架构决策", "方案设计", "备选方案与取舍"},
            ),
            ("模块划分（或 方案设计/总体方案）", {"模块划分", "方案设计", "总体方案"}),
            (
                "关键机制（或 关键流程与边界）",
                {"关键机制", "关键流程与边界", "方案设计"},
            ),
            (
                "工程基线（或 工程约束与基线/工程约束）",
                {"工程基线", "工程约束与基线", "工程约束"},
            ),
            (
                "风险与对策（或 风险与未决问题）",
                {"风险与对策", "风险与未决问题", "风险与"},
            ),
        ]
    for label, aliases in required_groups:
        if not any(alias in heading for heading in headings for alias in aliases):
            out.append(
                violation("DESIGN_SECTION", f"缺少必需章节: {label}", "章节结构")
            )
    status_match = re.search(
        r"(?m)^\s*>?\s*[-*]?\s*(?:文档)?状态\s*[:：]\s*([A-Za-z_]+)", text
    )
    status = status_match.group(1).lower() if status_match else ""
    if status not in ("draft", "frozen"):
        out.append(
            violation("DESIGN_STATUS", "缺少合法状态（draft / frozen）", "文档状态")
        )
    if status == "frozen" and not any(
        token in text
        for token in (
            "评审记录",
            "评审机制",
            "评审方式",
            "会议记录",
            "self-check",
            "团队决定不开会",
        )
    ):
        out.append(
            violation(
                "DESIGN_REVIEW_RECORD",
                "frozen 方案缺少评审记录/评审机制留痕",
                "评审记录",
            )
        )
    if not any(token in text for token in ("lessons_checked", "参考 lessons")):
        out.append(
            violation(
                "DESIGN_LESSONS",
                "缺少方案前 lessons 检索记录（lessons_checked 或 参考 lessons）",
                "背景与范围/架构决策/风险与对策",
            )
        )
    return out


def validate_record(path: Path) -> list[dict]:
    text = read(path)
    if not text:
        return [violation("FILE_NOT_FOUND", "文件不存在或为空", str(path))]
    out: list[dict] = []
    if not re.search(r"(?m)^#{2,3}\s*实现记录", text):
        out.append(violation("RECORD_IMPL_SECTION", "缺少「实现记录」章节", "记录结构"))
    if not re.search(r"(?m)^#{2,3}\s*核验记录", text):
        out.append(
            violation("RECORD_VERIFY_SECTION", "缺少「核验记录」章节", "记录结构")
        )
    if "判级" not in text or not any(
        token in text for token in ("常规", "复杂", "安全敏感")
    ):
        out.append(
            violation("RECORD_LEVEL", "缺少判级结论（常规/复杂/安全敏感）", "实现记录")
        )
    if not any(token in text for token in ("测试", "验证", "test")):
        out.append(violation("RECORD_TESTS", "缺少测试/验证记录", "实现记录"))
    if not any(token in text for token in ("PASS", "pass", "通过", "exit 0", "exit=0")):
        out.append(
            violation(
                "RECORD_RESULT", "缺少测试/核验结果（PASS/通过/exit 0）", "核验记录"
            )
        )
    if not any(
        token in text
        for token in ("not_configured", "not_run", "未配置", "未运行", "工具检查")
    ):
        out.append(
            violation(
                "RECORD_TOOLS",
                "缺少工具检查状态记录（not_configured/not_run/未配置/未运行）",
                "实现记录/核验记录",
            )
        )
    if not any(token in text for token in ("未验证风险", "风险")):
        out.append(violation("RECORD_RISK", "缺少未验证风险说明", "记录"))
    if not any(token in text for token in ("lessons_checked", "参考 lessons")):
        out.append(
            violation(
                "RECORD_LESSONS",
                "缺少 lessons 检索记录（lessons_checked 或 参考 lessons）",
                "实现记录",
            )
        )
    return out


def validate_change(path: Path) -> list[dict]:
    text = read(path)
    if not text:
        return [violation("FILE_NOT_FOUND", "文件不存在或为空", str(path))]
    out: list[dict] = []
    lines = text.splitlines()
    is_l1 = any("| 日期 |" in line and "规则#" in line for line in lines)
    if is_l1:
        rows = [
            line for line in lines if re.match(r"^\|\s*\d{4}-\d{2}-\d{2}\s*\|", line)
        ]
        if not rows:
            out.append(
                violation(
                    "CHANGE_L1_ROWS",
                    "L1 变更摘要索引未包含 `日期 | 模块 | 规则# | 一句话 | 详情` 数据行",
                    "L1 索引表",
                )
            )
        for row in rows:
            cells = [c.strip() for c in row.strip().strip("|").split("|")]
            if len(cells) < 5:
                out.append(
                    violation(
                        "CHANGE_L1_COLUMNS", f"L1 索引行列数不足: {row}", "L1 索引表"
                    )
                )
                continue
            if not re.search(r"CON-R", cells[2]):
                out.append(
                    violation(
                        "CHANGE_L1_RULE",
                        f"L1 索引行缺少规则编号: {row}",
                        "L1 索引表",
                    )
                )
            if not cells[4]:
                out.append(
                    violation(
                        "CHANGE_L1_DETAIL", f"L1 索引行缺少详情指针: {row}", "L1 索引表"
                    )
                )
        return out

    if not re.search(r"(?m)^#\s+.*变更日志", text):
        out.append(
            violation(
                "CHANGE_TITLE",
                "变更摘要缺少标题（# 业务规范变更日志…）",
                "文档标题",
            )
        )
    versions = re.findall(r"(?m)^##\s+(\d{4}-\d{2}-\d{2})\s+v(\d+\.\d+)\b", text)
    if not versions:
        out.append(
            violation(
                "CHANGE_VERSION",
                "L2 变更摘要缺少版本行（## YYYY-MM-DD vX.Y）",
                "模块变更摘要",
            )
        )
    bullets = [line for line in lines if re.match(r"^\s*-\s+", line)]
    if not bullets:
        out.append(
            violation("CHANGE_ENTRIES", "变更摘要缺少规则变更条目", "模块变更摘要")
        )
    for bullet in bullets:
        if not re.search(r"CON-R", bullet):
            out.append(
                violation(
                    "CHANGE_RULE_ID",
                    f"变更条目未以规则编号驱动: {bullet.strip()[:80]}",
                    "模块变更摘要",
                )
            )
    return out


def validate_scope(path: Path) -> list[dict]:
    if not path.is_file():
        return [violation("FILE_NOT_FOUND", "事件文件不存在", str(path))]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [violation("SCOPE_JSON", f"JSON 解析失败: {exc}", str(path))]
    out: list[dict] = []
    if not isinstance(data, dict):
        return [violation("SCOPE_OBJECT", "事件必须是 JSON object", str(path))]
    if data.get("event") not in ("scope_shrink", "scope_reduction"):
        out.append(
            violation(
                "SCOPE_EVENT",
                "event 必须为 scope_shrink 或 scope_reduction",
                "event",
            )
        )
    changes = data.get("changes")
    if not isinstance(changes, list) or not changes:
        out.append(violation("SCOPE_CHANGES", "changes 必须为非空数组", "changes"))
        changes = []
    affected = data.get("affected")
    if not isinstance(affected, dict):
        out.append(violation("SCOPE_AFFECTED", "affected 必须为对象", "affected"))
        affected = {}
    for key in ("interfaces", "schemas", "error_scenarios", "tests"):
        if not isinstance(affected.get(key), list):
            out.append(
                violation(
                    "SCOPE_AFFECTED_FIELD",
                    f"affected.{key} 必须为数组",
                    f"affected.{key}",
                )
            )
    for key in ("risks", "reverse_evidence"):
        value = data.get(key)
        if not isinstance(value, list) or not value:
            out.append(violation("SCOPE_REQUIRED", f"{key} 必须为非空数组", key))
    if not isinstance(data.get("followup"), str) or not data.get("followup").strip():
        out.append(violation("SCOPE_FOLLOWUP", "followup 必须为非空字符串", "followup"))
    sensitive = bool(data.get("sensitive"))
    haystack = " ".join(str(x).lower() for x in changes + (data.get("risks") or []))
    if any(keyword in haystack for keyword in SENSITIVE_KEYWORDS):
        sensitive = True
    if sensitive and data.get("confirmed") is not True:
        out.append(
            violation(
                "SCOPE_CONFIRM",
                "涉及权限/凭据/租户隔离/PII/幂等/事务等敏感范围收缩，必须 confirmed=true",
                "confirmed",
            )
        )
    return out


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(
            json.dumps(
                {
                    "ok": False,
                    "validator": "unknown",
                    "violations": [violation("USAGE", "缺少 validator 名称", "cli")],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2
    kind = argv[1]
    args = argv[2:]
    try:
        if kind == "consensus":
            if len(args) != 1:
                raise ValueError("validate-consensus.sh <file>")
            files = [args[0]]
            violations = validate_consensus(Path(args[0]))
        elif kind == "contract":
            if len(args) not in (1, 2):
                raise ValueError("validate-contract.sh <md> [openapi.yaml]")
            files = args[:]
            violations = validate_contract(
                Path(args[0]), Path(args[1]) if len(args) == 2 else None
            )
        elif kind == "design":
            if len(args) != 1:
                raise ValueError("validate-design.sh <file>")
            files = [args[0]]
            violations = validate_design(Path(args[0]))
        elif kind == "record":
            if len(args) != 1:
                raise ValueError("validate-record.sh <file>")
            files = [args[0]]
            violations = validate_record(Path(args[0]))
        elif kind == "change":
            if len(args) != 1:
                raise ValueError("validate-change.sh <file>")
            files = [args[0]]
            violations = validate_change(Path(args[0]))
        elif kind == "scope":
            if len(args) != 1:
                raise ValueError("validate-scope.sh <event.json>")
            files = [args[0]]
            violations = validate_scope(Path(args[0]))
        else:
            raise ValueError(f"unknown validator: {kind}")
    except ValueError as exc:
        print(
            json.dumps(
                {
                    "ok": False,
                    "validator": kind,
                    "files": args,
                    "violations": [violation("USAGE", str(exc), "cli")],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2
    payload = {
        "ok": not violations,
        "validator": kind,
        "files": files,
        "violations": violations,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if not violations else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
