#!/usr/bin/env python3
"""schema v2 真实场景验收（全链路脚本级，不做 mock 逻辑；每场景独立真实文档仓/副本）。

覆盖场景：
1. 多成员 + 多平台账号解析（jira / tapd / local-file）
2. 一份 PRD 多 slug 章节切片（shared，不复制 PRD）
3. 同模块多次迭代（parent 关联 / 禁止自指）
4. 不跨团队标准单开发 local-file 全流程（产品票 + BE/FE/QA + 幂等 + 状态流转）
5. 同角色多人 lead + workstreams 拆票（含校验错误码）
6. 跨团队：同项目跨组（workstreams）与跨项目跨服务 A+B（parent/cross_team/边界）
7. 平台账号映射与缺账号阻断（MISSING_PLATFORM_ACCOUNT）
8. 换人 sync-assignees 只改未完成（已完成保留历史 + 预览/确认/回读）
9. Bug 归属候选提议 + 确认 + 指派（local-file 与外部载体载荷）
10. 离职 status=left 拦截新分配 + impact 引用清单
11. 旧格式硬拒绝（LEGACY_TEAM_CONFIG / INTAKE_SCHEMA / LEGACY_FIELD）
12. 两台电脑共享仓库真实 git 流程（apply → push → pull → 改负责人 sync → push → pull）
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = REPO_ROOT / "scripts"
WORKFLOW_CONFIG = SCRIPTS / "workflow_config.py"
TICKET_AI = SCRIPTS / "ticket_ai.py"
BUG_ASSIGN = SCRIPTS / "bug_assign.py"
VALIDATE_INTAKE = SCRIPTS / "validate/validate-intake.sh"
NOW = "2026-12-28T10:00:00Z"

MEMBERS = [
    ("zhangsan", "张三", "产品", ["pm"], {"jira": "zhangsan-jira", "tapd": "zhangsan-tapd", "feishu": "ou_zhangsan"}, "active"),
    ("lisi", "李四", "后端", ["be"], {"jira": "lisi-jira", "tapd": "lisi-tapd", "feishu": "ou_lisi"}, "active"),
    ("wangwu", "王五", "后端", ["be"], {"jira": "wangwu-jira", "tapd": "wangwu-tapd"}, "active"),
    ("zhaowei", "赵伟", "前端", ["fe"], {"jira": "zhaowei-jira", "tapd": "zhaowei-tapd", "feishu": "ou_zhaowei"}, "active"),
    ("zhaoliu", "赵六", "QA", ["qa"], {"jira": "zhaoliu-jira", "tapd": "zhaoliu-tapd"}, "active"),
    ("sunqi", "孙七", "后端", ["be"], {"jira": "sunqi-jira", "tapd": "sunqi-tapd"}, "active"),
    ("xiaoming", "小明", "后端", ["be"], {"jira": "xiaoming-jira", "tapd": "xiaoming-tapd"}, "active"),
    ("xiaoli", "小丽", "QA", ["qa"], {"jira": "xiaoli-jira", "tapd": "xiaoli-tapd"}, "active"),
    ("qianba", "钱八", "后端", ["be"], {"tapd": "qianba-tapd"}, "active"),
    ("laowang", "老王", "后端", ["be"], {"jira": "laowang-jira"}, "left"),
]

TEAM_CONFIGS = {
    "cxg": {
        "platform": "jira",
        "ticket_id_type": "project_key",
        "ticket_id": "CXG",
        "site": "cxg.atlassian.net",
        "roles": {
            "pm": "[zhangsan]",
            "be": "[lisi, wangwu]",
            "fe": "[zhaowei]",
            "qa": "[zhaoliu]",
        },
    },
    "saas-mall": {
        "platform": "tapd",
        "ticket_id_type": "project_key",
        "ticket_id": "SAAS",
        "site": "www.tapd.cn",
        "roles": {
            "pm": "[zhangsan]",
            "be": "[sunqi]",
            "fe": "[zhaowei]",
            "qa": "[zhaoliu]",
        },
    },
    "internal": {
        "platform": "local-file",
        "ticket_id_type": "local-file",
        "ticket_id": "docs/spec/tickets",
        "site": "",
        "roles": {
            "pm": "[zhangsan]",
            "be": "[lisi, wangwu]",
            "fe": "[zhaowei]",
            "qa": "[zhaoliu]",
        },
    },
}


def run(script: Path, *args: str, cwd: Path | None = None, shell: bool = False) -> tuple[int, dict]:
    cmd = (
        ["bash", str(script), *args]
        if shell
        else [sys.executable, str(script), *args]
    )
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise AssertionError(
            f"non-json output rc={proc.returncode}: {proc.stdout}\n{proc.stderr}"
        )
    return proc.returncode, data


class SchemaAcceptanceBase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="schema-v2-accept-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.repo = self.tmp / "project-docs"
        self.repo.mkdir()
        self._seed_repo(self.repo)

    # ---------- 真实文档仓搭建 ----------
    def _seed_repo(self, root: Path) -> None:
        members = {
            "schema": 1,
            "members": [
                {
                    "id": mid,
                    "name": name,
                    "team": team,
                    "capabilities": caps,
                    "accounts": accounts,
                    "status": status,
                }
                for mid, name, team, caps, accounts, status in MEMBERS
            ],
        }
        self._write(root / "团队成员目录.json", json.dumps(members, ensure_ascii=False, indent=2))
        registry = {
            "version": 1,
            "members": "团队成员目录.json",
            "businesses": {
                key: {
                    "display_name": key.upper(),
                    "docs_root": key,
                    "aliases": [key.upper()],
                }
                for key in TEAM_CONFIGS
            },
        }
        registry["businesses"]["cxg"]["code_repos"] = {
            "be": "git@example/cxg-be.git",
            "fe": "git@example/cxg-fe.git",
        }
        self._write(root / "workflow.config.json", json.dumps(registry, ensure_ascii=False, indent=2))
        for key, cfg in TEAM_CONFIGS.items():
            lines = [
                f"# 团队配置（{key}）",
                "",
                "## 项目载体",
                f"- platform: {cfg['platform']}",
                f'- ticket 载体: {{ idType: {cfg["ticket_id_type"]}, id: "{cfg["ticket_id"]}"'
                + (f', site: "{cfg["site"]}" }}' if cfg["site"] else " }"),
                f'- q-item 载体: {{ idType: {cfg["ticket_id_type"]}, id: "{cfg["ticket_id"]}"'
                + (f', site: "{cfg["site"]}" }}' if cfg["site"] else " }"),
                "",
                "roles:",
                *[f"  {role}: {ids}" for role, ids in cfg["roles"].items()],
                "",
                "## 工单自动创建",
                "- product_ticket: confirm",
                "- subtasks: confirm",
                "- close_ticket: never",
                "",
                "## 代码仓本地路径",
                '- be: { remote: "git@example/cxg-be.git" }',
                '- fe: { remote: "git@example/cxg-fe.git" }',
            ]
            self._write(root / key / "docs/spec/团队配置.md", "\n".join(lines) + "\n")

    def _write(self, path: Path, text: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def add_prd(self, business: str, slug: str, name: str | None = None, title: str = "需求") -> str:
        filename = f"2026-12-28-{name or slug}-prd.md"
        rel = f"docs/prd/{filename}"
        self._write(self.repo / business / rel, f"# {title}\n\n- 业务基线 {business}/{slug}\n")
        return rel

    def add_input(
        self,
        business: str,
        slug: str,
        *,
        module: str = "order",
        owners: dict | None = None,
        lead: str | None = None,
        workstreams: list | None = None,
        cross_team: list | None = None,
        parent: dict | None = None,
        prd_kind: str = "external",
        prd_business: str | None = None,
        prd_sections: list | None = None,
        prd_name: str | None = None,
        title: str | None = None,
        accepted_by: str = "zhangsan",
    ) -> Path:
        owners = owners if owners is not None else {
            "pm": "zhangsan",
            "be": "lisi",
            "fe": "zhaowei",
            "qa": "zhaoliu",
        }
        if prd_kind == "shared" and prd_name:
            rel = f"docs/prd/2026-12-28-{prd_name}-prd.md"
            prd_path = self.repo / business / rel
            if not prd_path.is_file():
                self._write(prd_path, f"# {title or module}-{slug}\n\n- 共享 PRD\n")
        else:
            rel = self.add_prd(business, slug, name=prd_name, title=title or f"{module}-{slug}")
            prd_path = self.repo / business / rel
        prd_block: dict = {
            "kind": prd_kind,
            "path": rel,
            "source_url": None,
            "source_tool": "feishu",
            "source_version": "v1.0",
            "fetched_at": NOW,
            "sha256": hashlib.sha256(prd_path.read_bytes()).hexdigest(),
        }
        if prd_kind == "shared":
            prd_block["business"] = prd_business
            prd_block["sections"] = prd_sections or []
            prd_block["path"] = f"{prd_business}/{rel}"
        data = {
            "schema": 2,
            "slug": slug,
            "module": module,
            "title": title or f"{module}-{slug}",
            "source_mode": "external",
            "ui_impact": False,
            "review": {
                "required": False,
                "status": "not_required",
                "record": None,
                "round": 0,
            },
            "acceptance": {
                "accepted_by": accepted_by,
                "confirmed_at": NOW,
                "confirmation_ref": "验收对话",
            },
            "owners": owners,
            "baseline": {
                "prd": prd_block,
                "prototype": {
                    "status": "not_applicable",
                    "path": None,
                    "tool": "none",
                    "fetched_at": None,
                    "sha256": None,
                },
            },
            "updated_at": NOW,
        }
        if lead is not None:
            data["lead"] = lead
        if workstreams is not None:
            data["workstreams"] = workstreams
        if cross_team is not None:
            data["cross_team"] = cross_team
        if parent is not None:
            data["parent"] = parent
        return self._write(
            self.repo / business / f"docs/spec/inputs/{slug}.json",
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        )

    def validate(self) -> tuple[int, dict]:
        return run(WORKFLOW_CONFIG, "validate", "--repo", str(self.repo))

    def validate_intake(self, business: str, slug: str) -> tuple[int, dict]:
        target = self.repo / business / f"docs/spec/inputs/{slug}.json"
        return run(VALIDATE_INTAKE, str(target), str(self.repo), shell=True)

    def plan(self, business: str, slug: str, *extra: str, cwd: Path | None = None, repo: Path | None = None) -> tuple[int, dict]:
        return run(
            TICKET_AI,
            "plan",
            "--repo",
            str(repo or self.repo),
            "--business",
            business,
            "--module",
            "order",
            "--slug",
            slug,
            "--title",
            "订单下单",
            *extra,
            cwd=cwd,
        )

    def apply(self, business: str, slug: str, *extra: str, cwd: Path | None = None, repo: Path | None = None) -> tuple[int, dict]:
        return run(
            TICKET_AI,
            "apply",
            "--repo",
            str(repo or self.repo),
            "--business",
            business,
            "--module",
            "order",
            "--slug",
            slug,
            "--title",
            "订单下单",
            *extra,
            cwd=cwd,
        )

    def ticket_text(self, business: str, key: str) -> str:
        return (self.repo / business / f"docs/spec/tickets/{key}.md").read_text(encoding="utf-8")


class SchemaV2AcceptanceTests(SchemaAcceptanceBase):
    # 场景 1：多成员多平台账号
    def test_01_multi_platform_accounts_validation_and_resolution(self) -> None:
        self.add_input("cxg", "all-roles")
        self.add_input("saas-mall", "all-roles")
        code, data = self.validate()
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ok"])
        self.assertEqual(data["businesses"], ["cxg", "internal", "saas-mall"])

        code, cxg = run(WORKFLOW_CONFIG, "resolve", "--repo", str(self.repo), "--business", "CXG")
        self.assertEqual(code, 0, cxg)
        self.assertEqual(cxg["team_config"]["platform"], "jira")
        self.assertEqual(cxg["team_config"]["roles"]["be"], ["lisi", "wangwu"])
        self.assertEqual(cxg["team_config"]["roles"]["pm"], ["zhangsan"])
        self.assertEqual(cxg["members"]["zhangsan"]["accounts"]["jira"], "zhangsan-jira")
        self.assertEqual(cxg["members"]["zhangsan"]["accounts"]["tapd"], "zhangsan-tapd")

        code, saas_plan = self.plan("saas-mall", "all-roles")
        self.assertEqual(code, 0, saas_plan)
        fe_ops = [o for o in saas_plan["operations"] if o["role"] == "FE"]
        self.assertEqual(fe_ops[0]["fields"]["assignee"], "zhaowei-tapd")
        self.assertEqual(fe_ops[0]["fields"]["assigneeId"], "zhaowei-tapd")
        self.assertEqual(fe_ops[0]["fields"]["assigneeMemberId"], "zhaowei")

        code, cxg_plan = self.plan("cxg", "all-roles")
        self.assertEqual(code, 0, cxg_plan)
        fe_ops = [o for o in cxg_plan["operations"] if o["role"] == "FE"]
        self.assertEqual(fe_ops[0]["fields"]["assignee"], "zhaowei-jira")
        self.assertEqual(fe_ops[0]["fields"]["projectKey"], "CXG")
        self.assertIn("member:zhaowei", fe_ops[0]["fields"]["labels"])
        # 同一成员在不同平台解析到不同账号
        self.assertNotEqual(
            saas_plan["operations"][-1]["fields"]["assignee"],
            cxg_plan["operations"][-1]["fields"]["assignee"],
        )

    # 场景 2：一份 PRD 多 slug 切片
    def test_02_shared_prd_sliced_to_multiple_slugs(self) -> None:
        self.add_prd("cxg", "big-prd", name="big", title="大需求 PRD")
        self.add_input(
            "cxg",
            "slice-a",
            prd_kind="shared",
            prd_business="cxg",
            prd_sections=["2.1 下单", "2.2 库存"],
            prd_name="big",
        )
        self.add_input(
            "cxg",
            "slice-b",
            prd_kind="shared",
            prd_business="cxg",
            prd_sections=["3.1 支付"],
            prd_name="big",
        )
        code, data = self.validate()
        self.assertEqual(code, 0, data)
        prds = list((self.repo / "cxg/docs/prd").glob("*-prd.md"))
        self.assertEqual([p.name for p in prds], ["2026-12-28-big-prd.md"])

        # 缺 sections 拒绝
        bad_path = self.add_input(
            "cxg",
            "slice-c",
            prd_kind="shared",
            prd_business="cxg",
            prd_sections=[],
            prd_name="big",
        )
        code, bad = self.validate_intake("cxg", "slice-c")
        self.assertEqual(code, 1, bad)
        self.assertIn("INTAKE_PRD_SECTIONS", {v["code"] for v in bad["violations"]})
        bad_path.unlink()

    # 场景 3：同模块多次迭代
    def test_03_same_module_iterations_and_parent_rule(self) -> None:
        self.add_input("cxg", "order-m1")
        self.add_input("cxg", "order-m2", parent={"slug": "order-m1"})
        code, data = self.validate()
        self.assertEqual(code, 0, data)

        self.add_input("cxg", "order-self", parent={"slug": "order-self"})
        code, data = self.validate_intake("cxg", "order-self")
        self.assertEqual(code, 1)
        self.assertIn("INVALID_PARENT", {v["code"] for v in data["violations"]})

    # 场景 4：不跨团队标准单开发 local-file 全流程
    def test_04_single_dev_local_flow_all_roles(self) -> None:
        self.add_input(
            "internal",
            "coupon-m1",
            module="coupon",
            owners={"pm": "zhangsan", "be": "lisi", "fe": "zhaowei", "qa": "zhaoliu"},
        )
        code, plan = run(
            TICKET_AI, "plan", "--repo", str(self.repo), "--business", "internal",
            "--module", "coupon", "--slug", "coupon-m1", "--title", "优惠券",
        )
        self.assertEqual(code, 0, plan)
        self.assertEqual(plan["parent_ticket"], "T-internal-001")
        self.assertEqual([s["role"] for s in plan["subtrees"]], ["BE", "FE", "QA"])
        self.assertTrue(plan["requires_confirmation"])

        code, blocked = run(
            TICKET_AI, "apply", "--repo", str(self.repo), "--business", "internal",
            "--module", "coupon", "--slug", "coupon-m1", "--title", "优惠券",
        )
        self.assertEqual(code, 1)
        self.assertEqual(blocked["error"], "CONFIRM_REQUIRED")

        code, applied = run(
            TICKET_AI, "apply", "--repo", str(self.repo), "--business", "internal",
            "--module", "coupon", "--slug", "coupon-m1", "--title", "优惠券", "--confirm",
        )
        self.assertEqual(code, 0, applied)
        self.assertEqual(len(applied["created"]), 4)
        self.assertTrue(all(r["ok"] for r in applied["readback"]))
        product = self.ticket_text("internal", "T-internal-001")
        self.assertIn("- 负责人：张三", product)
        self.assertIn("- 负责人ID：zhangsan", product)
        self.assertIn("- 团队：internal", product)
        be = self.ticket_text("internal", "T-internal-002")
        self.assertIn("- 角色：BE", be)
        self.assertIn("- 负责人：李四", be)
        self.assertIn("- 负责人ID：lisi", be)
        self.assertIn("- 工作流：—", be)
        fe = self.ticket_text("internal", "T-internal-003")
        self.assertIn("- 负责人：赵伟", fe)
        self.assertEqual(self.ticket_text("internal", "T-internal-004").count("- 角色：QA"), 1)

        # 幂等重复 apply 全部复用
        code, again = run(
            TICKET_AI, "apply", "--repo", str(self.repo), "--business", "internal",
            "--module", "coupon", "--slug", "coupon-m1", "--title", "优惠券", "--confirm",
        )
        self.assertEqual(code, 0, again)
        self.assertEqual(again["created"], [])
        self.assertEqual([s["action"] for s in again["subtrees"]], ["reuse", "reuse", "reuse"])

        # 状态流转门禁
        code, bad_done = run(
            TICKET_AI, "status", "--repo", str(self.repo), "--business", "internal",
            "--ticket-key", "T-internal-002", "--status", "Done", "--confirm", "--note", "跳过核验",
        )
        self.assertEqual(code, 1)
        self.assertEqual(bad_done["error"], "INVALID_STATUS_TRANSITION")
        run(
            TICKET_AI, "status", "--repo", str(self.repo), "--business", "internal",
            "--ticket-key", "T-internal-002", "--status", "Verify", "--confirm", "--note", "交付就绪",
        )
        code, done = run(
            TICKET_AI, "status", "--repo", str(self.repo), "--business", "internal",
            "--ticket-key", "T-internal-002", "--status", "Done", "--confirm", "--note", "上线验收通过",
        )
        self.assertEqual(code, 0, done)

    # 场景 5：同角色多人 workstreams + lead
    def test_05_same_role_multi_workstreams_ticketing_and_validation(self) -> None:
        workstreams = [
            {"id": "order-api", "name": "下单接口", "scope": "创建订单接口", "owners": {"be": ["lisi"]}},
            {"id": "stock-api", "name": "扣库存接口", "scope": "库存扣减接口", "owners": {"be": ["wangwu"]}},
        ]
        self.add_input(
            "internal",
            "feat",
            owners={"pm": "zhangsan", "be": ["lisi", "wangwu"], "fe": "zhaowei", "qa": "zhaoliu"},
            lead="lisi",
            workstreams=workstreams,
        )
        code, data = self.validate()
        self.assertEqual(code, 0, data)

        code, plan = self.plan("internal", "feat")
        self.assertEqual(code, 0, plan)
        roles = [(s["role"], s.get("workstream"), s["assignee"], s["title"]) for s in plan["subtrees"]]
        self.assertEqual(
            roles,
            [
                ("BE", "order-api", "lisi", "[BE·李四][order-api] order-feat：下单接口"),
                ("BE", "stock-api", "wangwu", "[BE·王五][stock-api] order-feat：扣库存接口"),
                ("FE", "", "zhaowei", "[FE·赵伟] order-feat：订单下单"),
                ("QA", "", "zhaoliu", "[QA·赵六] order-feat：订单下单"),
            ],
        )
        code, applied = self.apply("internal", "feat", "--confirm")
        self.assertEqual(code, 0, applied)
        self.assertEqual(len(applied["created"]), 5)
        self.assertIn("- 工作流：order-api", self.ticket_text("internal", "T-internal-002"))
        self.assertIn("工作流：order-api（下单接口；范围：创建订单接口）", self.ticket_text("internal", "T-internal-002"))
        self.assertIn("- 负责人ID：wangwu", self.ticket_text("internal", "T-internal-003"))
        self.assertNotIn("工作流：", self.ticket_text("internal", "T-internal-004").split("## 1.")[0].replace("- 工作流：—", ""))

        # 缺 lead
        self.add_input(
            "internal", "no-lead",
            owners={"pm": "zhangsan", "be": ["lisi", "wangwu"]},
            workstreams=workstreams,
        )
        code, bad = self.validate_intake("internal", "no-lead")
        self.assertEqual(code, 1)
        self.assertIn("MISSING_LEAD", {v["code"] for v in bad["violations"]})

        # 缺 workstreams
        self.add_input(
            "internal", "no-ws",
            owners={"pm": "zhangsan", "be": ["lisi", "wangwu"]},
            lead="lisi",
        )
        code, bad = self.validate_intake("internal", "no-ws")
        self.assertEqual(code, 1)
        self.assertIn("MISSING_WORKSTREAMS", {v["code"] for v in bad["violations"]})

        # 有成员未覆盖分工
        self.add_input(
            "internal", "missing-cover",
            owners={"pm": "zhangsan", "be": ["lisi", "wangwu"]},
            lead="lisi",
            workstreams=[workstreams[0]],
        )
        code, bad = self.validate_intake("internal", "missing-cover")
        self.assertEqual(code, 1)
        self.assertIn("WORKSTREAM_MISSING_OWNER", {v["code"] for v in bad["violations"]})

        # 工作流负责人不在 owners
        self.add_input(
            "internal", "ws-not-owner",
            owners={"pm": "zhangsan", "be": ["lisi", "wangwu"]},
            lead="lisi",
            workstreams=[
                workstreams[0],
                {"id": "extra", "name": "额外", "scope": "x", "owners": {"be": ["sunqi"]}},
            ],
        )
        code, bad = self.validate_intake("internal", "ws-not-owner")
        self.assertEqual(code, 1)
        self.assertIn("WORKSTREAM_OWNER_NOT_IN_OWNERS", {v["code"] for v in bad["violations"]})
        # lead 不在 owners
        self.add_input(
            "internal", "bad-lead",
            owners={"pm": "zhangsan", "be": ["lisi", "wangwu"]},
            lead="zhaowei",
            workstreams=workstreams,
        )
        code, bad = self.validate_intake("internal", "bad-lead")
        self.assertEqual(code, 1)
        self.assertIn("INVALID_LEAD", {v["code"] for v in bad["violations"]})

    # 场景 6：跨团队（同项目跨组已由 05 覆盖；此处跨项目 A+B）
    def test_06_cross_project_a_plus_b_bidirectional_reference(self) -> None:
        self.add_input(
            "cxg",
            "cxg-order",
            owners={"pm": "zhangsan", "be": "lisi"},
            cross_team=[
                {
                    "business": "saas-mall",
                    "sub_slug": "mall-sync",
                    "role": "be",
                    "contact": "sunqi",
                    "our_contact": "lisi",
                    "scope": "库存同步接口（边界契约归提供方 saas-mall）",
                    "ticket": "SAAS-100",
                }
            ],
        )
        self.add_input(
            "saas-mall",
            "mall-sync",
            owners={"pm": "zhangsan", "be": "sunqi", "fe": "zhaowei"},
            parent={"business": "cxg", "slug": "cxg-order"},
        )
        code, data = self.validate()
        self.assertEqual(code, 0, data)

        code, a_plan = self.plan("cxg", "cxg-order")
        self.assertEqual(code, 0, a_plan)
        self.assertEqual([o["role"] for o in a_plan["operations"]], ["PM", "BE"])
        self.assertEqual(a_plan["operations"][1]["fields"]["assignee"], "lisi-jira")
        self.assertTrue(all(o["target"]["id"] == "CXG" for o in a_plan["operations"]))

        code, b_plan = self.plan("saas-mall", "mall-sync")
        self.assertEqual(code, 0, b_plan)
        self.assertEqual([o["role"] for o in b_plan["operations"]], ["PM", "BE", "FE"])
        self.assertEqual(b_plan["operations"][1]["fields"]["assignee"], "sunqi-tapd")
        self.assertTrue(all(o["target"]["id"] == "SAAS" for o in b_plan["operations"]))
        # B 只建 B 自己的票，不代建 A
        self.assertEqual({o["fields"]["team"] for o in b_plan["operations"]}, {"saas-mall"})

        # backup_contact 旧字段拒绝
        path = self.add_input(
            "cxg",
            "cxg-bad-cross",
            owners={"pm": "zhangsan", "be": "lisi"},
            cross_team=[
                {
                    "business": "saas-mall",
                    "sub_slug": "mall-sync",
                    "role": "be",
                    "contact": "sunqi",
                    "our_contact": "lisi",
                    "scope": "x",
                    "backup_contact": "wangwu",
                }
            ],
        )
        code, bad = self.validate_intake("cxg", "cxg-bad-cross")
        self.assertEqual(code, 1)
        self.assertIn("LEGACY_FIELD", {v["code"] for v in bad["violations"]})
        path.unlink()

        # 未登记业务拒绝
        path = self.add_input(
            "cxg",
            "cxg-unknown-biz",
            owners={"pm": "zhangsan", "be": "lisi"},
            cross_team=[
                {
                    "business": "ghost",
                    "sub_slug": "x",
                    "role": "be",
                    "contact": "lisi",
                    "our_contact": "lisi",
                    "scope": "x",
                }
            ],
        )
        code, bad = self.validate_intake("cxg", "cxg-unknown-biz")
        self.assertEqual(code, 1)
        self.assertIn("UNKNOWN_BUSINESS", {v["code"] for v in bad["violations"]})
        path.unlink()

    # 场景 7：平台账号映射与缺账号阻断
    def test_07_missing_platform_account_blocks_ticketing(self) -> None:
        self.add_input(
            "cxg",
            "no-jira-account",
            owners={"pm": "zhangsan", "be": "qianba"},
        )
        code, data = self.validate()
        self.assertEqual(code, 0, data)
        warns = {(w["code"], w.get("business")) for w in data["warnings"]}
        self.assertIn(("MISSING_PLATFORM_ACCOUNT", "cxg"), warns)

        code, plan = self.plan("cxg", "no-jira-account")
        self.assertEqual(code, 1, plan)
        self.assertEqual(plan["error"], "MISSING_PLATFORM_ACCOUNT")

        # 同成员在 tapd 业务有账号可正常拆票
        self.add_input(
            "saas-mall",
            "tapd-ok",
            owners={"pm": "zhangsan", "be": "qianba"},
        )
        code, plan = self.plan("saas-mall", "tapd-ok")
        self.assertEqual(code, 0, plan)
        self.assertEqual(plan["operations"][1]["fields"]["assignee"], "qianba-tapd")

    # 场景 8：换人 sync-assignees 只改未完成
    def test_08_owner_change_sync_only_updates_unfinished(self) -> None:
        self.add_input(
            "internal",
            "coupon-m1",
            owners={"pm": "zhangsan", "be": "lisi", "fe": "zhaowei", "qa": "zhaoliu"},
        )
        code, applied = self.apply("internal", "coupon-m1", "--confirm")
        self.assertEqual(code, 0, applied)
        # BE 子任务（T-internal-002）完成
        run(
            TICKET_AI, "status", "--repo", str(self.repo), "--business", "internal",
            "--ticket-key", "T-internal-002", "--status", "Verify", "--confirm", "--note", "交付就绪",
        )
        run(
            TICKET_AI, "status", "--repo", str(self.repo), "--business", "internal",
            "--ticket-key", "T-internal-002", "--status", "Done", "--confirm", "--note", "上线验收通过",
        )
        # 改负责人：BE -> xiaoming；QA -> xiaoli
        input_path = self.repo / "internal/docs/spec/inputs/coupon-m1.json"
        data = json.loads(input_path.read_text(encoding="utf-8"))
        data["owners"]["be"] = "xiaoming"
        data["owners"]["qa"] = "xiaoli"
        input_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

        code, preview = run(
            TICKET_AI, "apply", "--repo", str(self.repo), "--business", "internal",
            "--module", "order", "--slug", "coupon-m1", "--sync-assignees",
        )
        self.assertEqual(code, 0, preview)
        self.assertEqual(preview["mode"], "sync_preview")
        self.assertTrue(preview["requires_confirmation"])
        self.assertEqual([u["status"] for u in preview["skipped_done"]], ["Done"])
        self.assertEqual({u["role"] for u in preview["updated"]}, {"QA"})
        self.assertEqual(preview["updated"][0]["to"], "xiaoli")
        # 预览未写文件
        self.assertIn("- 负责人ID：zhaoliu", self.ticket_text("internal", "T-internal-004"))

        code, synced = run(
            TICKET_AI, "apply", "--repo", str(self.repo), "--business", "internal",
            "--module", "order", "--slug", "coupon-m1", "--sync-assignees", "--confirm",
        )
        self.assertEqual(code, 0, synced)
        self.assertEqual(synced["mode"], "sync_applied")
        self.assertIn("- 负责人ID：xiaoli", self.ticket_text("internal", "T-internal-004"))
        self.assertIn("- 负责人：小丽", self.ticket_text("internal", "T-internal-004"))
        # 已完成保留历史
        done_text = self.ticket_text("internal", "T-internal-002")
        self.assertIn("- 负责人ID：lisi", done_text)
        self.assertIn("- 负责人：李四", done_text)
        # FE 未变
        code, second = run(
            TICKET_AI, "apply", "--repo", str(self.repo), "--business", "internal",
            "--module", "order", "--slug", "coupon-m1", "--sync-assignees",
        )
        self.assertEqual(code, 0, second)
        self.assertEqual(second["updated"], [])

    # 场景 9：Bug 归属候选 + 确认 + 指派
    def test_09_bug_propose_confirm_and_assign(self) -> None:
        self.add_input(
            "internal",
            "coupon-m1",
            module="coupon",
            owners={"pm": "zhangsan", "be": ["lisi", "wangwu"], "fe": "zhaowei", "qa": "zhaoliu"},
            lead="lisi",
            workstreams=[
                {"id": "order-api", "name": "下单接口", "scope": "创建订单", "owners": {"be": ["lisi"]}},
                {"id": "stock-api", "name": "扣库存接口", "scope": "扣减库存", "owners": {"be": ["wangwu"]}},
            ],
        )
        code, applied = run(
            TICKET_AI, "apply", "--repo", str(self.repo), "--business", "internal",
            "--module", "coupon", "--slug", "coupon-m1", "--title", "优惠券", "--confirm",
        )
        self.assertEqual(code, 0, applied)

        # 需求内 bug：候选来自 inputs owners/workstreams（不自动指派）
        code, prop = run(
            BUG_ASSIGN, "propose", "--repo", str(self.repo), "--business", "internal",
            "--slug", "coupon-m1", "--role", "be", "--ticket-key", "T-internal-002",
        )
        self.assertEqual(code, 0, prop)
        self.assertTrue(prop["requires_confirmation"])
        self.assertEqual(prop["mode"], "proposal")
        members = {(c["member"], c["workstream"], c["source"]) for c in prop["candidates"]}
        self.assertIn(("lisi", "order-api", "inputs.workstreams"), members)
        self.assertIn(("wangwu", "stock-api", "inputs.workstreams"), members)
        # 同一成员只保留一次候选（workstream 优先）
        self.assertEqual(len(prop["candidates"]), 2)
        self.assertEqual(prop["current_assignee"], "lisi")

        # 独立 bug：候选来自团队角色名册
        code, roster = run(
            BUG_ASSIGN, "propose", "--repo", str(self.repo), "--business", "internal", "--role", "be",
        )
        self.assertEqual(code, 0, roster)
        self.assertEqual({c["member"] for c in roster["candidates"]}, {"lisi", "wangwu"})
        self.assertTrue(all(c["source"] == "team_config.roles" for c in roster["candidates"]))

        # 指派预览不写文件
        code, preview = run(
            BUG_ASSIGN, "assign", "--repo", str(self.repo), "--business", "internal",
            "--member", "wangwu", "--ticket-key", "T-internal-002",
        )
        self.assertEqual(code, 0, preview)
        self.assertTrue(preview["requires_confirmation"])
        self.assertIn("- 负责人ID：lisi", self.ticket_text("internal", "T-internal-002"))

        # 确认后落盘回读
        code, assigned = run(
            BUG_ASSIGN, "assign", "--repo", str(self.repo), "--business", "internal",
            "--member", "wangwu", "--ticket-key", "T-internal-002", "--confirm",
        )
        self.assertEqual(code, 0, assigned)
        self.assertEqual(assigned["mode"], "assigned")
        self.assertIn("- 负责人ID：wangwu", self.ticket_text("internal", "T-internal-002"))
        self.assertIn("- 负责人：王五", self.ticket_text("internal", "T-internal-002"))

        # 外部载体（jira）：预览载荷带平台账号；确认返回 adapter 载荷错误
        self.add_input(
            "cxg", "bug-ext",
            owners={"pm": "zhangsan", "be": "lisi"},
        )
        code, ext_preview = run(
            BUG_ASSIGN, "assign", "--repo", str(self.repo), "--business", "cxg",
            "--member", "lisi", "--ticket-key", "CXG-12",
        )
        self.assertEqual(code, 0, ext_preview)
        self.assertEqual(ext_preview["payload"]["fields"]["assignee"], "lisi-jira")
        self.assertEqual(ext_preview["payload"]["fields"]["assigneeMemberId"], "lisi")
        code, ext_confirm = run(
            BUG_ASSIGN, "assign", "--repo", str(self.repo), "--business", "cxg",
            "--member", "lisi", "--ticket-key", "CXG-12", "--confirm",
        )
        self.assertEqual(code, 1)
        self.assertEqual(ext_confirm["error"], "ASSIGN_ADAPTER_REQUIRED")

        # 离职成员禁止新分配（独立 bug 无需求也可用）
        self.add_input("internal", "bug-left", owners={"pm": "zhangsan", "be": "lisi"})
        code, left = run(
            BUG_ASSIGN, "assign", "--repo", str(self.repo), "--business", "internal",
            "--member", "laowang", "--ticket-key", "T-internal-002", "--confirm",
        )
        self.assertEqual(code, 1)
        self.assertEqual(left["error"], "MEMBER_LEFT")

    # 场景 10：离职 left 影响清单与拦截
    def test_10_left_member_impact_and_blocking(self) -> None:
        self.add_input(
            "internal",
            "coupon-m1",
            owners={"pm": "zhangsan", "be": "wangwu", "fe": "zhaowei", "qa": "zhaoliu"},
        )
        code, applied = self.apply("internal", "coupon-m1", "--confirm")
        self.assertEqual(code, 0, applied)
        # 标记 wangwu 离职
        members_path = self.repo / "团队成员目录.json"
        data = json.loads(members_path.read_text(encoding="utf-8"))
        for m in data["members"]:
            if m["id"] == "wangwu":
                m["status"] = "left"
        members_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

        code, report = self.validate()
        self.assertEqual(code, 1, report)
        codes = {v["code"] for v in report["violations"]}
        self.assertIn("MEMBER_LEFT", codes)

        code, impact = run(WORKFLOW_CONFIG, "impact", "--repo", str(self.repo), "--member", "wangwu")
        self.assertEqual(code, 0, impact)
        wheres = {r["where"] for r in impact["references"]}
        for expected in (
            "team_config.roles",
            "inputs.owners",
            "ticket.assignee",
        ):
            self.assertIn(expected, wheres)
        ticket_ref = next(r for r in impact["references"] if r["where"] == "ticket.assignee")
        self.assertEqual(ticket_ref["ticket"], "T-internal-002")
        self.assertEqual(ticket_ref["status"], "Todo")

        # 新拆票/重分配被拦截
        code, plan = self.plan("internal", "coupon-m1")
        self.assertEqual(code, 1, plan)
        self.assertEqual(plan["error"], "MEMBER_LEFT")

        # 人工替换 owners 后恢复（离职成员不再被引用）
        input_path = self.repo / "internal/docs/spec/inputs/coupon-m1.json"
        data = json.loads(input_path.read_text(encoding="utf-8"))
        data["owners"]["be"] = "xiaoming"
        input_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        # roles 仍引用 wangwu -> 替换 roles
        for team_path in self.repo.glob("*/docs/spec/团队配置.md"):
            team_text = team_path.read_text(encoding="utf-8").replace(
                "  be: [lisi, wangwu]", "  be: [lisi, xiaoming]"
            )
            team_path.write_text(team_text, encoding="utf-8")
        code, report = self.validate()
        self.assertEqual(code, 0, report)
        code, synced = run(
            TICKET_AI, "apply", "--repo", str(self.repo), "--business", "internal",
            "--module", "order", "--slug", "coupon-m1", "--sync-assignees", "--confirm",
        )
        self.assertEqual(code, 0, synced)
        self.assertIn("- 负责人ID：xiaoming", self.ticket_text("internal", "T-internal-002"))

    # 场景 11：旧格式硬拒绝
    def test_11_legacy_formats_rejected(self) -> None:
        # 旧 roles 对象写法
        old_team = self.tmp / "old-docs"
        shutil.copytree(self.repo, old_team)
        old_team_path = old_team / "cxg/docs/spec/团队配置.md"
        text = old_team_path.read_text(encoding="utf-8")
        text = text.replace(
            "roles:\n  pm: [zhangsan]\n  be: [lisi, wangwu]\n  fe: [zhaowei]\n  qa: [zhaoliu]",
            "roles:\n  pm: { name: 张三, account: zhangsan }\n  be: { name: 李四, account: lisi }",
        )
        old_team_path.write_text(text, encoding="utf-8")
        code, data = run(
            WORKFLOW_CONFIG, "resolve", "--repo", str(old_team), "--business", "cxg"
        )
        self.assertEqual(code, 2, data)
        self.assertEqual(data["error"], "LEGACY_TEAM_CONFIG")

        # schema 1 输入
        self.add_input("cxg", "legacy-input")
        input_path = self.repo / "cxg/docs/spec/inputs/legacy-input.json"
        data = json.loads(input_path.read_text(encoding="utf-8"))
        data["schema"] = 1
        input_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        code, bad = self.validate_intake("cxg", "legacy-input")
        self.assertEqual(code, 1)
        self.assertIn("INTAKE_SCHEMA", {v["code"] for v in bad["violations"]})
        input_path.unlink()

    # 场景 12：两台电脑真实 git 流程
    def test_12_two_computers_shared_docs_repo_flow(self) -> None:
        def git(cwd: Path, *args: str) -> None:
            proc = subprocess.run(
                ["git", "-C", str(cwd), *args], capture_output=True, text=True
            )
            if proc.returncode != 0:
                raise AssertionError(f"git {args} failed: {proc.stdout}\n{proc.stderr}")

        docs1 = self.repo
        self.add_input(
            "internal",
            "coupon-m1",
            owners={"pm": "zhangsan", "be": "lisi", "fe": "zhaowei", "qa": "zhaoliu"},
        )
        for target in (docs1,):
            git(target, "init", "-q", "-b", "main")
            git(target, "config", "user.email", "dev1@example.com")
            git(target, "config", "user.name", "dev1")
            git(target, "add", "-A")
            git(target, "commit", "-qm", "chore: seed docs repo")
        remote = self.tmp / "remote.git"
        subprocess.run(
            ["git", "init", "-q", "--bare", "--initial-branch=main", str(remote)],
            check=True,
        )
        git(docs1, "remote", "add", "origin", str(remote))
        git(docs1, "push", "-q", "-u", "origin", "main")

        docs2 = self.tmp / "dev2-docs"
        subprocess.run(["git", "clone", "-q", str(remote), str(docs2)], check=True)
        git(docs2, "config", "user.email", "dev2@example.com")
        git(docs2, "config", "user.name", "dev2")

        # 电脑 1 拆票并推送
        code, applied = self.apply("internal", "coupon-m1", "--confirm")
        self.assertEqual(code, 0, applied)
        git(docs1, "add", "-A")
        git(docs1, "commit", "-qm", "feat: create coupon tickets")
        git(docs1, "push", "-q")

        # 电脑 2 拉取后能看到 ticket
        git(docs2, "pull", "-q", "--rebase")
        self.assertTrue(
            (docs2 / "internal/docs/spec/tickets/T-internal-003.md").is_file()
        )
        self.assertIn(
            "- 负责人ID：zhaowei",
            (docs2 / "internal/docs/spec/tickets/T-internal-003.md").read_text(encoding="utf-8"),
        )

        # 电脑 2 改 QA 负责人并同步（只未完成），推送
        input2 = docs2 / "internal/docs/spec/inputs/coupon-m1.json"
        data = json.loads(input2.read_text(encoding="utf-8"))
        data["owners"]["qa"] = "xiaoli"
        input2.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        code, synced = run(
            TICKET_AI, "apply", "--repo", str(docs2), "--business", "internal",
            "--module", "order", "--slug", "coupon-m1", "--sync-assignees", "--confirm",
        )
        self.assertEqual(code, 0, synced)
        self.assertEqual(synced["updated"][0]["to"], "xiaoli")
        git(docs2, "add", "-A")
        git(docs2, "commit", "-qm", "chore: reassign QA owner")
        git(docs2, "push", "-q")

        # 电脑 1 拉取后看到变更
        git(docs1, "pull", "-q", "--rebase")
        self.assertIn(
            "- 负责人ID：xiaoli",
            (docs1 / "internal/docs/spec/tickets/T-internal-004.md").read_text(encoding="utf-8"),
        )
        self.assertIn(
            "- 负责人ID：lisi",
            (docs1 / "internal/docs/spec/tickets/T-internal-002.md").read_text(encoding="utf-8"),
        )


if __name__ == "__main__":
    unittest.main()
