#!/usr/bin/env python3
"""可运行的通用只读 command adapter 示例。

用途：演示 `adapters/source/command.md` 的请求/响应契约：把一个本地导出目录
（包含可选 `prd.md` 和/或 `prototype/README.md` + `prototype/screens/*`）
复制到 `out_dir` 并返回 manifest。真实平台（飞书/墨刀/即时设计等）可替换为
只读 API/CLI 读取逻辑，保持输入/输出契约不变。
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}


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


def _source_path(source_url: str) -> Path:
    parsed = urllib.parse.urlparse(source_url)
    if parsed.scheme == "file":
        return Path(urllib.parse.unquote(parsed.path)).resolve()
    if parsed.scheme in ("", "local"):
        return Path(source_url).expanduser().resolve()
    raise ValueError("command-example 仅演示本地导出目录；真实平台请替换为只读 API/CLI")


def main() -> int:
    try:
        request = json.load(sys.stdin)
        out_dir = Path(request["out_dir"]).resolve()
        source = _source_path(request.get("source_url") or "")
        if not source.is_dir():
            raise ValueError(f"source directory not found: {source}")
        out_dir.mkdir(parents=True, exist_ok=True)
        prd_src = source / "prd.md"
        proto_src = source / "prototype"
        prd_rel = None
        proto_rel = None
        screens: list[dict] = []
        if prd_src.is_file():
            shutil.copy2(prd_src, out_dir / "prd.md")
            prd_rel = "prd.md"
        if proto_src.is_dir() and (proto_src / "README.md").is_file():
            shutil.copytree(proto_src, out_dir / "prototype", dirs_exist_ok=True)
            proto_rel = "prototype"
            screen_files = sorted(
                p
                for p in proto_src.rglob("*")
                if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES
            )
            for index, screen in enumerate(screen_files, 1):
                rel = screen.relative_to(proto_src).as_posix()
                screens.append(
                    {
                        "id": f"S-{index:02d}",
                        "name": screen.stem,
                        "file": rel,
                    }
                )
        if prd_rel is None and proto_rel is None:
            raise ValueError(
                "source dir must contain prd.md and/or prototype/README.md"
            )
        fingerprint = _sha256_dir(source)
        payload = {
            "ok": True,
            "tool": request.get("tool") or "command-example",
            "source_url": request.get("source_url"),
            "title": source.name,
            "source_version": "local-export",
            "source_fingerprint": fingerprint,
            "fetched_at": datetime.now(timezone.utc)
            .replace(microsecond=0)
            .isoformat()
            .replace("+00:00", "Z"),
            "prd_file": prd_rel,
            "prototype_dir": proto_rel,
            "screens": screens,
            "warnings": [],
        }
        print(json.dumps(payload, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
