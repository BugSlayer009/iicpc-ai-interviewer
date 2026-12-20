import unittest

from interviewer.jd import parse_requirements
from interviewer.resume import match_repos, parse_projects

RESUME = """Ada Example
somewhere | a@example.com

EDUCATION
B.Tech, Some Institute (2024 - 2028)

PROJECTS
Tlawng Raft - browser game (Jan 2026 - Mar 2026)
https://forge.example/ada/tlawng-raft
- Built a 2D game in plain JavaScript.
- Wrote 30 unit tests
  with the Node test runner.

Notes tool
- A tool with no link on the resume.

ACTIVITIES
- Member of the coding club.
"""

JD = """# Data Engineer Intern

## Requirements

Must have:

- SQL: you can write queries.
- Python: you can write tested scripts.

Nice to have:

- Experience with cron.

## How to apply

- Send your resume.
"""


class ResumeTest(unittest.TestCase):
    def test_projects_bullets_urls_and_wrapped_lines(self):
        projects = parse_projects(RESUME)
        self.assertEqual([p["name"] for p in projects], ["Tlawng Raft", "Notes tool"])
        self.assertEqual(projects[0]["url"], "https://forge.example/ada/tlawng-raft")
        self.assertEqual(len(projects[0]["bullets"]), 2)
        self.assertEqual(projects[0]["bullets"][1], "Wrote 30 unit tests with the Node test runner.")
        self.assertIsNone(projects[1]["url"])
        self.assertNotIn("Member of the coding club.", sum([p["bullets"] for p in projects], []))

    def test_resume_without_projects_section(self):
        self.assertEqual(parse_projects("Just a name\nSKILLS\nPython"), [])

    def test_matching_by_link_slug_and_unmatched_repos(self):
        projects = parse_projects(RESUME)
        repos = [{"name": "tlawng-raft", "url": "https://forge.example/ada/tlawng-raft/"},
                 {"name": "notes-tool", "url": "https://forge.example/ada/other"},
                 {"name": "left-over", "url": "https://forge.example/ada/left-over"}]
        unmatched = match_repos(projects, repos)
        self.assertEqual([p["repo"] for p in projects], ["tlawng-raft", "notes-tool"])
        self.assertEqual(unmatched, ["left-over"])


class JobDescriptionTest(unittest.TestCase):
    def test_must_and_nice_bullets_only(self):
        found = parse_requirements(JD)
        self.assertEqual([(r["kind"], r["text"]) for r in found], [
            ("must", "SQL: you can write queries."), ("must", "Python: you can write tested scripts."),
            ("nice", "Experience with cron.")])

    def test_fallback_when_there_are_no_labels(self):
        found = parse_requirements("## Requirements\n- Python\n- Git\n## About\n- other\n")
        self.assertEqual([r["text"] for r in found], ["Python", "Git"])


if __name__ == "__main__":
    unittest.main()
