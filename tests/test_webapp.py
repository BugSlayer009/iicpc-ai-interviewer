import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from interviewer.storage import WorkspaceStore
from interviewer.webapp import Handler


class WebStartTest(unittest.TestCase):
    def test_pasted_build_output_is_passed_to_copilot_as_a_log(self):
        with tempfile.TemporaryDirectory() as repo:
            server = SimpleNamespace(copilot=None, session_files=None, pending_question=False,
                                     github_facts=None)

            def clear_session():
                server.copilot = None
                server.pending_question = False
                if server.session_files:
                    server.session_files.cleanup()
                    server.session_files = None

            server.clear_session = clear_session
            handler = object.__new__(Handler)
            handler.server = server
            copilot = Mock()
            copilot.start.return_value = {"projects": []}
            payload = {"resume": "Candidate\n", "job": "Engineer\n", "repo_name": "demo",
                       "repo_path": repo, "build_output": "error: missing module", "candidate_id": "Candidate 07",
                       "mode": "ai_only", "focus": "system_design", "duration_minutes": 45}
            with patch("interviewer.webapp.Copilot", return_value=copilot):
                result = handler.start_session(payload)
            self.assertEqual(result["brief"], {"projects": []})
            kwargs = copilot.start.call_args.kwargs
            self.assertEqual(kwargs["mode"], "ai_only")
            self.assertEqual(kwargs["build_results"][0]["repo"], "demo")
            self.assertEqual(server.candidate_id, "Candidate 07")
            self.assertEqual(server.mode, "ai_only")
            self.assertEqual(server.focus, "system_design")
            self.assertEqual(server.duration_minutes, 45)
            with open(kwargs["build_results"][0]["build_log_path"], encoding="utf-8") as log:
                self.assertIn("error: missing module", log.read())
            server.clear_session()

    def test_question_and_answer_are_kept_with_original_times(self):
        copilot = Mock()
        copilot.record.return_value = {"assessment": "Saved"}
        server = SimpleNamespace(copilot=copilot, pending_question=False, transcript=[])
        handler = object.__new__(Handler)
        handler.server = server
        self.assertEqual(handler.dispatch("/api/asked", {"question": "How did you test it?"}), {"saved": True})
        answer = handler.dispatch("/api/record", {"answer": "I added integration tests for the API."})
        self.assertEqual(answer["assessment"], "Saved")
        self.assertEqual([turn["speaker"] for turn in server.transcript], ["interviewer", "candidate"])
        self.assertTrue(all(turn["time"] for turn in server.transcript))

    def test_private_notes_stay_in_server_session_and_are_bounded(self):
        handler = object.__new__(Handler)
        handler.server = SimpleNamespace(copilot=Mock(), session_notes="")
        self.assertEqual(handler.dispatch("/api/session-note", {"notes": "Ask about rollback plan."}), {"saved": True})
        self.assertEqual(handler.server.session_notes, "Ask about rollback plan.")
        with self.assertRaises(ValueError):
            handler.dispatch("/api/session-note", {"notes": "x" * 10001})

    def test_compare_rejects_different_job_descriptions(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = WorkspaceStore(db_path=os.path.join(tmp, "ws.db"))
            report = {"verdict": "Inconclusive", "evidence": [], "projects": [], "skills": {}, "job_fit": []}
            ids = []
            for candidate, job in (("A", "Backend engineer"), ("B", "Frontend engineer")):
                ids.append(store.save_interview(
                    candidate_id=candidate, repo_name="demo", mode="copilot", focus="project",
                    duration_minutes=30, brief={}, transcript=[], report=report, job_description=job,
                ))
            handler = object.__new__(Handler)
            handler.server = SimpleNamespace(store=store, copilot=None)
            with self.assertRaisesRegex(ValueError, "same saved job description"):
                handler.dispatch("/api/compare", {"ids": ids})

    def test_workspace_store_save_list_and_compare(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = WorkspaceStore(db_path=os.path.join(tmp, "ws.db"))
            r1 = {"verdict": "Author", "evidence": [{"type": "resume", "quote": "A"}], "projects": [],
                  "skills": {"ownership": {"level": 3, "evidence": [{"type": "answer", "turn": 1, "quote": "x"}]}},
                  "job_fit": [], "heuristics": []}
            r2 = {"verdict": "Inconclusive", "evidence": [], "projects": [],
                  "skills": {"ownership": {"level": None, "evidence": []}},
                  "job_fit": [], "heuristics": []}
            id1 = store.save_interview(candidate_id="Alice", repo_name="app-a", mode="copilot", focus="project",
                                       duration_minutes=30, brief={"summary": "ok"}, transcript=[], report=r1,
                                       job_description="Backend engineer role")
            id2 = store.save_interview(candidate_id="Bob", repo_name="app-b", mode="copilot", focus="project",
                                       duration_minutes=30, brief={"summary": "ok"}, transcript=[], report=r2,
                                       job_description="Backend engineer role")
            items = store.list_interviews()
            self.assertEqual(len(items), 2)
            self.assertEqual(items[0]["job_description"], "Backend engineer role")
            self.assertEqual(store.get_interview(id1)["job_description"], "Backend engineer role")
            handler = object.__new__(Handler)
            handler.server = SimpleNamespace(store=store, copilot=None)
            ranked = handler.dispatch("/api/compare", {"ids": [id1, id2]})
            self.assertEqual(len(ranked["ranking"]), 2)
            self.assertTrue(ranked["ranking"][0]["candidate"].startswith("Alice"))


if __name__ == "__main__":
    unittest.main()

