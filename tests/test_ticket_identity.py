#!/usr/bin/env python3
"""ticket_identity 全平台归一化/校验测试。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from ticket_identity import (  # noqa: E402
    TicketIdentityError,
    alternate_short_ids,
    build_mapping,
    normalize_platform,
    validate_mapping,
)


class TicketIdentityTests(unittest.TestCase):
    def test_github_canonical_and_url(self) -> None:
        m = build_mapping("github", "phper666/project-docs#42")
        self.assertEqual(
            m,
            {
                "platform": "github",
                "canonical_ref": "phper666/project-docs#42",
                "short_id": "issue-42",
                "url": "https://github.com/phper666/project-docs/issues/42",
            },
        )
        m2 = build_mapping(
            "github", "https://github.com/phper666/project-docs/issues/42"
        )
        self.assertEqual(m, m2)

    def test_jira_linear_openproject(self) -> None:
        j = build_mapping("jira", "https://x.atlassian.net/browse/CXG-123")
        self.assertEqual(j["canonical_ref"], "CXG-123")
        self.assertEqual(j["short_id"], "CXG-123")
        self.assertEqual(j["url"], "https://x.atlassian.net/browse/CXG-123")
        l = build_mapping("linear", "https://linear.app/ws/issue/ENG-42")
        self.assertEqual(l["canonical_ref"], "ENG-42")
        self.assertEqual(l["short_id"], "ENG-42")
        self.assertEqual(l["url"], "https://linear.app/ws/issue/ENG-42")
        o = build_mapping("openproject", "https://op.example/work_packages/123")
        self.assertEqual(o["canonical_ref"], "wp-123")
        self.assertEqual(o["short_id"], "wp-123")

    def test_tapd_and_lark_and_local_file(self) -> None:
        t = build_mapping(
            "tapd",
            "https://www.tapd.cn/1234567/prong/stories/view/1122334455667788990",
        )
        self.assertEqual(t["canonical_ref"], "tapd:1234567/1122334455667788990")
        self.assertEqual(t["short_id"], "tapd-1122334455667788990")
        t2 = build_mapping("tapd", "tapd:1234567/999")
        self.assertEqual(t2["short_id"], "tapd-999")

        guid = "0123456789abcdef0123456789abcdef"
        lk = build_mapping(
            "lark-task",
            f"https://applink.feishu.cn/client/todo/detail?guid={guid}&suite_entity_num=t100001",
        )
        self.assertEqual(lk["canonical_ref"], f"lark:{guid}")
        self.assertEqual(lk["short_id"], "lark-t100001")
        self.assertEqual(
            lk["url"],
            f"https://applink.feishu.cn/client/todo/detail?guid={guid}&suite_entity_num=t100001",
        )

        local = build_mapping(
            "local-file", "T-internal-001", url="docs/spec/tickets/T-internal-001.md"
        )
        self.assertEqual(local["canonical_ref"], "T-internal-001")
        self.assertEqual(local["short_id"], "T-internal-001")
        self.assertEqual(local["url"], "docs/spec/tickets/T-internal-001.md")

    def test_platform_aliases_and_invalid_values(self) -> None:
        self.assertEqual(normalize_platform("feishu-task"), "lark-task")
        self.assertEqual(normalize_platform("github-issues"), "github")
        with self.assertRaises(TicketIdentityError) as cm:
            build_mapping("github", "not-a-ref")
        self.assertEqual(cm.exception.code, "INVALID_TICKET_REF")
        with self.assertRaises(TicketIdentityError):
            build_mapping("github", "owner/repo#1", short_id="bad/id")
        with self.assertRaises(TicketIdentityError):
            build_mapping("jira", "CXG-1", url="not-a-url")

    def test_validate_mapping(self) -> None:
        m = build_mapping("github", "owner/repo#42")
        self.assertEqual(validate_mapping(m, expected_platform="github"), [])
        bad = validate_mapping(m, expected_platform="jira")
        self.assertIn("TICKET_PLATFORM_MISMATCH", {e["code"] for e in bad})
        self.assertTrue(validate_mapping({"platform": "github"})[0]["code"])
        bad_short = dict(m, short_id="bad/id")
        self.assertIn(
            "TICKET_SHORT_ID", {e["code"] for e in validate_mapping(bad_short)}
        )

    def test_alternate_short_ids_for_collision(self) -> None:
        m = build_mapping("github", "phper666/project-docs#42")
        alts = alternate_short_ids(m)
        self.assertEqual(alts[0], "issue-42")
        self.assertIn("gh-project-docs-42", alts)


if __name__ == "__main__":
    unittest.main()
