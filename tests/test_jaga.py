import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.connector import parse_discovery
from agent.demo_data import demo_snapshot
from agent.github_client import build_request
from agent.triage import answer, briefing, triage


class ConnectorTest(unittest.TestCase):
    def test_connected_discovery(self):
        status = parse_discovery(
            {
                "match": "connected",
                "connector": {"gateway_base_url": "http://sprite.internal/v1/gateway/github/x"},
                "next_step": "call it",
            }
        )
        self.assertTrue(status.usable)
        # Gateway URL is never exposed to the UI.
        self.assertNotIn("gateway", str(status.public()))

    def test_connected_without_url_is_not_usable(self):
        status = parse_discovery({"match": "connected", "connector": {}})
        self.assertFalse(status.usable)

    def test_restricted(self):
        status = parse_discovery({"match": "restricted", "next_step": "ask admin"})
        self.assertFalse(status.usable)
        self.assertEqual(status.next_step, "ask admin")


class NoTokenTest(unittest.TestCase):
    def test_gateway_request_has_no_authorization(self):
        req = build_request("http://sprite.internal/v1/gateway/github/x", "/user")
        headers = {k.lower() for k in req.headers}
        self.assertNotIn("authorization", headers)

    def test_codebase_reads_no_credential_env(self):
        root = Path(__file__).resolve().parent.parent
        banned = ("GITHUB_TOKEN", "GH_TOKEN", "API_KEY", "Authorization\"")
        for path in list(root.rglob("*.py")):
            if "tests" in path.parts:
                continue
            text = path.read_text()
            for word in banned:
                self.assertNotIn(word, text, f"{word} found in {path}")


class TriageTest(unittest.TestCase):
    def test_review_request_ranks_first(self):
        items = triage(demo_snapshot())
        self.assertEqual(items[0]["reason"], "review_requested")
        self.assertEqual(items[0]["bucket"], "now")
        self.assertTrue(items[0]["why"])

    def test_briefing_has_next_move_and_stale(self):
        brief = briefing(demo_snapshot(), tasks=[{"id": "1", "title": "Ship it", "done": False}], demo=True)
        self.assertIn("Fix checkout retry loop", brief["next_move"])
        self.assertEqual(brief["counts"]["stale_repos"], 2)
        self.assertTrue(brief["demo"])

    def test_answer_routes(self):
        brief = briefing(demo_snapshot(), demo=True)
        self.assertIn("checkout", answer("what should I do first?", brief).lower())
        self.assertIn("old-experiment", answer("any stale repos?", brief))
        self.assertIn("review", answer("who is blocked on me?", brief).lower())


if __name__ == "__main__":
    unittest.main()


class RenderTest(unittest.TestCase):
    def test_homepage_renders(self):
        import app

        brief = briefing(demo_snapshot(), demo=True)
        page = app.render(brief, {"match": "unavailable", "next_step": "demo"})
        self.assertIn("DEMO DATA", page)
        self.assertIn("Fix checkout retry loop", page)
