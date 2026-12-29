#!/usr/bin/env python3
"""全平台 ticket 身份归一化（canonical_ref / short_id / url）。

约定：
- canonical_ref：平台真实定位引用（GitHub owner/repo#N、Jira PROJ-N、Linear TEAM-N…）
- short_id：用于分支名/文件名/产物 ID（安全字符 [A-Za-z0-9][A-Za-z0-9._-]*）
- url：尽量提供可点击链接；commit/PR 的 Refs 推荐直接写 url（本地载体写 canonical_ref）

用法：
  python3 scripts/ticket_identity.py normalize --platform github --ref phper666/project-docs#42 --json
  python3 scripts/ticket_identity.py normalize --platform github --ref https://github.com/phper666/project-docs/issues/42 --json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from urllib.parse import parse_qs, urlparse

PLATFORMS = (
    "github",
    "jira",
    "linear",
    "tapd",
    "openproject",
    "lark-task",
    "local-file",
)
PLATFORM_ALIASES = {
    "github-issues": "github",
    "github_issues": "github",
    "feishu": "lark-task",
    "feishu-task": "lark-task",
    "lark": "lark-task",
    "local": "local-file",
    "local_file": "local-file",
}
SHORT_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
HTTP_URL_RE = re.compile(r"^https?://\S+$", re.I)


class TicketIdentityError(ValueError):
    """ticket 身份解析/校验错误。"""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def normalize_platform(platform: str) -> str:
    raw = str(platform or "").strip().lower()
    raw = PLATFORM_ALIASES.get(raw, raw)
    if raw not in PLATFORMS and not raw:
        raise TicketIdentityError("UNKNOWN_PLATFORM", "ticket 平台不能为空")
    return raw


def _clean_short(value: str, platform: str) -> str:
    value = str(value or "").strip()
    if not value:
        raise TicketIdentityError("MISSING_SHORT_ID", f"{platform} short_id 不能为空")
    if not SHORT_ID_RE.fullmatch(value):
        raise TicketIdentityError(
            "INVALID_SHORT_ID",
            f"short_id 必须匹配 [A-Za-z0-9][A-Za-z0-9._-]*: {value!r}",
        )
    return value


def _github(value: str, url: str) -> tuple[str, str, str]:
    text = value.strip()
    m = re.fullmatch(
        r"(?P<owner>[A-Za-z0-9_.-]+)/(?P<repo>[A-Za-z0-9_.-]+)#(?P<num>\d+)",
        text,
    )
    if not m and ("github.com" in text or "github.com" in url):
        candidate = text if "github.com" in text else url
        p = urlparse(candidate)
        parts = [part for part in p.path.split("/") if part]
        if len(parts) >= 4 and parts[2] == "issues" and parts[3].isdigit():
            owner, repo, num = parts[0], parts[1], parts[3]
            canonical = f"{owner}/{repo}#{num}"
            out_url = url or f"https://github.com/{owner}/{repo}/issues/{num}"
            return canonical, f"issue-{num}", out_url
    if not m:
        raise TicketIdentityError(
            "INVALID_TICKET_REF",
            f"GitHub ticket 需为 owner/repo#number 或 issue URL: {value!r}",
        )
    owner, repo, num = m.group("owner"), m.group("repo"), m.group("num")
    canonical = f"{owner}/{repo}#{num}"
    out_url = url or f"https://github.com/{owner}/{repo}/issues/{num}"
    return canonical, f"issue-{num}", out_url


def _key_from_url(value: str, patterns: tuple[str, ...]) -> str:
    for pattern in patterns:
        m = re.search(pattern, value)
        if m:
            return m.group(1)
    return ""


def _jira(value: str, url: str) -> tuple[str, str, str]:
    text = value.strip()
    m = re.fullmatch(r"([A-Za-z][A-Za-z0-9_]*)-(\d+)", text)
    key = text.upper() if m else ""
    out_url = url or (text if text.startswith(("http://", "https://")) else "")
    if not key:
        key = _key_from_url(text, (r"/browse/([A-Za-z][A-Za-z0-9_]*-\d+)",))
        if not key and url:
            key = _key_from_url(url, (r"/browse/([A-Za-z][A-Za-z0-9_]*-\d+)",))
    if not key:
        raise TicketIdentityError(
            "INVALID_TICKET_REF", f"Jira ticket 需为 PROJ-N 或 browse URL: {value!r}"
        )
    return key.upper(), key.upper(), out_url


def _linear(value: str, url: str) -> tuple[str, str, str]:
    text = value.strip()
    m = re.fullmatch(r"([A-Za-z][A-Za-z0-9_]*)-(\d+)", text)
    key = text.upper() if m else ""
    out_url = url or (text if text.startswith(("http://", "https://")) else "")
    if not key:
        key = _key_from_url(text, (r"/issue/([A-Za-z][A-Za-z0-9_]*-\d+)",))
        if not key and url:
            key = _key_from_url(url, (r"/issue/([A-Za-z][A-Za-z0-9_]*-\d+)",))
    if not key:
        raise TicketIdentityError(
            "INVALID_TICKET_REF", f"Linear ticket 需为 TEAM-N 或 issue URL: {value!r}"
        )
    return key.upper(), key.upper(), out_url


def _openproject(value: str, url: str) -> tuple[str, str, str]:
    text = value.strip()
    m = re.fullmatch(r"(?:wp-)?(\d+)", text, re.I)
    num = m.group(1) if m else ""
    out_url = url or (text if text.startswith(("http://", "https://")) else "")
    if not num:
        num = _key_from_url(text, (r"/work_packages/(\d+)",))
        if not num and url:
            num = _key_from_url(url, (r"/work_packages/(\d+)",))
    if not num:
        raise TicketIdentityError(
            "INVALID_TICKET_REF",
            f"OpenProject ticket 需为 wp-{id} 或 work_package URL: {value!r}",
        )
    canonical = f"wp-{num}"
    return canonical, canonical, out_url


def _tapd(value: str, url: str) -> tuple[str, str, str]:
    text = value.strip()
    workspace = ""
    num = ""
    out_url = url or (text if text.startswith(("http://", "https://")) else "")
    m = re.fullmatch(r"tapd:(?:([^/]+)/)?(\d+)", text, re.I)
    if m:
        workspace, num = m.group(1) or "", m.group(2)
    elif re.fullmatch(r"\d{6,}", text):
        num = text
    elif text or url:
        candidate = text if text.startswith("http") else url
        p = urlparse(candidate)
        m2 = re.search(
            r"/(?:prong/stories/view|prong/tasks/view|bugtrace/bugs/view)/(\d+)", p.path
        )
        if m2:
            num = m2.group(1)
            parts = [part for part in p.path.split("/") if part]
            workspace = parts[0] if parts else ""
        else:
            q = parse_qs(p.query)
            if q.get("bug_id"):
                num = q["bug_id"][0]
                parts = [part for part in p.path.split("/") if part]
                workspace = parts[0] if parts else ""
    if not num:
        raise TicketIdentityError(
            "INVALID_TICKET_REF",
            f"TAPD ticket 需为 tapd:<workspace>/<id>、数字 id 或 TAPD URL: {value!r}",
        )
    canonical = f"tapd:{workspace}/{num}" if workspace else f"tapd:{num}"
    return canonical, f"tapd-{num}", out_url


def _lark(value: str, url: str, task_id: str = "") -> tuple[str, str, str]:
    text = value.strip()
    guid = ""
    display = task_id.strip()
    out_url = url or (text if text.startswith(("http://", "https://")) else "")
    if text.startswith("lark:"):
        body = text[len("lark:") :]
        if "/" in body:
            display_part, guid = body.rsplit("/", 1)
            display = display or display_part
        else:
            guid = body
    elif re.fullmatch(r"[0-9a-fA-F]{16,}", text):
        guid = text
    elif text.startswith("http") or url:
        candidate = text if text.startswith("http") else url
        q = parse_qs(urlparse(candidate).query)
        guid = (q.get("guid") or [""])[0]
        if not display and q.get("suite_entity_num"):
            display = q["suite_entity_num"][0]
    if not guid:
        raise TicketIdentityError(
            "INVALID_TICKET_REF",
            f"飞书任务需为 lark:<guid> 或含 guid 的任务 URL: {value!r}",
        )
    canonical = f"lark:{guid}"
    short = f"lark-{display}" if display else f"lark-{guid[:8]}"
    return canonical, _clean_short(short, "lark-task"), out_url


def build_mapping(
    platform: str,
    ref: str,
    *,
    url: str = "",
    task_id: str = "",
    short_id: str = "",
) -> dict:
    """构建规范化 ticket 映射（不含平台字段校验之外的业务校验）。"""
    platform = normalize_platform(platform)
    if platform == "github":
        canonical, suggested, out_url = _github(ref, url)
    elif platform == "jira":
        canonical, suggested, out_url = _jira(ref, url)
    elif platform == "linear":
        canonical, suggested, out_url = _linear(ref, url)
    elif platform == "openproject":
        canonical, suggested, out_url = _openproject(ref, url)
    elif platform == "tapd":
        canonical, suggested, out_url = _tapd(ref, url)
    elif platform == "lark-task":
        canonical, suggested, out_url = _lark(ref, url, task_id)
    else:
        canonical = str(ref or "").strip()
        if not canonical:
            raise TicketIdentityError(
                "INVALID_TICKET_REF", f"{platform} ticket ref 不能为空"
            )
        suggested = (
            canonical
            if SHORT_ID_RE.fullmatch(canonical)
            else re.sub(r"[^A-Za-z0-9._-]+", "-", canonical).strip("-")
        )
        if not suggested:
            suggested = f"{platform}-ticket"
        out_url = url
    chosen = (
        _clean_short(short_id, platform)
        if short_id
        else _clean_short(suggested, platform)
    )
    out_url = str(out_url or "").strip()
    if platform == "local-file":
        if out_url and "://" in out_url:
            raise TicketIdentityError(
                "INVALID_TICKET_URL",
                "local-file url 应为相对路径或空，不使用远程 URL",
            )
    elif out_url and not HTTP_URL_RE.fullmatch(out_url):
        raise TicketIdentityError(
            "INVALID_TICKET_URL", f"ticket URL 必须为 http(s): {out_url!r}"
        )
    return {
        "platform": platform,
        "canonical_ref": canonical,
        "short_id": chosen,
        "url": out_url or None,
    }


def alternate_short_ids(mapping: dict) -> list[str]:
    """当 short_id 冲突时给出的确定性候选（不改 canonical_ref/url）。"""
    platform = mapping.get("platform", "")
    short = str(mapping.get("short_id", ""))
    candidates = [short]
    if platform == "github":
        canonical = str(mapping.get("canonical_ref", ""))
        m = re.fullmatch(r"([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)#(\d+)", canonical)
        if m:
            num = m.group(3)
            repo = re.sub(r"[^A-Za-z0-9._-]+", "-", m.group(2)).strip("-")
            owner = re.sub(r"[^A-Za-z0-9._-]+", "-", m.group(1)).strip("-")
            candidates += [f"gh-{repo}-{num}", f"gh-{owner}-{repo}-{num}"]
    else:
        canonical = str(mapping.get("canonical_ref", ""))
        safe = re.sub(r"[^A-Za-z0-9._-]+", "-", canonical).strip("-")
        if safe:
            candidates.append(f"{platform}-{safe}")
    result: list[str] = []
    for item in candidates:
        try:
            clean = _clean_short(item, platform)
        except TicketIdentityError:
            continue
        if clean not in result:
            result.append(clean)
    return result


def validate_mapping(
    mapping: object, *, expected_platform: str | None = None
) -> list[dict]:
    """校验 inputs/<slug>.json 的 ticket 字段；返回 [{code,message}]。"""
    errors: list[dict] = []

    def bad(code: str, message: str) -> None:
        errors.append({"code": code, "message": message})

    if not isinstance(mapping, dict):
        return [{"code": "TICKET_INVALID", "message": "ticket 必须为对象"}]
    platform_raw = mapping.get("platform")
    if not isinstance(platform_raw, str) or not platform_raw.strip():
        bad("TICKET_PLATFORM", "ticket.platform 必须为非空字符串")
        platform = ""
    else:
        try:
            platform = normalize_platform(platform_raw)
        except TicketIdentityError as exc:
            bad(exc.code, exc.message)
            platform = ""
    if expected_platform and platform:
        try:
            expected = normalize_platform(expected_platform)
        except TicketIdentityError:
            expected = expected_platform
        if platform != expected:
            bad(
                "TICKET_PLATFORM_MISMATCH",
                f"ticket.platform={platform} 与团队平台 {expected} 不一致",
            )
    canonical = mapping.get("canonical_ref")
    if not isinstance(canonical, str) or not canonical.strip():
        bad("TICKET_REF", "ticket.canonical_ref 必须为非空字符串")
    short = mapping.get("short_id")
    if not isinstance(short, str) or not short:
        bad("TICKET_SHORT_ID", "ticket.short_id 必须为非空字符串")
    elif not SHORT_ID_RE.fullmatch(short):
        bad("TICKET_SHORT_ID", f"ticket.short_id 非法: {short!r}")
    url = mapping.get("url")
    if url is not None:
        if not isinstance(url, str):
            bad("TICKET_URL", "ticket.url 必须为字符串或 null")
        elif platform == "local-file":
            if url and not (url.startswith("docs/") or url.startswith("./")):
                bad("TICKET_URL", "local-file ticket.url 应为相对 docs 路径或 null")
        elif url and not HTTP_URL_RE.fullmatch(url):
            bad("TICKET_URL", f"ticket.url 必须为 http(s): {url!r}")
    if platform and isinstance(canonical, str) and canonical.strip() and not errors:
        try:
            rebuilt = build_mapping(
                platform,
                canonical,
                url=url or "",
                short_id=short if isinstance(short, str) else "",
            )
            if rebuilt["canonical_ref"] != canonical:
                bad(
                    "TICKET_REF",
                    f"ticket.canonical_ref 应为 {rebuilt['canonical_ref']}",
                )
            if rebuilt["short_id"] != short:
                bad(
                    "TICKET_SHORT_ID",
                    f"ticket.short_id 应为 {rebuilt['short_id']}",
                )
        except TicketIdentityError as exc:
            bad(exc.code, exc.message)
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_norm = sub.add_parser("normalize", help="归一化 ticket 身份")
    p_norm.add_argument("--platform", required=True)
    p_norm.add_argument("--ref", required=True)
    p_norm.add_argument("--url", default="")
    p_norm.add_argument("--task-id", default="")
    p_norm.add_argument("--short-id", default="")
    p_norm.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.cmd == "normalize":
        try:
            mapping = build_mapping(
                args.platform,
                args.ref,
                url=args.url,
                task_id=args.task_id,
                short_id=args.short_id,
            )
        except TicketIdentityError as exc:
            print(
                json.dumps(
                    {"ok": False, "error": exc.code, "message": exc.message},
                    ensure_ascii=False,
                )
            )
            return 1
        if args.json:
            print(
                json.dumps(
                    {"ok": True, "ticket": mapping}, ensure_ascii=False, indent=2
                )
            )
        else:
            print(
                f"{mapping['short_id']}\t{mapping['canonical_ref']}\t{mapping['url'] or ''}"
            )
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
