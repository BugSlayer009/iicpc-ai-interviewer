import unittest

from interviewer.cite import Cite
from interviewer.claims import check_answer, check_claim
from tests.helpers import make_repo


class ClaimEvidenceTest(unittest.TestCase):
    def test_source_verifies_claim_even_if_readme_has_unchecked_todo(self):
        repo, _sha = make_repo({
            "README.md": "- [ ] Redis cache for each request\n",
            "src/cache.py": "def redis_cache_request(request):\n    cache = Redis()\n    return cache.get(request)\n",
        })
        cite = Cite(repos={"demo": repo})
        status, evidence = check_claim("demo", "Redis cache request uses Redis", cite)
        self.assertEqual(status, "verified")
        self.assertTrue(any(item["type"] == "code" and item["path"] == "src/cache.py" for item in evidence))

    def test_matching_unchecked_todo_is_contradicted_with_a_real_citation(self):
        repo, _sha = make_repo({"README.md": "- [ ] Redis cache for every request\n"})
        status, evidence = check_claim("demo", "Redis cache for every request", Cite(repos={"demo": repo}))
        self.assertEqual(status, "contradicted")
        self.assertEqual(evidence[0]["start_line"], 1)

    def test_unmatched_claim_stays_unverifiable(self):
        repo, _sha = make_repo({"src/app.py": "def main():\n    return 1\n"})
        self.assertEqual(check_claim("demo", "Uses Kubernetes deployment", Cite(repos={"demo": repo})),
                         ("unverifiable", []))

    def test_answer_matching_tolerates_a_small_spelling_error(self):
        repo, _sha = make_repo({"src/cache.py": "def redis_cache_request(request):\n    return request\n"})
        evidence = check_answer("demo", "Redis cach request", Cite(repos={"demo": repo}))
        self.assertEqual(evidence[0]["path"], "src/cache.py")


if __name__ == "__main__":
    unittest.main()
