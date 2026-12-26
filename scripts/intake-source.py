#!/usr/bin/env python3
"""Phase 2 可选只读需求来源适配器与链接刷新/差异检测。

能力：
- providers：列出内建适配器能力
- fetch：从 Figma（只读 REST）或通用 command adapter 拉取到 staging 目录
- status：查看已接受输入的来源、哈希与适配器可用性（只读、不联网）
- refresh：对有/无候选文件或已配置 adapter 的来源做差异检测；绝不改写已接受基线

安全边界：
- 只读平台；不写回原平台；不打印 token；不自动覆盖 docs/prd、docs/prototype 或 inputs/<slug>.json
- 输出目录必须为空；command adapter 返回路径必须位于 staging 目录内
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

FIGMA_URL_RE = re.compile(r"figma\.com/(?:file|design|proto)/([A-Za-z0-9]+)")
FIGMA_TOKEN_ENVS = ("FIGMA_TOKEN", "FIGMA_ACCESS_TOKEN")
SAFE_COMPONENT_RE = re.compile(r"[^A-Za-z0-9\u4e00-\u9fff_-]+")


class AdapterError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_dir(path: Path) -> str:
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


def _safe_component(name: str, fallback: str = "screen") -> str:
    value = SAFE_COMPONENT_RE.sub("-", (name or "").strip()).strip("-_")
    return (value or fallback)[:48]


def _prepare_out_dir(path: Path) -> Path:
    out = path.resolve()
    if out.exists():
        if not out.is_dir():
            raise AdapterError("OUT_NOT_DIR", f"staging 路径不是目录: {out}")
        if any(out.iterdir()):
            raise AdapterError("OUT_NOT_EMPTY", f"staging 目录必须为空: {out}")
    else:
        out.mkdir(parents=True, exist_ok=True)
    return out


def _safe_under(base: Path, rel: object) -> Path:
    if not isinstance(rel, str) or not rel.strip():
        raise AdapterError("ADAPTER_PATH", "adapter 路径必须为非空字符串")
    if "\\" in rel:
        raise AdapterError("ADAPTER_PATH", "adapter 路径不得包含反斜杠")
    candidate = Path(rel)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise AdapterError(
            "ADAPTER_PATH", f"adapter 路径必须是 out_dir 内相对路径: {rel}"
        )
    resolved = (base / candidate).resolve()
    try:
        resolved.relative_to(base.resolve())
    except ValueError as exc:
        raise AdapterError(
            "ADAPTER_PATH", f"adapter 路径越出 staging 目录: {rel}"
        ) from exc
    return resolved


def _http_request(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    timeout: int = 60,
    binary: bool = False,
) -> bytes | dict:
    request_headers = {"User-Agent": "ai-workflow-skills/1.2"}
    if headers:
        request_headers.update(headers)
    request = urllib.request.Request(url, headers=request_headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read()
    except urllib.error.HTTPError as exc:
        raise AdapterError(
            "HTTP_ERROR", f"HTTP {exc.code}（{url.split('?')[0]}）"
        ) from exc
    except urllib.error.URLError as exc:
        raise AdapterError("NETWORK_ERROR", f"网络请求失败: {exc.reason}") from exc
    if binary:
        return body
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AdapterError("BAD_RESPONSE", "来源返回非 JSON 内容") from exc


def _figma_token() -> str:
    for name in FIGMA_TOKEN_ENVS:
        value = os.environ.get(name)
        if value and value.strip():
            return value.strip()
    raise AdapterError(
        "FIGMA_TOKEN_REQUIRED",
        "未配置只读 Figma token：设置环境变量 FIGMA_TOKEN 或 FIGMA_ACCESS_TOKEN；未配置时请回退到手动态导出/截图",
    )


def _figma_file_key(source_url: str) -> str:
    match = FIGMA_URL_RE.search(source_url or "")
    if match:
        return match.group(1)
    if source_url and re.fullmatch(r"[A-Za-z0-9]{8,}", source_url):
        return source_url
    raise AdapterError(
        "FIGMA_URL",
        "无法识别 Figma 文件链接；请提供 https://www.figma.com/file/<key>/... 或 design/<key>",
    )


def _collect_figma_frames(node: object, out: list[dict]) -> None:
    if not isinstance(node, dict):
        return
    if node.get("type") == "FRAME" and isinstance(node.get("id"), str):
        out.append(
            {
                "id": node["id"],
                "name": str(node.get("name") or node["id"]),
            }
        )
    children = node.get("children")
    if isinstance(children, list):
        for child in children:
            _collect_figma_frames(child, out)


def _write_prototype_readme(
    proto_dir: Path,
    *,
    tool: str,
    source_url: str,
    source_version: str,
    fetched_at: str,
    slug: str,
    screens: list[dict],
) -> None:
    rows = []
    for screen in screens:
        file_value = screen.get("file") or "—"
        rows.append(
            f"| {screen.get('id', '')} | {screen.get('name', '')} | `{file_value}` | 待补充 | 待共识生成 |"
        )
    if not rows:
        rows.append("| — | 未获取到屏幕 | — | — | — |")
    text = (
        f"# 原型基线（{slug or '<slug>'})\n\n"
        f"- 来源工具：{tool}\n"
        f"- 来源链接：{source_url or '无'}\n"
        f"- 来源版本：{source_version or 'unknown'}\n"
        f"- 采集时间：{fetched_at}\n"
        "- UI 影响：是\n"
        f"- 关联输入元数据：`docs/spec/inputs/{slug or '<slug>'}.json`\n"
        "- 提取方式：只读适配器 staging 草稿，待审查/确认后才可接受为基线\n\n"
        "## 页面 / 屏幕映射\n\n"
        "| 屏幕 ID | 名称 | 文件 | 所属流程 | 对应验收标准 |\n"
        "|:--|:--|:--|:--|:--|\n" + "\n".join(rows) + "\n"
    )
    (proto_dir / "README.md").write_text(text, encoding="utf-8")


def fetch_figma(
    source_url: str,
    out_dir: Path,
    *,
    slug: str = "",
    frames: list[str] | None = None,
    max_frames: int = 12,
    timeout: int = 60,
) -> dict:
    token = _figma_token()
    key = _figma_file_key(source_url)
    base = (os.environ.get("FIGMA_API_BASE") or "https://api.figma.com").rstrip("/")
    headers = {"X-Figma-Token": token}
    file_data = _http_request(
        f"{base}/v1/files/{key}?depth=3", headers=headers, timeout=timeout
    )
    if not isinstance(file_data, dict):
        raise AdapterError("BAD_RESPONSE", "Figma 文件元数据格式异常")
    all_frames: list[dict] = []
    _collect_figma_frames(file_data.get("document"), all_frames)
    warnings: list[str] = []
    if frames:
        by_id = {item["id"]: item for item in all_frames}
        missing = [fid for fid in frames if fid not in by_id]
        if missing:
            raise AdapterError(
                "FIGMA_FRAME_NOT_FOUND",
                f"未找到指定 frame id: {', '.join(missing)}",
            )
        selected = [by_id[fid] for fid in frames]
    else:
        selected = all_frames
        if len(selected) > max_frames:
            warnings.append(
                f"共发现 {len(selected)} 个 frame，按 max_frames={max_frames} 截取前 {max_frames} 个；可用 --frames 指定"
            )
            selected = selected[:max_frames]
    if not selected:
        warnings.append("未发现 FRAME 节点；可传 --frames 指定 frame id 或回退手工导出")
    out = _prepare_out_dir(out_dir)
    proto_dir = out / "prototype"
    (proto_dir / "screens").mkdir(parents=True, exist_ok=True)
    images: dict = {}
    if selected:
        query = urllib.parse.urlencode(
            {"ids": ",".join(item["id"] for item in selected), "format": "png"}
        )
        image_payload = _http_request(
            f"{base}/v1/images/{key}?{query}", headers=headers, timeout=timeout
        )
        if isinstance(image_payload, dict) and image_payload.get("err"):
            warnings.append(f"Figma images 返回错误: {image_payload.get('err')}")
        if isinstance(image_payload, dict) and isinstance(
            image_payload.get("images"), dict
        ):
            images = image_payload["images"]
    fetched_at = _now_iso()
    screens: list[dict] = []
    for index, frame in enumerate(selected, 1):
        screen_id = f"S-{index:02d}"
        image_url = images.get(frame["id"]) if images else None
        file_rel = None
        if image_url:
            try:
                body = _http_request(str(image_url), timeout=timeout, binary=True)
            except AdapterError as exc:
                warnings.append(f"屏幕 {screen_id} 图片下载失败: {exc.message}")
            else:
                file_rel = f"screens/{screen_id}-{_safe_component(frame['name'])}.png"
                (proto_dir / file_rel).write_bytes(body)
        else:
            warnings.append(f"屏幕 {screen_id} 无图片 URL")
        screens.append(
            {
                "id": screen_id,
                "name": frame["name"],
                "frame_id": frame["id"],
                "file": file_rel,
                "flows": [],
                "acceptance": [],
            }
        )
    version = str(file_data.get("version") or file_data.get("lastModified") or "")
    title = str(file_data.get("name") or key)
    fingerprint_source = json.dumps(
        {
            "name": title,
            "version": version,
            "lastModified": file_data.get("lastModified"),
            "frames": [{"id": item["id"], "name": item["name"]} for item in selected],
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    source_fingerprint = hashlib.sha256(fingerprint_source.encode("utf-8")).hexdigest()
    _write_prototype_readme(
        proto_dir,
        tool="Figma",
        source_url=source_url,
        source_version=version,
        fetched_at=fetched_at,
        slug=slug,
        screens=screens,
    )
    manifest = {
        "schema": 1,
        "ok": True,
        "tool": "figma",
        "source_url": source_url,
        "title": title,
        "source_version": version,
        "source_fingerprint": source_fingerprint,
        "fetched_at": fetched_at,
        "prd_file": None,
        "prototype_dir": "prototype",
        "screens": screens,
        "warnings": warnings,
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def fetch_command(
    tool: str,
    source_url: str,
    out_dir: Path,
    adapter_command: str,
    *,
    slug: str = "",
    timeout: int = 120,
    cwd: Path | None = None,
) -> dict:
    out = _prepare_out_dir(out_dir)
    request = {
        "schema": 1,
        "action": "fetch",
        "tool": tool,
        "source_url": source_url,
        "out_dir": str(out),
        "slug": slug,
    }
    try:
        argv = shlex.split(adapter_command)
    except ValueError as exc:
        raise AdapterError("ADAPTER_COMMAND", f"adapter 命令无法解析: {exc}") from exc
    if not argv:
        raise AdapterError("ADAPTER_COMMAND", "adapter 命令不能为空")
    try:
        proc = subprocess.run(
            argv,
            input=json.dumps(request, ensure_ascii=False),
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(cwd) if cwd is not None else None,
        )
    except FileNotFoundError as exc:
        raise AdapterError(
            "ADAPTER_COMMAND", f"找不到 adapter 命令: {argv[0]}"
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise AdapterError(
            "ADAPTER_TIMEOUT", f"adapter 命令超时（{timeout}s）"
        ) from exc
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()[:300]
        raise AdapterError(
            "ADAPTER_FAILED", f"adapter 命令失败（{proc.returncode}）: {detail}"
        )
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise AdapterError("ADAPTER_BAD_RESPONSE", "adapter 输出不是合法 JSON") from exc
    if not isinstance(data, dict) or not data.get("ok"):
        raise AdapterError("ADAPTER_ERROR", "adapter 返回 ok=false")
    prd_rel = data.get("prd_file")
    proto_rel = data.get("prototype_dir")
    prd_path = None
    proto_path = None
    if prd_rel is not None:
        prd_path = _safe_under(out, prd_rel)
        if not prd_path.is_file():
            raise AdapterError("ADAPTER_OUTPUT", f"adapter prd_file 不存在: {prd_rel}")
    if proto_rel is not None:
        proto_path = _safe_under(out, proto_rel)
        if not proto_path.is_dir():
            raise AdapterError(
                "ADAPTER_OUTPUT", f"adapter prototype_dir 不存在: {proto_rel}"
            )
    if prd_path is None and proto_path is None:
        raise AdapterError(
            "ADAPTER_EMPTY_OUTPUT", "adapter 必须产出 prd_file 或 prototype_dir"
        )
    screens = data.get("screens") or []
    if not isinstance(screens, list):
        raise AdapterError("ADAPTER_OUTPUT", "adapter screens 必须为数组")
    for screen in screens:
        if not isinstance(screen, dict):
            raise AdapterError("ADAPTER_OUTPUT", "adapter screens 项必须为对象")
        if screen.get("file") and proto_path is not None:
            screen_path = _safe_under(proto_path, screen["file"])
            if not screen_path.is_file():
                raise AdapterError(
                    "ADAPTER_OUTPUT", f"adapter 屏幕文件不存在: {screen['file']}"
                )
    manifest = {
        "schema": 1,
        "ok": True,
        "tool": data.get("tool") or tool,
        "source_url": data.get("source_url") or source_url,
        "title": data.get("title") or "",
        "source_version": data.get("source_version") or "",
        "source_fingerprint": data.get("source_fingerprint") or "",
        "fetched_at": data.get("fetched_at") or _now_iso(),
        "prd_file": prd_rel,
        "prototype_dir": proto_rel,
        "screens": screens,
        "warnings": data.get("warnings")
        if isinstance(data.get("warnings"), list)
        else [],
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def _read_input(repo: Path, slug: str) -> tuple[Path, dict]:
    path = repo / "docs/spec/inputs" / f"{slug}.json"
    if not path.is_file():
        raise AdapterError(
            "INPUT_NOT_FOUND", f"输入元数据不存在: {path.relative_to(repo)}"
        )
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise AdapterError("INPUT_JSON", f"输入元数据不是合法 JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise AdapterError("INPUT_JSON", "输入元数据必须为 JSON object")
    return path, data


def _consensus_info(repo: Path, slug: str) -> dict:
    paths = sorted((repo / "docs/spec").glob(f"共识-*-{slug}.md"))
    if not paths:
        return {"exists": False, "paths": [], "version": None}
    text = paths[0].read_text(encoding="utf-8")
    match = re.search(r"版本：\s*v([0-9][^\s·]*)", text)
    return {
        "exists": True,
        "paths": [p.relative_to(repo).as_posix() for p in paths],
        "version": match.group(1) if match else None,
    }


def cmd_providers(_args: argparse.Namespace) -> int:
    print(
        json.dumps(
            {
                "ok": True,
                "providers": [
                    {
                        "tool": "figma",
                        "mode": "builtin_read_only_rest",
                        "requires": ["FIGMA_TOKEN or FIGMA_ACCESS_TOKEN"],
                        "writes_back": False,
                        "output": "staging directory only",
                    },
                    {
                        "tool": "command",
                        "mode": "external_read_only_command",
                        "requires": ["--adapter-command"],
                        "writes_back": False,
                        "output": "staging directory only",
                    },
                    {
                        "tool": "manual_export",
                        "mode": "fallback",
                        "requires": [],
                        "writes_back": False,
                        "output": "product-provided files/screenshots via intake SOP",
                    },
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_fetch(args: argparse.Namespace) -> int:
    out = Path(args.out)
    if args.tool == "figma":
        frames = [
            item.strip() for item in (args.frames or "").split(",") if item.strip()
        ]
        manifest = fetch_figma(
            args.url,
            out,
            slug=args.slug,
            frames=frames,
            max_frames=args.max_frames,
            timeout=args.timeout,
        )
    elif args.tool == "command" or args.adapter_command:
        tool_name = args.tool_name or (
            "command" if args.tool == "command" else args.tool
        )
        if not args.adapter_command:
            raise AdapterError("ADAPTER_COMMAND", "非内建工具需传 --adapter-command")
        manifest = fetch_command(
            tool_name,
            args.url,
            out,
            args.adapter_command,
            slug=args.slug,
            timeout=args.timeout,
        )
    else:
        raise AdapterError(
            "TOOL_UNSUPPORTED",
            f"未支持的来源工具 {args.tool}；请使用 --adapter-command 或手工导出回退",
        )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


def _source_summary(data: dict) -> list[dict]:
    baseline = data.get("baseline") if isinstance(data.get("baseline"), dict) else {}
    items: list[dict] = []
    for kind in ("prd", "prototype"):
        item = baseline.get(kind)
        if not isinstance(item, dict):
            continue
        tool = item.get("tool") or item.get("source_tool") or ""
        entry = {
            "kind": kind,
            "tool": tool,
            "source_url": item.get("source_url"),
            "source_version": item.get("source_version"),
            "source_fingerprint": item.get("source_fingerprint"),
            "fetched_at": item.get("fetched_at"),
            "baseline_path": item.get("path"),
            "sha256": item.get("sha256"),
        }
        if tool == "figma":
            entry["adapter"] = {
                "type": "builtin_figma",
                "credential_configured": any(
                    bool(os.environ.get(n)) for n in FIGMA_TOKEN_ENVS
                ),
            }
        elif tool in ("", "none", "internal", "file"):
            entry["adapter"] = {"type": "manual_or_local"}
        else:
            entry["adapter"] = {"type": "command_adapter_required"}
        items.append(entry)
    return items


def cmd_status(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    inputs_dir = repo / "docs/spec/inputs"
    errors: list[dict] = []
    entries: list[dict] = []
    files = sorted(inputs_dir.glob("*.json")) if inputs_dir.is_dir() else []
    for path in files:
        if args.slug and path.stem != args.slug:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(
                {
                    "code": "INPUT_JSON",
                    "message": f"{path.relative_to(repo)}: {exc}",
                }
            )
            continue
        if not isinstance(data, dict):
            errors.append({"code": "INPUT_JSON", "message": f"{path.name} 非对象"})
            continue
        entries.append(
            {
                "slug": data.get("slug") or path.stem,
                "module": data.get("module"),
                "review": data.get("review")
                if isinstance(data.get("review"), dict)
                else {},
                "sources": _source_summary(data),
            }
        )
    print(
        json.dumps(
            {
                "ok": not errors,
                "repo": str(repo),
                "inputs": entries,
                "errors": errors,
                "note": "只读状态；不联网、不修改基线；刷新需显式 refresh 或手工候选文件",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if not errors else 1


def cmd_refresh(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    _, data = _read_input(repo, args.slug)
    baseline = data.get("baseline") if isinstance(data.get("baseline"), dict) else {}
    prd_base = baseline.get("prd") if isinstance(baseline.get("prd"), dict) else {}
    proto_base = (
        baseline.get("prototype") if isinstance(baseline.get("prototype"), dict) else {}
    )
    changes: list[str] = []
    candidates: dict = {}
    if args.prd_file:
        prd_path = Path(args.prd_file).resolve()
        if not prd_path.is_file():
            raise AdapterError(
                "CANDIDATE_NOT_FOUND", f"候选 PRD 文件不存在: {prd_path}"
            )
        actual = _sha256_file(prd_path)
        expected = prd_base.get("sha256")
        changed = bool(expected) and actual != expected
        candidates["prd"] = {
            "path": str(prd_path),
            "sha256": actual,
            "baseline_sha256": expected,
            "changed": changed if expected else None,
        }
        if changed:
            changes.append("prd")
    if args.prototype_dir:
        proto_path = Path(args.prototype_dir).resolve()
        if not proto_path.is_dir():
            raise AdapterError(
                "CANDIDATE_NOT_FOUND", f"候选原型目录不存在: {proto_path}"
            )
        actual = _sha256_dir(proto_path)
        expected = proto_base.get("sha256")
        changed = bool(expected) and actual != expected
        candidates["prototype"] = {
            "path": str(proto_path),
            "sha256": actual,
            "baseline_sha256": expected,
            "changed": changed if expected else None,
        }
        if changed:
            changes.append("prototype")

    source_refresh: dict = {"attempted": False, "reason": "not_requested"}
    baseline_fingerprint = (
        proto_base.get("source_fingerprint")
        or prd_base.get("source_fingerprint")
        or None
    )
    should_fetch = bool(args.fetch_source or args.adapter_command)
    if should_fetch:
        tool = (
            (
                proto_base.get("tool")
                if proto_base.get("status") not in (None, "not_applicable")
                else None
            )
            or prd_base.get("source_tool")
            or ""
        )
        source_url = (
            (
                proto_base.get("source_url")
                if proto_base.get("status") not in (None, "not_applicable")
                else None
            )
            or prd_base.get("source_url")
            or ""
        )
        if not tool or not source_url:
            source_refresh = {
                "attempted": False,
                "reason": "missing_source_metadata",
            }
        elif args.adapter_command:
            temp_dir = Path(tempfile.mkdtemp(prefix="intake-refresh-"))
            try:
                manifest = fetch_command(
                    tool,
                    source_url,
                    temp_dir,
                    args.adapter_command,
                    slug=args.slug,
                    timeout=args.timeout,
                    cwd=repo,
                )
            finally:
                shutil.rmtree(temp_dir, ignore_errors=True)
            current_fp = manifest.get("source_fingerprint") or ""
            if not current_fp or not baseline_fingerprint:
                matched = None
            else:
                matched = current_fp == baseline_fingerprint
            source_refresh = {
                "attempted": True,
                "mode": "command_adapter",
                "tool": tool,
                "current_fingerprint": current_fp or None,
                "baseline_fingerprint": baseline_fingerprint,
                "match": matched,
            }
        elif tool == "figma":
            temp_dir = Path(tempfile.mkdtemp(prefix="intake-refresh-"))
            try:
                manifest = fetch_figma(
                    source_url,
                    temp_dir,
                    slug=args.slug,
                    timeout=args.timeout,
                )
            finally:
                shutil.rmtree(temp_dir, ignore_errors=True)
            current_fp = manifest.get("source_fingerprint") or ""
            if not current_fp or not baseline_fingerprint:
                matched = None
            else:
                matched = current_fp == baseline_fingerprint
            source_refresh = {
                "attempted": True,
                "mode": "figma_builtin",
                "tool": "figma",
                "current_fingerprint": current_fp or None,
                "baseline_fingerprint": baseline_fingerprint,
                "match": matched,
            }
        else:
            source_refresh = {
                "attempted": False,
                "reason": "adapter_command_required",
                "tool": tool,
            }
        if source_refresh.get("match") is False:
            changes.append("source")
            if not baseline_fingerprint:
                source_refresh["note"] = (
                    "baseline 未记录 source_fingerprint，无法判断是否变化"
                )
        elif source_refresh.get("match") is None and source_refresh.get("attempted"):
            source_refresh["note"] = (
                "baseline 缺少 source_fingerprint；请重新接受基线时记录"
            )

    checked_any = bool(candidates) or bool(source_refresh.get("attempted"))
    if changes:
        changed: bool | None = True
    elif not checked_any:
        changed = None
    elif source_refresh.get("match") is None and source_refresh.get("attempted"):
        changed = None
    elif any(v.get("changed") is None for v in candidates.values()):
        changed = None
    else:
        changed = False
    consensus = _consensus_info(repo, args.slug)
    if changed is True:
        action = (
            "change_propagation" if consensus.get("exists") else "review_and_accept"
        )
    elif changed is False:
        action = "none"
    else:
        action = "provide_candidate_or_adapter"
    payload = {
        "ok": True,
        "slug": args.slug,
        "checked": checked_any,
        "changed": changed,
        "changes": changes,
        "candidates": candidates,
        "source_refresh": source_refresh,
        "baseline": {
            "prd": {
                "path": prd_base.get("path"),
                "sha256": prd_base.get("sha256"),
                "source_fingerprint": prd_base.get("source_fingerprint"),
            },
            "prototype": {
                "path": proto_base.get("path"),
                "sha256": proto_base.get("sha256"),
                "source_fingerprint": proto_base.get("source_fingerprint"),
            },
        },
        "consensus": consensus,
        "action": action,
        "mutated": False,
        "note": "只检测差异，不覆盖已接受基线；变化后须产品/PM 审查，已发布共识走 change-propagation",
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if args.fail_on_change and changed is True:
        return 2
    return 0


def cmd_record_fingerprint(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    input_path, data = _read_input(repo, args.slug)
    manifest_path = Path(args.manifest).resolve()
    if not manifest_path.is_file():
        raise AdapterError("MANIFEST_NOT_FOUND", f"manifest 不存在: {manifest_path}")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise AdapterError("MANIFEST_JSON", f"manifest 不是合法 JSON: {exc}") from exc
    if not isinstance(manifest, dict) or not manifest.get("source_fingerprint"):
        raise AdapterError("FINGERPRINT_MISSING", "manifest 缺少 source_fingerprint")
    baseline = data.get("baseline") if isinstance(data.get("baseline"), dict) else {}
    if manifest.get("prototype_dir"):
        target_key = "prototype"
    elif manifest.get("prd_file"):
        target_key = "prd"
    else:
        proto = (
            baseline.get("prototype")
            if isinstance(baseline.get("prototype"), dict)
            else {}
        )
        target_key = (
            "prototype"
            if proto.get("status") not in (None, "not_applicable")
            else "prd"
        )
    target = baseline.get(target_key)
    if not isinstance(target, dict):
        raise AdapterError("BASELINE_MISSING", f"输入基线缺少 baseline.{target_key}")
    fingerprint = str(manifest["source_fingerprint"])
    version = manifest.get("source_version")
    payload = {
        "ok": True,
        "slug": args.slug,
        "target": target_key,
        "fingerprint": fingerprint,
        "source_version": version,
        "mutated": False,
        "input": str(input_path.relative_to(repo)),
        "note": "默认 dry-run；加 --confirm 才写回 source_fingerprint（不改 accepted 基线文件内容）",
    }
    if args.confirm:
        target["source_fingerprint"] = fingerprint
        if version:
            target["source_version"] = str(version)
        input_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        payload["mutated"] = True
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    providers = sub.add_parser("providers", help="列出可用来源适配器")
    providers.set_defaults(func=cmd_providers)

    fetch = sub.add_parser("fetch", help="只读拉取来源到 staging 目录")
    fetch.add_argument("--tool", required=True, help="figma 或 command/平台名")
    fetch.add_argument("--tool-name", default=None, help="command adapter 的平台名")
    fetch.add_argument("--url", required=True, help="来源链接")
    fetch.add_argument("--out", required=True, help="staging 输出目录（需为空）")
    fetch.add_argument("--slug", default="", help="需求标识（仅用于 README 关联提示）")
    fetch.add_argument("--frames", default="", help="Figma frame id，逗号分隔")
    fetch.add_argument("--max-frames", type=int, default=12)
    fetch.add_argument("--adapter-command", default=None)
    fetch.add_argument("--timeout", type=int, default=60)
    fetch.set_defaults(func=cmd_fetch)

    status = sub.add_parser("status", help="只读查看输入来源与 adapter 可用性")
    status.add_argument("--repo", default=".")
    status.add_argument("--slug", default=None)
    status.set_defaults(func=cmd_status)

    refresh = sub.add_parser("refresh", help="检测来源/候选文件是否相对当前基线变化")
    refresh.add_argument("--repo", default=".")
    refresh.add_argument("--slug", required=True)
    refresh.add_argument("--prd-file", default=None, help="候选 PRD 文件")
    refresh.add_argument("--prototype-dir", default=None, help="候选原型目录")
    refresh.add_argument(
        "--adapter-command", default=None, help="用 command adapter 重新读取来源"
    )
    refresh.add_argument(
        "--fetch-source",
        action="store_true",
        help="对内建 Figma 来源自动只读刷新（需要 FIGMA_TOKEN）",
    )
    refresh.add_argument("--timeout", type=int, default=60)
    refresh.add_argument(
        "--fail-on-change",
        action="store_true",
        help="检测到变化时退出码 2（用于 CI/自动化）",
    )
    refresh.set_defaults(func=cmd_refresh)

    record = sub.add_parser(
        "record-fingerprint",
        help="把 fetch manifest 的 source_fingerprint 记录到 inputs/<slug>.json（默认 dry-run）",
    )
    record.add_argument("--repo", default=".")
    record.add_argument("--slug", required=True)
    record.add_argument("--manifest", required=True)
    record.add_argument(
        "--confirm", action="store_true", help="确认写回 inputs 元数据（不改基线文件）"
    )
    record.set_defaults(func=cmd_record_fingerprint)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except AdapterError as exc:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": {"code": exc.code, "message": exc.message},
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
