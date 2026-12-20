import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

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
                       "repo_path": repo, "build_output": "error: missing module"}
            with patch("interviewer.webapp.Copilot", return_value=copilot):
                result = handler.start_session(payload)
            self.assertEqual(result["brief"], {"projects": []})
            kwargs = copilot.start.call_args.kwargs
            self.assertEqual(kwargs["build_results"][0]["repo"], "demo")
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


if __name__ == "__main__":
    unittest.main()

