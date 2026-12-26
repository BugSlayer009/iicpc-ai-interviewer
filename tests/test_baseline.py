import json
import os
import tempfile
import unittest

from interviewer.copilot import Copilot
from tests.helpers import make_repo

RESUME = """Ada Example

PROJECTS
Demo App - small API (Jan 2026 - Feb 2026)
https://forge.example/ada/demo-app
- Added a Redis cache that cut latency by 40%.
- Wrote 9 unit tests.
"""
JD = "# Intern\n\nMust have:\n\n- Python: you can write tested scripts.\n\nNice to have:\n\n- Redis.\n"


def make_start(mode="copilot"):
    folder = tempfile.mkdtemp(prefix="iicpc-test-data-")
    paths = {}
    for name, text in (("resume.txt", RESUME), ("job_description.md", JD), ("build.log", "Ran 9 tests in 1.0s\n\nOK\n")):
        paths[name] = os.path.join(folder, name)
        with open(paths[name], "w", encoding="utf-8") as handle:
            handle.write(text)
    repo, _sha = make_repo({"README.md": "# demo\n- [ ] Demo Redis cache\n"})
    return {
        "resume": {"pdf_path": os.path.join(folder, "resume.pdf"), "text_path": paths["resume.txt"]},
        "repos": [{"name": "demo-app", "url": "https://forge.example/ada/demo-app", "path": repo}],
        "job_description": {"path": paths["job_description.md"]},
        "build_results": [{"repo": "demo-app", "status": "success", "environment": "x", "build_command": "make",
                           "build_exit_code": 0, "build_log_path": paths["build.log"], "run_command": "run",
                           "run_exit_code": 0, "run_output_path": None}],
        "mode": mode,
    }


class BaselineTest(unittest.TestCase):
    def test_brief_has_verified_evidence_and_matches_the_build_status(self):
        brief = Copilot().start(**make_start())
        project = brief["projects"][0]
        self.assertEqual((project["name"], project["repo"], project["build_status"]), ("Demo App", "demo-app", "success"))
        self.assertEqual(len(project["claims"]), 2)
        self.assertTrue(all(c["evidence"] and c["status"] == "unverifiable" for c in project["claims"]))
        self.assertIn("build", [e["type"] for st in project["statements"] for e in st["evidence"]])
        self.assertTrue(any("commit(s) by 1 author" in st["text"] for st in project["statements"]))

    def test_zero_turns_report_is_inconclusive_with_null_levels(self):
        c = Copilot()
        c.start(**make_start())
        report = c.report()
        self.assertEqual(report["verdict"], "Inconclusive")
        self.assertTrue(all(s["level"] is None for s in report["skills"].values()))
        self.assertEqual([j["level"] for j in report["job_fit"]], [None, None])
        self.assertEqual(c.notes()["verified"], [])

    def test_report_discloses_each_runtime_heuristic(self):
        c = Copilot()
        c.start(**make_start())
        rows = {item["name"]: item for item in c.report()["heuristics"]}
        self.assertEqual(set(rows), {"Answer source overlap", "Claim text overlap",
                                     "Bulk commit concentration", "Resume-period timing",
                                     "Harness ranking points"})
        self.assertIn("3 or more", rows["Claim text overlap"]["threshold"])
        self.assertIn("3 distinct", rows["Answer source overlap"]["threshold"])
        self.assertTrue(all(item["source"] for item in rows.values()))

    def test_full_interview_flow_and_stop_after_the_planned_questions(self):
        c = Copilot()
        c.start(**make_start("ai_only"))
        asked = []
        for _ in range(10):
            s = c.suggest()
            if s["question"] is None:
                break
            self.assertNotIn("\n", s["question"])
            self.assertTrue(s["reason"].strip())
            c.asked(s["question"])
            feedback = c.record("It works like this.")
            self.assertIn("follow_up", feedback)
            asked.append(s["question"])
        self.assertEqual(len(asked), len(set(asked)))
        self.assertEqual(c.suggest()["question"], None)

    def test_suggestions_are_anchored_to_real_repository_evidence(self):
        c = Copilot()
        c.start(**make_start())
        suggestion = c.suggest()
        self.assertTrue(suggestion["evidence"])
        self.assertTrue(any(item["type"] in ("code", "commit") for item in suggestion["evidence"]))
        c.asked(suggestion["question"])
        self.assertEqual(c._asked[1]["area"], suggestion["area"])

    def test_generic_answer_does_not_create_an_evidence_backed_skill_level(self):
        c = Copilot()
        c.start(**make_start())
        suggestion = c.suggest()
        c.asked(suggestion["question"])
        feedback = c.record("Placeholder answer says how why and next; it mentions nothing from the project.")
        self.assertIn("no matching repository evidence", feedback["assessment"])
        self.assertTrue(all(e["type"] == "answer" for e in feedback.get("evidence", [])))
        self.assertIsNone(c.report()["skills"]["ownership"]["level"])
        self.assertEqual(c.notes()["verified"], [])

    def test_answer_with_a_real_source_match_carries_both_citations(self):
        c = Copilot()
        c.start(**make_start())
        suggestion = c.suggest()
        c.asked(suggestion["question"])
        feedback = c.record("Demo Redis cach function returns values in the project.")
        self.assertEqual({e["type"] for e in feedback["evidence"]}, {"code", "answer"})
        self.assertEqual(c.report()["skills"]["ownership"]["level"], 2)
        self.assertTrue(c.notes()["verified"])

    def test_reason_words_alone_do_not_award_level_three(self):
        self.assertEqual(Copilot._answer_level("because cost"), 1)

    def test_same_input_gives_identical_replies(self):
        start = make_start()
        out = []
        for _ in range(2):
            c = Copilot()
            replies = [c.start(**start), c.suggest(), c.asked("q"), c.record("a b c"), c.notes(), c.report()]
            out.append(json.dumps(replies, sort_keys=True))
        self.assertEqual(out[0], out[1])

    def test_no_path_or_time_appears_in_any_reply(self):
        start = make_start()
        c = Copilot()
        text = json.dumps([c.start(**start), c.suggest(), c.notes(), c.report()])
        self.assertNotIn("iicpc-test", text)

    def test_rank_orders_by_candidate_id_and_lists_everyone_once(self):
        ranking = Copilot().rank({"path": "x"}, [{"candidate": "candidate_03", "report": {}},
                                                 {"candidate": "candidate_01", "report": {}}])["ranking"]
        self.assertEqual([r["candidate"] for r in ranking], ["candidate_01", "candidate_03"])

    def test_rank_places_inconclusive_above_not_author_and_ignores_input_order(self):
        rows = [
            {"candidate": "candidate_03", "report": {"verdict": "Not Author"}},
            {"candidate": "candidate_01", "report": {"verdict": "Inconclusive"}},
            {"candidate": "candidate_02", "report": {"verdict": "Author", "evidence": [{"type": "commit", "repo": "r", "commit": "a"}]}}
        ]
        copilot = Copilot()
        first = copilot.rank({}, rows)["ranking"]
        second = copilot.rank({}, list(reversed(rows)))["ranking"]
        self.assertEqual(first, second)
        self.assertEqual([r["candidate"] for r in first], ["candidate_02", "candidate_01", "candidate_03"])


if __name__ == "__main__":
    unittest.main()

