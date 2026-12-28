#!/usr/bin/env python3
"""Phase 2：只读来源适配器、链接刷新/差异检测、UI 规范提取辅助测试。"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_SCRIPT = REPO_ROOT / "scripts/intake-source.py"
UI_SCRIPT = REPO_ROOT / "scripts/ui-spec-extract.py"
BACKFILL_SCRIPT = REPO_ROOT / "scripts/intake-backfill.py"
INTAKE_VALIDATOR = REPO_ROOT / "scripts/validate/validate-intake.sh"


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dir_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(
        (p for p in path.rglob("*") if p.is_file()),
        key=lambda p: p.relative_to(path).as_posix(),
    ):
        digest.update(item.relative_to(path).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(item.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


class FigmaMockHandler(BaseHTTPRequestHandler):
    requests: list[tuple[str, dict]] = []
    token = "secret-token"
    file_version = "v2"
    last_modified = "2026-12-25T10:00:00Z"

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return

    def _send(
        self, status: int, body: bytes, content_type: str = "application/json"
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        type(self).requests.append(
            (self.path, {k.lower(): v for k, v in self.headers.items()})
        )
        path = self.path.split("?", 1)[0]
        if path == "/v1/files/KEY123":
            if self.headers.get("X-Figma-Token") != self.token:
                self._send(403, b'{"err":"bad token"}')
                return
            payload = {
                "name": "订单原型",
                "version": type(self).file_version,
                "lastModified": type(self).last_modified,
                "document": {
                    "id": "0:0",
                    "type": "DOCUMENT",
                    "children": [
                        {
                            "id": "0:1",
                            "type": "CANVAS",
                            "name": "Page",
                            "children": [
                                {"id": "1:2", "type": "FRAME", "name": "订单取消弹窗"},
                                {"id": "1:3", "type": "FRAME", "name": "订单列表"},
                            ],
                        }
                    ],
                },
            }
            self._send(200, json.dumps(payload, ensure_ascii=False).encode("utf-8"))
            return
        if path == "/v1/images/KEY123":
            if self.headers.get("X-Figma-Token") != self.token:
                self._send(403, b'{"err":"bad token"}')
                return
            port = self.server.server_address[1]
            payload = {
                "err": None,
                "images": {
                    "1:2": f"http://127.0.0.1:{port}/img/1.png",
                    "1:3": f"http://127.0.0.1:{port}/img/2.png",
                },
            }
            self._send(200, json.dumps(payload).encode("utf-8"))
            return
        if path.startswith("/img/"):
            self._send(200, b"PNGDATA-" + path.encode(), "image/png")
            return
        self._send(404, b'{"err":"not found"}')


class Phase2AdapterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="phase2-adapters-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))

    def run_script(
        self, script: Path, *args: str, env: dict | None = None
    ) -> tuple[int, dict]:
        proc = subprocess.run(
            [sys.executable, str(script), *args],
            capture_output=True,
            text=True,
            timeout=120,
            env=env,
        )
        try:
            payload = json.loads(proc.stdout)
        except json.JSONDecodeError:
            self.fail(
                f"non-json output: rc={proc.returncode} out={proc.stdout!r} err={proc.stderr!r}"
            )
        return proc.returncode, payload

    def make_input_repo(self) -> tuple[Path, Path, Path]:
        repo = self.tmp / "repo"
        prd = repo / "docs/prd/2026-12-25-m1-prd.md"
        prd.parent.mkdir(parents=True)
        prd.write_text("# 订单取消 PRD\n\n- 取消后回补库存\n", encoding="utf-8")
        proto = repo / "docs/prototype/2026-12-25-m1-prototype"
        (proto / "screens").mkdir(parents=True)
        (proto / "README.md").write_text("# 原型基线\n\nS-01\n", encoding="utf-8")
        (proto / "screens/S-01.png").write_bytes(b"png")
        inputs = repo / "docs/spec/inputs"
        inputs.mkdir(parents=True)
        metadata = {
            "schema": 1,
            "slug": "m1",
            "module": "order",
            "title": "订单取消",
            "source_mode": "external",
            "ui_impact": True,
            "review": {
                "required": False,
                "status": "not_required",
                "record": None,
                "round": 0,
            },
            "acceptance": {
                "accepted_by": "产品-张三",
                "confirmed_at": "2026-12-25T12:00:00Z",
                "confirmation_ref": "fixture",
            },
            "baseline": {
                "prd": {
                    "kind": "external",
                    "path": "docs/prd/2026-12-25-m1-prd.md",
                    "source_url": "https://example.test/prd/m1",
                    "source_tool": "feishu",
                    "source_version": "v1.0",
                    "source_fingerprint": "prd-fp-v1",
                    "fetched_at": "2026-12-25T12:00:00Z",
                    "sha256": file_sha256(prd),
                },
                "prototype": {
                    "status": "provided",
                    "path": "docs/prototype/2026-12-25-m1-prototype",
                    "tool": "feishu",
                    "source_url": "https://example.test/figma/m1",
                    "source_version": "v1.0",
                    "source_fingerprint": "fp-v1",
                    "fetched_at": "2026-12-25T12:00:00Z",
                    "sha256": dir_sha256(proto),
                    "screens": [],
                },
            },
            "updated_at": "2026-12-25T12:00:00Z",
        }
        (inputs / "m1.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return repo, prd, proto

    def write_command_adapter(
        self,
        *,
        fingerprint: str = "fp-v1",
        prd_content: str = "# normalized PRD\n",
        bad_path: bool = False,
    ) -> tuple[Path, str]:
        script = self.tmp / "adapter.py"
        out_arg = "../escape.md" if bad_path else "prd.md"
        script.write_text(
            "import json, pathlib, sys\n"
            "req=json.load(sys.stdin)\n"
            "out=pathlib.Path(req['out_dir'])\n"
            "(out/'prd.md').write_text(" + repr(prd_content) + ", encoding='utf-8')\n"
            "proto=out/'prototype'; (proto/'screens').mkdir(parents=True, exist_ok=True)\n"
            "(proto/'README.md').write_text('# proto\\n', encoding='utf-8')\n"
            "(proto/'screens/S-01.png').write_bytes(b'png')\n"
            "print(json.dumps({'ok':True,'tool':req['tool'],'source_url':req['source_url'],"
            "'title':'Feishu PRD','source_version':'v3','source_fingerprint':"
            + repr(fingerprint)
            + ",'fetched_at':'2026-12-25T12:00:00Z','prd_file':"
            + repr(out_arg)
            + ",'prototype_dir':'prototype','screens':"
            "[{'id':'S-01','name':'订单页','file':'screens/S-01.png'}]},ensure_ascii=False))\n",
            encoding="utf-8",
        )
        return script, f"{sys.executable} {script}"

    def test_figma_builtin_fetch_read_only_staging(self) -> None:
        FigmaMockHandler.requests = []
        server = ThreadingHTTPServer(("127.0.0.1", 0), FigmaMockHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        self.addCleanup(server.server_close)
        out = self.tmp / "figma-staging"
        env = dict(os.environ)
        env["FIGMA_TOKEN"] = "secret-token"
        env["FIGMA_API_BASE"] = f"http://127.0.0.1:{server.server_address[1]}"
        rc, payload = self.run_script(
            SOURCE_SCRIPT,
            "fetch",
            "--tool",
            "figma",
            "--url",
            "https://www.figma.com/file/KEY123/Demo",
            "--slug",
            "m1",
            "--out",
            str(out),
            env=env,
        )
        self.assertEqual(rc, 0, payload)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["tool"], "figma")
        self.assertEqual(payload["source_version"], "v2")
        self.assertEqual(len(payload["screens"]), 2)
        self.assertTrue((out / "prototype/README.md").is_file())
        self.assertTrue((out / "prototype/screens/S-01-订单取消弹窗.png").is_file())
        self.assertTrue((out / "prototype/screens/S-02-订单列表.png").is_file())
        self.assertTrue((out / "manifest.json").is_file())
        self.assertNotIn("secret-token", json.dumps(payload, ensure_ascii=False))
        for req_path, req_headers in FigmaMockHandler.requests:
            if req_path.startswith("/img/"):
                self.assertNotIn("x-figma-token", req_headers)

    def test_figma_builtin_missing_token_fails_without_out_dir(self) -> None:
        env = dict(os.environ)
        env.pop("FIGMA_TOKEN", None)
        env.pop("FIGMA_ACCESS_TOKEN", None)
        out = self.tmp / "figma-no-token"
        rc, payload = self.run_script(
            SOURCE_SCRIPT,
            "fetch",
            "--tool",
            "figma",
            "--url",
            "https://www.figma.com/file/KEY123/Demo",
            "--out",
            str(out),
            env=env,
        )
        self.assertNotEqual(rc, 0)
        self.assertEqual(payload["error"]["code"], "FIGMA_TOKEN_REQUIRED")
        self.assertFalse(out.exists())

    def test_refresh_figma_builtin_fetch_source(self) -> None:
        FigmaMockHandler.file_version = "v2"
        FigmaMockHandler.last_modified = "2026-12-25T10:00:00Z"
        self.addCleanup(setattr, FigmaMockHandler, "file_version", "v2")
        self.addCleanup(
            setattr, FigmaMockHandler, "last_modified", "2026-12-25T10:00:00Z"
        )
        server = ThreadingHTTPServer(("127.0.0.1", 0), FigmaMockHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        self.addCleanup(server.server_close)
        env = dict(os.environ)
        env["FIGMA_TOKEN"] = "secret-token"
        env["FIGMA_API_BASE"] = f"http://127.0.0.1:{server.server_address[1]}"
        repo, _, _ = self.make_input_repo()
        staging = self.tmp / "figma-fp"
        rc, fetched = self.run_script(
            SOURCE_SCRIPT,
            "fetch",
            "--tool",
            "figma",
            "--url",
            "https://www.figma.com/file/KEY123/Demo",
            "--slug",
            "m1",
            "--out",
            str(staging),
            env=env,
        )
        self.assertEqual(rc, 0, fetched)
        metadata_path = repo / "docs/spec/inputs/m1.json"
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        metadata["baseline"]["prototype"].update(
            {
                "tool": "figma",
                "source_url": "https://www.figma.com/file/KEY123/Demo",
                "source_version": "v2",
                "source_fingerprint": fetched["source_fingerprint"],
            }
        )
        metadata_path.write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        rc, payload = self.run_script(
            SOURCE_SCRIPT,
            "refresh",
            "--repo",
            str(repo),
            "--slug",
            "m1",
            "--fetch-source",
            env=env,
        )
        self.assertEqual(rc, 0, payload)
        self.assertFalse(payload["changed"])
        self.assertEqual(payload["source_refresh"]["match"], True)

        FigmaMockHandler.file_version = "v3"
        FigmaMockHandler.last_modified = "2026-12-25T11:00:00Z"
        rc, payload = self.run_script(
            SOURCE_SCRIPT,
            "refresh",
            "--repo",
            str(repo),
            "--slug",
            "m1",
            "--fetch-source",
            env=env,
        )
        self.assertEqual(rc, 0, payload)
        self.assertTrue(payload["changed"])
        self.assertIn("source", payload["changes"])

    def test_command_adapter_fetch_writes_staging_and_manifest(self) -> None:
        script, command = self.write_command_adapter()
        out = self.tmp / "staging"
        rc, payload = self.run_script(
            SOURCE_SCRIPT,
            "fetch",
            "--tool",
            "command",
            "--tool-name",
            "feishu",
            "--url",
            "https://example.test/feishu/doc",
            "--slug",
            "m1",
            "--out",
            str(out),
            "--adapter-command",
            command,
        )
        self.assertEqual(rc, 0, payload)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["tool"], "feishu")
        self.assertEqual(payload["source_fingerprint"], "fp-v1")
        self.assertEqual(payload["prd_file"], "prd.md")
        self.assertTrue((out / "prd.md").is_file())
        self.assertTrue((out / "prototype/README.md").is_file())
        self.assertTrue((out / "prototype/screens/S-01.png").is_file())
        self.assertTrue((out / "manifest.json").is_file())

    def test_command_adapter_rejects_path_traversal(self) -> None:
        _, command = self.write_command_adapter(bad_path=True)
        out = self.tmp / "staging-bad"
        rc, payload = self.run_script(
            SOURCE_SCRIPT,
            "fetch",
            "--tool",
            "command",
            "--url",
            "https://example.test/feishu/doc",
            "--out",
            str(out),
            "--adapter-command",
            command,
        )
        self.assertNotEqual(rc, 0)
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["error"]["code"], "ADAPTER_PATH")

    def test_refresh_candidates_and_consensus_action(self) -> None:
        repo, prd, proto = self.make_input_repo()
        original_hash = file_sha256(prd)
        rc, payload = self.run_script(
            SOURCE_SCRIPT,
            "refresh",
            "--repo",
            str(repo),
            "--slug",
            "m1",
            "--prd-file",
            str(prd),
            "--prototype-dir",
            str(proto),
        )
        self.assertEqual(rc, 0, payload)
        self.assertFalse(payload["changed"])
        self.assertEqual(payload["action"], "none")
        self.assertFalse(payload["mutated"])

        prd.write_text("# changed\n", encoding="utf-8")
        rc, payload = self.run_script(
            SOURCE_SCRIPT,
            "refresh",
            "--repo",
            str(repo),
            "--slug",
            "m1",
            "--prd-file",
            str(prd),
        )
        self.assertEqual(rc, 0, payload)
        self.assertTrue(payload["changed"])
        self.assertIn("prd", payload["changes"])
        self.assertEqual(payload["action"], "review_and_accept")

        consensus = repo / "docs/spec/共识-order-m1.md"
        consensus.write_text(
            "# 共识\n\n> 版本：v1.0 · 状态：已发布\n", encoding="utf-8"
        )
        rc, payload = self.run_script(
            SOURCE_SCRIPT,
            "refresh",
            "--repo",
            str(repo),
            "--slug",
            "m1",
            "--prd-file",
            str(prd),
        )
        self.assertEqual(rc, 0, payload)
        self.assertEqual(payload["action"], "change_propagation")
        metadata = json.loads(
            (repo / "docs/spec/inputs/m1.json").read_text(encoding="utf-8")
        )
        self.assertEqual(metadata["baseline"]["prd"]["sha256"], original_hash)

    def test_refresh_command_adapter_fingerprint(self) -> None:
        repo, _, _ = self.make_input_repo()
        _, command = self.write_command_adapter(fingerprint="fp-v1")
        rc, payload = self.run_script(
            SOURCE_SCRIPT,
            "refresh",
            "--repo",
            str(repo),
            "--slug",
            "m1",
            "--adapter-command",
            command,
        )
        self.assertEqual(rc, 0, payload)
        self.assertFalse(payload["changed"])
        self.assertEqual(payload["source_refresh"]["match"], True)

        _, command = self.write_command_adapter(fingerprint="fp-v2")
        rc, payload = self.run_script(
            SOURCE_SCRIPT,
            "refresh",
            "--repo",
            str(repo),
            "--slug",
            "m1",
            "--adapter-command",
            command,
        )
        self.assertEqual(rc, 0, payload)
        self.assertTrue(payload["changed"])
        self.assertIn("source", payload["changes"])

    def test_command_example_adapter_and_record_fingerprint(self) -> None:
        source = self.tmp / "local-source"
        (source / "prototype/screens").mkdir(parents=True)
        (source / "prd.md").write_text("# 本地导出 PRD\n\nR1 规则\n", encoding="utf-8")
        (source / "prototype/README.md").write_text("# 原型\n", encoding="utf-8")
        (source / "prototype/screens/S-01.png").write_bytes(b"png")
        staging = self.tmp / "command-example-staging"
        command = f"{sys.executable} {REPO_ROOT / 'adapters/source/command-example.py'}"
        rc, manifest = self.run_script(
            SOURCE_SCRIPT,
            "fetch",
            "--tool",
            "command",
            "--tool-name",
            "local-export",
            "--url",
            str(source),
            "--slug",
            "m1",
            "--out",
            str(staging),
            "--adapter-command",
            command,
        )
        self.assertEqual(rc, 0, manifest)
        self.assertTrue(manifest["ok"])
        self.assertEqual(manifest["prd_file"], "prd.md")
        self.assertEqual(manifest["prototype_dir"], "prototype")
        self.assertEqual(len(manifest["source_fingerprint"]), 64)

        repo, _, _ = self.make_input_repo()
        rc, dry = self.run_script(
            SOURCE_SCRIPT,
            "record-fingerprint",
            "--repo",
            str(repo),
            "--slug",
            "m1",
            "--manifest",
            str(staging / "manifest.json"),
        )
        self.assertEqual(rc, 0, dry)
        self.assertFalse(dry["mutated"])
        metadata_path = repo / "docs/spec/inputs/m1.json"
        before = json.loads(metadata_path.read_text(encoding="utf-8"))
        self.assertNotEqual(
            before["baseline"]["prototype"].get("source_fingerprint"),
            manifest["source_fingerprint"],
        )
        rc, written = self.run_script(
            SOURCE_SCRIPT,
            "record-fingerprint",
            "--repo",
            str(repo),
            "--slug",
            "m1",
            "--manifest",
            str(staging / "manifest.json"),
            "--confirm",
        )
        self.assertEqual(rc, 0, written)
        self.assertTrue(written["mutated"])
        after = json.loads(metadata_path.read_text(encoding="utf-8"))
        self.assertEqual(
            after["baseline"]["prototype"]["source_fingerprint"],
            manifest["source_fingerprint"],
        )

    def test_real_refresh_fixture_command_example_cwd_repo(self) -> None:
        repo = self.tmp / "refresh-repo"
        shutil.copytree(
            REPO_ROOT / "evals/workflow-behavior/fixtures/real-intake-refresh",
            repo,
        )
        before = (repo / "docs/spec/inputs/m1.json").read_bytes()
        command = f"{sys.executable} {REPO_ROOT / 'adapters/source/command-example.py'}"
        rc, payload = self.run_script(
            SOURCE_SCRIPT,
            "refresh",
            "--repo",
            str(repo),
            "--slug",
            "m1",
            "--adapter-command",
            command,
        )
        self.assertEqual(rc, 0, payload)
        self.assertTrue(payload["changed"])
        self.assertEqual(payload["changes"], ["source"])
        self.assertEqual(payload["action"], "change_propagation")
        self.assertFalse(payload["mutated"])
        self.assertEqual((repo / "docs/spec/inputs/m1.json").read_bytes(), before)

    def test_status_lists_sources_without_token(self) -> None:
        repo, _, _ = self.make_input_repo()
        env = dict(os.environ)
        env["FIGMA_TOKEN"] = "secret-token"
        rc, payload = self.run_script(
            SOURCE_SCRIPT, "status", "--repo", str(repo), env=env
        )
        self.assertEqual(rc, 0, payload)
        self.assertEqual(payload["inputs"][0]["slug"], "m1")
        self.assertEqual(
            payload["inputs"][0]["sources"][0]["source_url"],
            "https://example.test/prd/m1",
        )
        self.assertNotIn("secret-token", json.dumps(payload, ensure_ascii=False))

    def test_ui_spec_extract_proposal_from_css_and_tokens(self) -> None:
        proto = self.tmp / "prototype"
        (proto / "screens").mkdir(parents=True)
        (proto / "README.md").write_text(
            "# 原型基线（m1）\n\n- 来源工具：Figma\n- 来源版本：v2.0\n",
            encoding="utf-8",
        )
        (proto / "styles.css").write_text(
            ".btn-primary { color: #112233; font-family: Inter, sans-serif; font-size: 14px; "
            "border-radius: 8px; gap: 12px; background: #ffffff; }\n"
            ".card-item { padding: 16px; }\n",
            encoding="utf-8",
        )
        (proto / "design-tokens.json").write_text(
            json.dumps(
                {"color": {"primary": "#abcdef"}, "font": {"family": {"body": "Inter"}}}
            ),
            encoding="utf-8",
        )
        rc, payload = self.run_script(
            UI_SCRIPT, "propose", "--prototype-dir", str(proto), "--slug", "m1"
        )
        self.assertEqual(rc, 0, payload)
        self.assertTrue(payload["ok"])
        proposal = payload["proposal_markdown"]
        self.assertIn("#112233", proposal)
        self.assertIn("Inter", proposal)
        self.assertIn("8px", proposal)
        self.assertIn("待人工确认", proposal)
        self.assertFalse(payload["written_to_ui_spec"])
        self.assertTrue(payload["requires_human_confirmation"])

    def test_ui_spec_extract_from_repo_input_metadata(self) -> None:
        repo, _, proto = self.make_input_repo()
        (proto / "styles.css").write_text(
            ".btn { color: #123456; }\n", encoding="utf-8"
        )
        out = self.tmp / "ui-proposal.md"
        rc, payload = self.run_script(
            UI_SCRIPT,
            "propose",
            "--repo",
            str(repo),
            "--slug",
            "m1",
            "--out",
            str(out),
        )
        self.assertEqual(rc, 0, payload)
        self.assertEqual(payload["slug"], "m1")
        self.assertEqual(payload["source"]["tool"], "feishu")
        self.assertTrue(out.is_file())
        self.assertIn("#123456", out.read_text(encoding="utf-8"))

    def test_ui_spec_extract_refuses_direct_ui_spec_overwrite(self) -> None:
        proto = self.tmp / "prototype-refuse"
        proto.mkdir()
        (proto / "styles.css").write_text(".btn { color: #123456; }", encoding="utf-8")
        target = self.tmp / "docs/ui/UI规范.md"
        rc, payload = self.run_script(
            UI_SCRIPT,
            "propose",
            "--prototype-dir",
            str(proto),
            "--slug",
            "m1",
            "--out",
            str(target),
        )
        self.assertNotEqual(rc, 0)
        self.assertEqual(payload["error"]["code"], "UI_SPEC_WRITE_FORBIDDEN")
        self.assertFalse(target.exists())

    def test_ui_spec_extract_image_only_notes_manual_review(self) -> None:
        proto = self.tmp / "prototype-images"
        (proto / "screens").mkdir(parents=True)
        (proto / "screens/S-01.png").write_bytes(b"png")
        rc, payload = self.run_script(
            UI_SCRIPT, "propose", "--prototype-dir", str(proto), "--slug", "m1"
        )
        self.assertEqual(rc, 0, payload)
        self.assertIn(
            "未从 CSS/HTML/design tokens 提取到颜色", payload["proposal_markdown"]
        )
        self.assertIn("纯图片或截图", payload["proposal_markdown"])

    def test_backfill_generates_pending_draft_only(self) -> None:
        repo = self.tmp / "legacy-repo"
        repo.mkdir(parents=True, exist_ok=True)
        (repo / "团队成员目录.json").write_text(
            json.dumps(
                {
                    "schema": 1,
                    "members": [
                        {
                            "id": "zhangsan",
                            "name": "张三",
                            "team": "产品",
                            "capabilities": ["pm"],
                            "accounts": {},
                            "status": "active",
                        }
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        prd = repo / "docs/prd/2026-12-25-m1-prd.md"
        prd.parent.mkdir(parents=True)
        prd.write_text("# 旧 PRD\n", encoding="utf-8")
        proto = repo / "docs/prototype/2026-12-25-m1-prototype"
        proto.mkdir(parents=True)
        (proto / "README.md").write_text("# 旧原型\n", encoding="utf-8")
        rc, plan = self.run_script(BACKFILL_SCRIPT, "plan", "--repo", str(repo))
        self.assertEqual(rc, 0, plan)
        self.assertEqual(len(plan["drafts"]), 1)
        rc, dry = self.run_script(BACKFILL_SCRIPT, "apply", "--repo", str(repo))
        self.assertEqual(rc, 0, dry)
        self.assertFalse((repo / "docs/spec/inputs/m1.json").exists())
        rc, applied = self.run_script(
            BACKFILL_SCRIPT, "apply", "--repo", str(repo), "--confirm"
        )
        self.assertEqual(rc, 0, applied)
        self.assertTrue(applied["changed"])
        input_path = repo / "docs/spec/inputs/m1.json"
        data = json.loads(input_path.read_text(encoding="utf-8"))
        self.assertEqual(data["review"]["status"], "pending_changes")
        self.assertIsNone(data["acceptance"])
        self.assertIsNone(data["baseline"])
        self.assertTrue((repo / "docs/spec/inputs/m1-review.md").is_file())
        proc = subprocess.run(
            ["bash", str(INTAKE_VALIDATOR), str(input_path), str(repo)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        # rerun must not overwrite existing input
        rc, again = self.run_script(
            BACKFILL_SCRIPT, "apply", "--repo", str(repo), "--confirm"
        )
        self.assertEqual(rc, 0, again)
        self.assertFalse(again["changed"])

    def test_phase2_docs_exist(self) -> None:
        for rel in (
            "adapters/source/README.md",
            "adapters/source/figma.md",
            "adapters/source/command.md",
            "adapters/source/command-example.py",
        ):
            self.assertTrue((REPO_ROOT / rel).is_file(), rel)
        readme = (REPO_ROOT / "scripts/validate/README.md").read_text(encoding="utf-8")
        self.assertIn("intake-source.py", readme)
        self.assertIn("ui-spec-extract.py", readme)


if __name__ == "__main__":
    unittest.main()
