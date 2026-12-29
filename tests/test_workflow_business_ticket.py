#!/usr/bin/env python3
"""方案 A 多业务文档仓配置解析 + AI 工单拆解测试。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIG_SCRIPT = REPO_ROOT / "scripts" / "workflow_config.py"
TICKET_SCRIPT = REPO_ROOT / "scripts" / "ticket_ai.py"
QITEM_SCRIPT = (
    REPO_ROOT / "core/skills/phper666-teamflow-consensus-scan/scripts/qitem_local.py"
)


class BusinessFixture(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="workflow-business-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.write(
            "团队成员目录.json",
            json.dumps(
                {
                    "schema": 1,
                    "members": [
                        {
                            "id": "zhangsan",
                            "name": "张三",
                            "team": "产品",
                            "capabilities": ["pm"],
                            "accounts": {"jira": "zhangsan"},
                            "status": "active",
                        },
                        {
                            "id": "lisi",
                            "name": "李四",
                            "team": "后端",
                            "capabilities": ["be"],
                            "accounts": {"jira": "lisi"},
                            "status": "active",
                        },
                        {
                            "id": "wangwu",
                            "name": "王五",
                            "team": "前端",
                            "capabilities": ["fe"],
                            "accounts": {"jira": "wangwu"},
                            "status": "active",
                        },
                        {
                            "id": "zhaoliu",
                            "name": "赵六",
                            "team": "QA",
                            "capabilities": ["qa"],
                            "accounts": {"jira": "zhaoliu"},
                            "status": "active",
                        },
                    ],
                },
                ensure_ascii=False,
            ),
        )
        self.write(
            "workflow.config.json",
            json.dumps(
                {
                    "version": 1,
                    "members": "团队成员目录.json",
                    "businesses": {
                        "cxg": {
                            "display_name": "CXG",
                            "docs_root": "cxg",
                            "aliases": ["CXG"],
                            "owners": {"pm": "zhangsan"},
                            "code_repos": {
                                "be": "git@example/cxg-be",
                                "fe": "git@example/cxg-fe",
                            },
                        },
                        "saas-mall": {
                            "display_name": "SaaS 商城",
                            "docs_root": "saas-mall",
                            "aliases": ["SAAS"],
                            "code_repos": {"be": "git@example/saas-be"},
                        },
                        "internal": {
                            "display_name": "Internal",
                            "docs_root": "internal",
                            "aliases": ["INT"],
                        },
                    },
                },
                ensure_ascii=False,
            ),
        )
        self.write(
            "cxg/docs/spec/团队配置.md",
            "# 团队配置\n\n## 项目载体\n"
            "- platform: jira\n"
            '- ticket 载体: { idType: project_key, id: "CXG", site: "cxg.atlassian.net" }\n'
            '- q-item 载体: { idType: project_key, id: "CXG", site: "cxg.atlassian.net" }\n\n'
            "roles:\n"
            "  pm: [zhangsan]\n"
            "  be: [lisi]\n"
            "  fe: [wangwu]\n"
            "  qa: [zhaoliu]\n\n"
            "## 工单自动创建\n"
            "- product_ticket: confirm\n- subtasks: confirm\n- close_ticket: never\n\n"
            "## 代码仓本地路径\n"
            '- be: { local_path: "${BE_REPO_PATH}" }\n'
            '- fe: { local_path: "../cxg-fe" }\n',
        )
        self.write(
            "saas-mall/docs/spec/团队配置.md",
            "# 团队配置\n\n## 项目载体\n"
            "- platform: jira\n"
            '- ticket 载体: { idType: project_key, id: "SAAS" }\n'
            '- q-item 载体: { idType: project_key, id: "SAAS" }\n\n'
            "roles:\n"
            "  pm: [zhangsan]\n"
            "  be: [lisi]\n"
            "  fe: [wangwu]\n"
            "  qa: [zhaoliu]\n",
        )
        self.write(
            "internal/docs/spec/团队配置.md",
            "# 团队配置\n\n## 项目载体\n"
            "- platform: local-file\n"
            '- ticket 载体: { idType: local-file, id: "docs/spec/tickets" }\n'
            '- q-item 载体: { idType: local-file, id: "docs/spec/q-items" }\n\n'
            "roles:\n"
            "  pm: [zhangsan]\n"
            "  be: [lisi]\n"
            "  fe: [wangwu]\n"
            "  qa: [zhaoliu]\n\n"
            "## 工单自动创建\n"
            "- product_ticket: confirm\n- subtasks: confirm\n- close_ticket: never\n",
        )
        for business in ("cxg", "saas-mall", "internal"):
            for slug in ("m1", "m2", "coupon-m1"):
                self.write_input(
                    business,
                    "coupon",
                    slug,
                    owners={
                        "pm": "zhangsan",
                        "be": "lisi",
                        "fe": "wangwu",
                        "qa": "zhaoliu",
                    },
                )

    def write_input(
        self,
        business: str,
        module: str,
        slug: str,
        *,
        owners: dict,
        lead: str | None = None,
        workstreams: list | None = None,
        title: str = "优惠券",
    ) -> Path:
        import hashlib

        prd_rel = f"docs/prd/2026-12-25-{slug}-prd.md"
        prd_path = self.write(
            f"{business}/{prd_rel}", f"# {title}\n\n- {module}/{slug} 需求基线\n"
        )
        payload = {
            "schema": 2,
            "slug": slug,
            "module": module,
            "title": title,
            "source_mode": "external",
            "ui_impact": False,
            "review": {
                "required": False,
                "status": "not_required",
                "record": None,
                "round": 0,
            },
            "acceptance": {
                "accepted_by": "zhangsan",
                "confirmed_at": "2026-12-25T12:00:00Z",
                "confirmation_ref": "接入对话",
            },
            "owners": owners,
            "baseline": {
                "prd": {
                    "kind": "external",
                    "path": prd_rel,
                    "source_url": None,
                    "source_tool": "feishu",
                    "source_version": "v1.0",
                    "fetched_at": "2026-12-25T12:00:00Z",
                    "sha256": hashlib.sha256(prd_path.read_bytes()).hexdigest(),
                },
                "prototype": {
                    "status": "not_applicable",
                    "path": None,
                    "tool": "none",
                    "fetched_at": None,
                    "sha256": None,
                },
            },
            "updated_at": "2026-12-25T12:00:00Z",
        }
        if lead:
            payload["lead"] = lead
        if workstreams:
            payload["workstreams"] = workstreams
        return self.write(
            f"{business}/docs/spec/inputs/{slug}.json",
            json.dumps(payload, ensure_ascii=False, indent=2),
        )

    def write(self, rel: str, content: str) -> Path:
        path = self.tmp / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def run_cmd(self, script: Path, *args: str) -> tuple[int, dict]:
        proc = subprocess.run(
            [sys.executable, str(script), *args],
            capture_output=True,
            text=True,
        )
        return proc.returncode, json.loads(proc.stdout)


class WorkflowConfigTests(BusinessFixture):
    def resolve(self, *args: str) -> tuple[int, dict]:
        return self.run_cmd(CONFIG_SCRIPT, "resolve", "--repo", str(self.tmp), *args)

    def test_resolve_by_business_alias_and_ticket_key(self) -> None:
        code, data = self.resolve("--business", "CXG")
        self.assertEqual(code, 0, data)
        self.assertEqual(data["business_id"], "cxg")
        self.assertEqual(data["team_config"]["platform"], "jira")
        self.assertEqual(data["team_config"]["ticket"]["id"], "CXG")
        self.assertEqual(data["team_config"]["ticket"]["site"], "cxg.atlassian.net")
        self.assertEqual(data["team_config"]["q_item"]["id"], "CXG")
        self.assertEqual(
            data["team_config"]["ticket_automation"]["close_ticket"], "never"
        )
        self.assertEqual(
            data["team_config"]["code_repos"],
            {
                "be": {"local_path": "${BE_REPO_PATH}"},
                "fe": {"local_path": "../cxg-fe"},
            },
        )

        code, data = self.resolve("--business", "saas-mall")
        self.assertEqual(code, 0)
        self.assertEqual(data["team_config"]["ticket"]["id"], "SAAS")

        code, data = self.resolve("--ticket-key", "CXG-123")
        self.assertEqual(code, 0)
        self.assertEqual(data["business_id"], "cxg")
        code, data = self.resolve(
            "--ticket-key", "https://x.atlassian.net/browse/SAAS-9"
        )
        self.assertEqual(code, 0)
        self.assertEqual(data["business_id"], "saas-mall")
        self.assertEqual(data["team_config"]["code_repos"], {})

        code, data = self.resolve("--business", "internal")
        self.assertEqual(code, 0)
        self.assertEqual(data["team_config"]["ticket"]["id"], "docs/spec/tickets")
        self.assertEqual(data["team_config"]["q_item"]["id"], "docs/spec/q-items")

    def test_resolve_rejects_missing_or_mismatched_business(self) -> None:
        code, data = self.resolve()
        self.assertEqual(code, 2)
        self.assertEqual(data["error"], "BUSINESS_REQUIRED")
        code, data = self.resolve("--business", "internal", "--ticket-key", "CXG-1")
        self.assertEqual(code, 2)
        self.assertEqual(data["error"], "BUSINESS_MISMATCH")
        code, data = self.resolve("--business", "unknown")
        self.assertEqual(code, 2)
        self.assertEqual(data["error"], "UNKNOWN_BUSINESS")

    def test_validate_registry_and_invalid_policy(self) -> None:
        code, data = self.run_cmd(CONFIG_SCRIPT, "validate", "--repo", str(self.tmp))
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])
        self.assertEqual(data["businesses"], ["cxg", "internal", "saas-mall"])
        bad = self.write(
            "internal/docs/spec/团队配置.md",
            (self.tmp / "internal/docs/spec/团队配置.md")
            .read_text(encoding="utf-8")
            .replace("close_ticket: never", "close_ticket: auto"),
        )
        self.assertIsNotNone(bad)
        code, data = self.run_cmd(CONFIG_SCRIPT, "validate", "--repo", str(self.tmp))
        self.assertEqual(code, 1)
        self.assertIn("INVALID_TICKET_POLICY", {v["code"] for v in data["violations"]})

    def test_validate_input_ticket_mapping(self) -> None:
        path = self.tmp / "internal/docs/spec/inputs/coupon-m1.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["ticket"] = {
            "platform": "local-file",
            "canonical_ref": "T-001",
            "short_id": "T-001",
            "url": "docs/spec/tickets/T-001.md",
        }
        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        code, out = self.run_cmd(CONFIG_SCRIPT, "validate", "--repo", str(self.tmp))
        self.assertEqual(code, 0, out)
        data["ticket"] = {
            "platform": "jira",
            "canonical_ref": "T-001",
            "short_id": "T-001",
            "url": "https://jira/T-001",
        }
        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        code, out = self.run_cmd(CONFIG_SCRIPT, "validate", "--repo", str(self.tmp))
        self.assertEqual(code, 1, out)
        self.assertIn(
            "TICKET_PLATFORM_MISMATCH", {v["code"] for v in out["violations"]}
        )


class TicketAiTests(BusinessFixture):
    def plan(self, *args: str) -> tuple[int, dict]:
        return self.run_cmd(TICKET_SCRIPT, "plan", "--repo", str(self.tmp), *args)

    def apply(self, *args: str) -> tuple[int, dict]:
        return self.run_cmd(TICKET_SCRIPT, "apply", "--repo", str(self.tmp), *args)

    def test_local_file_create_with_confirm_and_idempotent_reuse(self) -> None:
        common = [
            "--business",
            "internal",
            "--module",
            "coupon",
            "--slug",
            "coupon-m1",
            "--title",
            "优惠券自动选券",
            "--design",
            "docs/design/T-001-design.md",
            "--contract",
            "docs/api/t-001-api-contract.md",
            "--qa",
            "docs/qa/T-001-test-cases.md",
        ]
        code, plan = self.plan(*common)
        self.assertEqual(code, 0, plan)
        self.assertEqual(plan["mode"], "preview")
        self.assertEqual(plan["parent_ticket"], "T-internal-001")
        self.assertTrue(plan["product_needs_create"])
        self.assertEqual([s["role"] for s in plan["subtrees"]], ["BE", "FE", "QA"])
        self.assertEqual(
            [s["action"] for s in plan["subtrees"]], ["create", "create", "create"]
        )
        self.assertTrue(plan["requires_confirmation"])

        code, blocked = self.apply(*common)
        self.assertEqual(code, 1)
        self.assertEqual(blocked["error"], "CONFIRM_REQUIRED")
        self.assertFalse((self.tmp / "internal/docs/spec/tickets").exists())

        code, applied = self.apply(*common, "--confirm")
        self.assertEqual(code, 0, applied)
        self.assertEqual(applied["mode"], "applied")
        self.assertEqual(len(applied["created"]), 4)
        self.assertTrue(all(r["ok"] for r in applied["readback"]))
        tickets = sorted((self.tmp / "internal/docs/spec/tickets").glob("T-*.md"))
        self.assertEqual(
            [p.name for p in tickets],
            [
                "T-internal-001.md",
                "T-internal-002.md",
                "T-internal-003.md",
                "T-internal-004.md",
            ],
        )
        product = tickets[0].read_text(encoding="utf-8")
        self.assertIn("[T-internal-001][coupon][coupon-m1] 优惠券自动选券", product)
        self.assertIn("- 类型：Story", product)
        self.assertIn("- 父 ticket：—", product)
        self.assertIn("- 负责人：张三", product)
        be = tickets[1].read_text(encoding="utf-8")
        self.assertIn("- 类型：Subtask", be)
        self.assertIn("- 角色：BE", be)
        self.assertIn("- 父 ticket：T-internal-001", be)
        self.assertIn("- 负责人：李四", be)
        self.assertIn("docs/design/T-001-design.md", be)
        mapping = json.loads(
            (self.tmp / "internal/docs/spec/inputs/coupon-m1.json").read_text(
                encoding="utf-8"
            )
        )["ticket"]
        self.assertEqual(mapping["platform"], "local-file")
        self.assertEqual(mapping["canonical_ref"], "T-internal-001")
        self.assertEqual(mapping["short_id"], "T-internal-001")
        self.assertEqual(mapping["url"], "docs/spec/tickets/T-internal-001.md")
        self.assertEqual(applied["ticket_mapping"], mapping)

        code, again = self.apply(*common)
        self.assertEqual(code, 0, again)
        self.assertEqual(again["created"], [])
        self.assertEqual(len(again["subtrees"]), 3)
        self.assertTrue(all(s["action"] == "reuse" for s in again["subtrees"]))

    def test_local_file_parent_existing_and_auto_policy(self) -> None:
        internal_config = self.tmp / "internal/docs/spec/团队配置.md"
        base = internal_config.read_text(encoding="utf-8")
        visible = self.write(
            "internal/docs/spec/tickets/T-internal-010.md",
            "# [T-internal-010][coupon][legacy] 已有产品故事\n\n"
            "- 编号：T-internal-010\n- 标题：已有产品故事\n- 类型：Story\n- 角色：PM\n"
            "- 父 ticket：—\n- 模块：coupon\n- 需求标识：legacy\n- 状态：Todo\n"
            "- 负责人：张三\n\n## Description\n",
        )
        self.assertTrue(visible.is_file())
        code, blocked = self.apply(
            "--business",
            "internal",
            "--parent",
            "T-internal-010",
            "--module",
            "coupon",
            "--slug",
            "m2",
            "--title",
            "二期改版",
        )
        self.assertEqual(code, 1)
        self.assertEqual(blocked["error"], "CONFIRM_REQUIRED")
        # 子任务 auto 策略：无需 --confirm
        internal_config.write_text(
            base.replace("- subtasks: confirm", "- subtasks: auto"), encoding="utf-8"
        )
        code, applied = self.apply(
            "--business",
            "internal",
            "--parent",
            "T-internal-010",
            "--module",
            "coupon",
            "--slug",
            "m2",
            "--title",
            "二期改版",
        )
        self.assertEqual(code, 0, applied)
        self.assertFalse(applied["product_needs_create"])
        self.assertEqual(len(applied["created"]), 3)
        self.assertTrue(all(c["kind"] == "subtask" for c in applied["created"]))
        self.assertTrue(
            all(c["key"].startswith("T-internal-") for c in applied["created"])
        )

    def test_jira_business_plan_and_parent_whitelist(self) -> None:
        code, plan = self.plan(
            "--business",
            "cxg",
            "--parent",
            "CXG-100",
            "--module",
            "coupon",
            "--slug",
            "m1",
            "--title",
            "优惠券",
        )
        self.assertEqual(code, 0, plan)
        self.assertEqual(plan["carrier"]["platform"], "jira")
        self.assertEqual(plan["carrier"]["ticket"]["id"], "CXG")
        self.assertEqual(plan["parent_ticket"], "CXG-100")
        self.assertFalse(plan["product_needs_create"])
        self.assertEqual(
            [o["target"]["id"] for o in plan["operations"]], ["CXG", "CXG", "CXG"]
        )
        self.assertTrue(all(o["parent"] == "CXG-100" for o in plan["operations"]))
        self.assertTrue(
            all(o["fields"]["projectKey"] == "CXG" for o in plan["operations"])
        )
        self.assertEqual(plan["target"]["business"], "cxg")
        self.assertEqual(plan["target"]["site"], "cxg.atlassian.net")
        self.assertEqual(plan["target"]["project_key"], "CXG")
        self.assertEqual(plan["target"]["q_item"]["id"], "CXG")

        code, bad = self.plan(
            "--business",
            "cxg",
            "--parent",
            "SAAS-100",
            "--module",
            "coupon",
            "--slug",
            "m1",
            "--title",
            "优惠券",
        )
        self.assertEqual(code, 1)
        self.assertEqual(bad["error"], "TARGET_PROJECT_MISMATCH")

        code, bad = self.plan(
            "--business",
            "saas-mall",
            "--parent",
            "CXG-100",
            "--module",
            "coupon",
            "--slug",
            "m1",
            "--title",
            "优惠券",
        )
        self.assertEqual(code, 1)
        self.assertEqual(bad["error"], "TARGET_PROJECT_MISMATCH")

        # 无 parent 时产品 ticket + 子任务都由业务配置目标创建，子任务 depends_on 产品
        code, plan = self.plan(
            "--business",
            "saas-mall",
            "--module",
            "coupon",
            "--slug",
            "m1",
            "--title",
            "优惠券",
        )
        self.assertEqual(code, 0, plan)
        self.assertEqual(plan["carrier"]["ticket"]["id"], "SAAS")
        self.assertTrue(plan["product_needs_create"])
        self.assertEqual(plan["operations"][0]["kind"], "product_ticket")
        self.assertEqual(plan["operations"][1]["parent_from_operation"], 0)
        self.assertTrue(all(o["target"]["id"] == "SAAS" for o in plan["operations"]))

    def test_jira_apply_requires_adapter_command_or_uses_it(self) -> None:
        base = [
            "--business",
            "cxg",
            "--module",
            "coupon",
            "--slug",
            "m1",
            "--title",
            "优惠券",
            "--confirm",
        ]
        code, data = self.apply(*base)
        self.assertEqual(code, 1)
        self.assertFalse(data["ok"])
        self.assertEqual(data["error"], "ADAPTER_COMMAND_REQUIRED")
        self.assertTrue(data["operations"])

        adapter = self.tmp / "fake_adapter.py"
        state = self.tmp / "adapter-state.json"
        adapter.write_text(
            "import json,sys\n"
            "from pathlib import Path\n"
            f"state=Path({str(state)!r})\n"
            "op=json.loads(sys.stdin.read())\n"
            "data=json.loads(state.read_text()) if state.exists() else {'items':[],'next':100}\n"
            "if op['action']=='listItems':\n"
            "  print(json.dumps({'ok':True,'items':data['items']}))\n"
            "elif op['action']=='createItem':\n"
            "  n=data['next']; data['next']+=1; key=f'CXG-{n}'\n"
            "  if op['kind']=='product_ticket':\n"
            "    item={'key':key,'kind':'product_ticket','module':'coupon','slug':'m1','role':'PM','parent':None}\n"
            "  else:\n"
            "    item={'key':key,'kind':'subtask','module':'coupon','slug':'m1','role':op['role'],'parent':op.get('parent')}\n"
            "  item['url']='https://jira/'+key\n"
            "  data['items'].append(item); state.write_text(json.dumps(data))\n"
            "  print(json.dumps({'ok':True,'key':key,'url':item['url']}))\n"
            "elif op['action']=='readItem':\n"
            "  item=next((i for i in data['items'] if i['key']==op['key']), None)\n"
            "  print(json.dumps({'ok':True,'item':item or {'key':op['key']}}))\n",
            encoding="utf-8",
        )
        cmd = f"{sys.executable} {adapter}"
        code, data = self.apply(*base, "--adapter-command", cmd)
        self.assertEqual(code, 0, data)
        self.assertEqual(data["mode"], "applied")
        self.assertEqual(
            [c["key"] for c in data["created"]],
            ["CXG-100", "CXG-101", "CXG-102", "CXG-103"],
        )
        self.assertTrue(all(r["ok"] for r in data["readback"]))
        mapping = json.loads(
            (self.tmp / "cxg/docs/spec/inputs/m1.json").read_text(encoding="utf-8")
        )["ticket"]
        self.assertEqual(
            mapping,
            {
                "platform": "jira",
                "canonical_ref": "CXG-100",
                "short_id": "CXG-100",
                "url": "https://jira/CXG-100",
            },
        )
        self.assertEqual(data["ticket_mapping"], mapping)

        # 重复执行：listItems 读到已有产品/子任务 -> 全部复用，不重复建单
        code, again = self.apply(*base, "--adapter-command", cmd)
        self.assertEqual(code, 0, again)
        self.assertEqual(again["mode"], "applied")
        self.assertEqual(again["created"], [])
        self.assertEqual(again["operations"], [])
        self.assertEqual(
            sorted(r["key"] for r in again["reused"]),
            ["CXG-100", "CXG-101", "CXG-102", "CXG-103"],
        )

    def test_qitem_local_resolves_business_qitem_target_and_prefix(self) -> None:
        common = [
            "--module",
            "coupon",
            "--req",
            "m1",
            "--view",
            "BE",
            "--answer-role",
            "PM",
            "--title",
            "优惠券问题",
            "--question",
            "待确认问题",
            "--consensus-version",
            "v1.0",
        ]
        # CXG 为 jira 载体，local-file CLI 必须拒绝
        code, data = self.run_cmd(
            QITEM_SCRIPT,
            "--repo",
            str(self.tmp),
            "--business",
            "CXG",
            "create",
            *common,
        )
        self.assertEqual(code, 1)
        self.assertIn("Q_ITEM_NOT_LOCAL", data["error"])

        # internal 的 q-item 载体目录可自定义；自动前缀 Q-internal-001
        cfg = self.tmp / "internal/docs/spec/团队配置.md"
        cfg.write_text(
            cfg.read_text(encoding="utf-8").replace(
                'id: "docs/spec/q-items"', 'id: "custom/qitems"'
            ),
            encoding="utf-8",
        )
        code, data = self.run_cmd(
            QITEM_SCRIPT,
            "--repo",
            str(self.tmp),
            "--business",
            "internal",
            "create",
            *common,
        )
        self.assertEqual(code, 0, data)
        self.assertEqual(data["id"], "Q-internal-001")
        target = self.tmp / "internal/custom/qitems/Q-internal-001.md"
        self.assertTrue(target.is_file())
        self.assertIn(
            "Q-internal-001",
            self.tmp.joinpath("internal/custom/qitems/Q-internal-001.md").read_text(
                encoding="utf-8"
            ),
        )

    def test_jira_readback_mismatch_and_list_wrong_project_rejected(self) -> None:
        base = [
            "--business",
            "cxg",
            "--module",
            "coupon",
            "--slug",
            "m1",
            "--title",
            "优惠券",
            "--confirm",
        ]
        bad_read = self.tmp / "bad_read_adapter.py"
        bad_read.write_text(
            "import json,sys\n"
            "op=json.loads(sys.stdin.read())\n"
            "if op['action']=='listItems':\n"
            "  print(json.dumps({'ok':True,'items':[]}))\n"
            "elif op['action']=='createItem':\n"
            "  print(json.dumps({'ok':True,'key':'CXG-100','url':'https://jira/CXG-100'}))\n"
            "else:\n"
            "  print(json.dumps({'ok':True,'item':{'key':'CXG-999','parent':None}}))\n",
            encoding="utf-8",
        )
        code, data = self.apply(
            *base, "--adapter-command", f"{sys.executable} {bad_read}"
        )
        self.assertEqual(code, 1)
        self.assertEqual(data["error"], "READBACK_MISMATCH")

        wrong_list = self.tmp / "wrong_list_adapter.py"
        wrong_list.write_text(
            "import json,sys\n"
            "op=json.loads(sys.stdin.read())\n"
            "print(json.dumps({'ok':True,'items':[{'key':'OTHER-1','kind':'product_ticket','module':'coupon','slug':'m1'}]}))\n",
            encoding="utf-8",
        )
        code, data = self.apply(
            *base, "--adapter-command", f"{sys.executable} {wrong_list}"
        )
        self.assertEqual(code, 1)
        self.assertEqual(data["error"], "TARGET_PROJECT_MISMATCH")

    def test_invalid_adapter_result_or_wrong_project_rejected(self) -> None:
        adapter = self.tmp / "wrong_adapter.py"
        adapter.write_text(
            "import json,sys\n"
            "op=json.loads(sys.stdin.read())\n"
            "if op['action']=='listItems':\n"
            "  print(json.dumps({'ok':True,'items':[]}))\n"
            "else:\n"
            "  print(json.dumps({'ok':True,'key':'OTHER-1','url':'x'}))\n",
            encoding="utf-8",
        )
        code, data = self.apply(
            "--business",
            "cxg",
            "--module",
            "coupon",
            "--slug",
            "m1",
            "--title",
            "优惠券",
            "--confirm",
            "--adapter-command",
            f"{sys.executable} {adapter}",
        )
        self.assertEqual(code, 1)
        self.assertEqual(data["error"], "CREATED_TARGET_MISMATCH")

    def status(self, *args: str) -> tuple[int, dict]:
        return self.run_cmd(TICKET_SCRIPT, "status", "--repo", str(self.tmp), *args)

    def test_local_file_status_update_requires_confirm_and_reads_back(self) -> None:
        common = [
            "--business",
            "internal",
            "--module",
            "coupon",
            "--slug",
            "coupon-m1",
            "--title",
            "优惠券自动选券",
        ]
        code, applied = self.apply(*common, "--confirm")
        self.assertEqual(code, 0, applied)
        code, blocked = self.status(
            "--business",
            "internal",
            "--ticket-key",
            "T-internal-002",
            "--status",
            "Verify",
        )
        self.assertEqual(code, 1)
        self.assertEqual(blocked["error"], "CONFIRM_REQUIRED")
        code, updated = self.status(
            "--business",
            "internal",
            "--ticket-key",
            "T-internal-002",
            "--status",
            "Verify",
            "--confirm",
            "--note",
            "交付核验通过",
        )
        self.assertEqual(code, 0, updated)
        self.assertEqual(updated["mode"], "updated")
        self.assertEqual(updated["to"], "Verify")
        text = (self.tmp / "internal/docs/spec/tickets/T-internal-002.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("- 状态：Verify", text)
        self.assertIn("状态变更：Todo → Verify", text)
        self.assertIn("交付核验通过", text)
        code, noop = self.status(
            "--business",
            "internal",
            "--ticket-key",
            "T-internal-002",
            "--status",
            "Verify",
            "--confirm",
        )
        self.assertEqual(code, 0, noop)
        self.assertEqual(noop["mode"], "noop")
        code, missing = self.status(
            "--business",
            "internal",
            "--ticket-key",
            "T-internal-999",
            "--status",
            "Done",
            "--confirm",
        )
        self.assertEqual(code, 1)
        self.assertEqual(missing["error"], "TICKET_NOT_FOUND")

    def test_local_file_status_done_requires_verify_and_note(self) -> None:
        common = [
            "--business",
            "internal",
            "--module",
            "coupon",
            "--slug",
            "coupon-m1",
            "--title",
            "优惠券自动选券",
        ]
        code, applied = self.apply(*common, "--confirm")
        self.assertEqual(code, 0, applied)
        # Todo -> Done 不允许（必须先经核验进入 Verify）
        code, early = self.status(
            "--business",
            "internal",
            "--ticket-key",
            "T-internal-002",
            "--status",
            "Done",
            "--confirm",
            "--note",
            "上线验收通过",
        )
        self.assertEqual(code, 1)
        self.assertEqual(early["error"], "INVALID_STATUS_TRANSITION")
        # Todo -> Verify 允许，但 Verify -> Done 必须带验收 note
        code, to_verify = self.status(
            "--business",
            "internal",
            "--ticket-key",
            "T-internal-002",
            "--status",
            "Verify",
            "--confirm",
            "--note",
            "交付就绪",
        )
        self.assertEqual(code, 0, to_verify)
        code, no_note = self.status(
            "--business",
            "internal",
            "--ticket-key",
            "T-internal-002",
            "--status",
            "Done",
            "--confirm",
        )
        self.assertEqual(code, 1)
        self.assertEqual(no_note["error"], "NOTE_REQUIRED")
        code, done = self.status(
            "--business",
            "internal",
            "--ticket-key",
            "T-internal-002",
            "--status",
            "Done",
            "--confirm",
            "--note",
            "上线验收通过",
        )
        self.assertEqual(code, 0, done)
        self.assertEqual(done["from"], "Verify")
        self.assertEqual(done["to"], "Done")
        text = (self.tmp / "internal/docs/spec/tickets/T-internal-002.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("- 状态：Done", text)
        self.assertIn("Verify → Done", text)
        self.assertIn("上线验收通过", text)


if __name__ == "__main__":
    unittest.main()
