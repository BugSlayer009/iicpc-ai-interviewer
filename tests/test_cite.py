import os
import subprocess
import unittest

from interviewer.cite import Cite, keep, path_problem
from tests.helpers import make_repo

RESUME = "Built a cache for\nlist  requests, which cut latency by about 40%."
JD = "Must have:\n- SQL: you can write joins."


class CiteTextTest(unittest.TestCase):
    def setUp(self):
        self.cite = Cite(resume_text=RESUME, jd_text=JD, build_texts={"app": ["Ran 9 tests in 1.0s\n\nOK"]})

    def test_real_resume_quote_passes_and_spaces_collapse(self):
        got = self.cite.resume("Built a cache for list requests")
        self.assertEqual(got, {"type": "resume", "quote": "Built a cache for list requests"})

    def test_altered_quote_is_rejected(self):
        self.assertIsNone(self.cite.resume("Built a Redis cache for list requests"))

    def test_blank_and_nontext_quotes_are_rejected(self):
        for bad in ("", "   ", None, 5):
            self.assertIsNone(self.cite.resume(bad))

    def test_job_description_quote(self):
        self.assertIsNotNone(self.cite.job_description("SQL: you can write joins."))
        self.assertIsNone(self.cite.job_description("SQL: you can write views."))

    def test_build_quote_and_unknown_repo(self):
        self.assertEqual(self.cite.build("app", "Ran 9 tests"), {"type": "build", "repo": "app", "quote": "Ran 9 tests"})
        self.assertEqual(self.cite.build("app"), {"type": "build", "repo": "app"})
        self.assertIsNone(self.cite.build("app", "Ran 10 tests"))
        self.assertIsNone(self.cite.build("other", "Ran 9 tests"))

    def test_keep_drops_none(self):
        self.assertEqual(keep(None, {"a": 1}, None), [{"a": 1}])


class CiteAnswerTest(unittest.TestCase):
    def test_only_recorded_answers_can_be_cited(self):
        cite = Cite()
        cite.add_answer(1, "It is not implemented yet.")
        self.assertEqual(cite.answer(1, "not implemented yet")["turn"], 1)
        self.assertIsNone(cite.answer(2, "not implemented yet"))     # turn 2 not recorded
        self.assertIsNone(cite.answer(1, "was implemented"))         # not in the answer
        self.assertIsNone(cite.answer(0, "x"))
        self.assertIsNone(cite.answer(True, "not"))                  # bool is not a turn
        cite.add_answer(3, "")
        self.assertIsNone(cite.answer(3, "anything"))                # an empty answer cannot be quoted


class CiteRepoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path, cls.sha = make_repo({
            "README.md": "# demo\n- [ ] Redis cache\n- [ ] JWT\n",     # 3 lines, final newline
            "src/app.py": "import os\n\ndef run():\n    return 1",     # 4 lines, no final newline
            "bin/tool": "echo hi\n",
        })
        subprocess.run(["git", "-C", cls.path, "checkout", "-q", "-b", "side"], check=True)
        with open(os.path.join(cls.path, "side.txt"), "w") as handle:
            handle.write("x\n")
        subprocess.run(["git", "-C", cls.path, "add", "-A"], check=True)
        subprocess.run(["git", "-C", cls.path, "-c", "user.name=T", "-c", "user.email=t@e.com",
                        "commit", "-q", "-m", "side commit"], check=True)
        cls.side = subprocess.run(["git", "-C", cls.path, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        subprocess.run(["git", "-C", cls.path, "checkout", "-q", "main"], check=True)

    def setUp(self):
        self.cite = Cite(repos={"demo": self.path})

    def test_needle_finds_the_real_line(self):
        got = self.cite.code("demo", "README.md", needle="Redis cache")
        self.assertEqual(got, {"type": "code", "repo": "demo", "path": "README.md", "start_line": 2, "end_line": 2})

    def test_final_newline_does_not_add_a_line(self):
        self.assertEqual(len(self.cite.file_lines("demo", "README.md")), 3)
        self.assertIsNone(self.cite.code("demo", "README.md", start_line=1, end_line=4))
        self.assertIsNotNone(self.cite.code("demo", "README.md", start_line=1, end_line=3))

    def test_last_line_without_newline_counts(self):
        self.assertEqual(len(self.cite.file_lines("demo", "src/app.py")), 4)
        self.assertIsNotNone(self.cite.code("demo", "src/app.py", needle="return 1"))

    def test_bad_ranges_and_needles(self):
        self.assertIsNone(self.cite.code("demo", "README.md", start_line=3, end_line=2))
        self.assertIsNone(self.cite.code("demo", "README.md", start_line=0, end_line=1))
        self.assertIsNone(self.cite.code("demo", "README.md", start_line=1.0, end_line=2))
        self.assertIsNone(self.cite.code("demo", "README.md", needle="Postgres"))
        self.assertIsNone(self.cite.code("demo", "README.md", needle=""))

    def test_missing_file_directory_and_odd_paths(self):
        for path in ("nope.txt", "src", "src/", "/etc/passwd", "../x", "a//b", "./README.md"):
            self.assertIsNone(self.cite.code("demo", path, start_line=1, end_line=1), path)
        self.assertIsNone(self.cite.code("other", "README.md", start_line=1, end_line=1))

    def test_file_only_on_another_branch_is_not_citable(self):
        self.assertIsNone(self.cite.code("demo", "side.txt", start_line=1, end_line=1))

    def test_commit_full_short_bad_and_off_main(self):
        self.assertEqual(self.cite.commit("demo", self.sha), {"type": "commit", "repo": "demo", "commit": self.sha})
        self.assertEqual(self.cite.commit("demo", self.sha[:7])["commit"], self.sha)
        for bad in ("zzzzzzz", self.sha[:6], self.sha.upper(), "", None, 12345678):
            self.assertIsNone(self.cite.commit("demo", bad), bad)
        self.assertIsNone(self.cite.commit("demo", self.side))        # exists, but not on main
        self.assertIsNone(self.cite.commit("other", self.sha))

    def test_path_problem(self):
        self.assertIsNone(path_problem("a/b.txt"))
        self.assertEqual(path_problem("/a"), "leading slash")
        self.assertEqual(path_problem("a/../b"), "dot segment")
        self.assertEqual(path_problem("a//b"), "empty segment")


if __name__ == "__main__":
    unittest.main()
