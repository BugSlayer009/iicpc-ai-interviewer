"""Step 1: the evidence layer.

Every piece of evidence in every reply is created here, and only here. A method
returns the evidence dict if (and only if) it verified it against the real
source; otherwise it returns None. Callers must handle None: drop the fact or
downgrade it. Nothing is ever typed by hand.

The checks copy the rules of the harness (Chapter 5A, rule 15), so evidence that
passes here passes there.
"""
import re

from .gitio import git
from .textutil import normalize, read_text

_COMMIT = re.compile(r"[0-9a-f]{7,40}")
_FILE_MODES = ("100644", "100755")
_MAX_PATH_BYTES = 4096


def path_problem(path):
    """Why a path cannot be cited (None if it can)."""
    if not isinstance(path, str) or path == "":
        return "empty"
    try:
        encoded = path.encode("utf-8")
    except UnicodeError:
        return "not valid text"
    if len(encoded) > _MAX_PATH_BYTES:
        return "too long"
    if "\0" in path:
        return "NUL character"
    if path.startswith("/"):
        return "leading slash"
    for segment in path.split("/"):
        if segment == "":
            return "empty segment"
        if segment in (".", ".."):
            return "dot segment"
    return None


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


class Cite(object):
    def __init__(self, resume_text="", jd_text="", repos=None, build_texts=None):
        """repos: {name: path}. build_texts: {name: [log text, ...]}."""
        self._resume = normalize(resume_text)
        self._jd = normalize(jd_text)
        self._repos = dict(repos or {})
        self._builds = dict((k, [normalize(t) for t in v]) for k, v in (build_texts or {}).items())
        self._answers = {}
        self._lines_cache = {}
        self._commit_cache = {}

    @classmethod
    def from_start(cls, resume, repos, job_description, build_results):
        """Build a Cite from the parameters the harness gives to start()."""
        builds = {}
        for result in build_results or []:
            texts = [read_text(result.get(key)) for key in ("build_log_path", "run_output_path")
                     if result.get(key)]
            builds[result["repo"]] = texts
        return cls(
            resume_text=read_text(resume.get("text_path")),
            jd_text=read_text(job_description.get("path")),
            repos=dict((r["name"], r["path"]) for r in repos or []),
            build_texts=builds,
        )

    # ---- text sources -------------------------------------------------
    def resume(self, quote):
        q = normalize(quote)
        if q and q in self._resume:
            return {"type": "resume", "quote": q}
        return None

    def job_description(self, quote):
        q = normalize(quote)
        if q and q in self._jd:
            return {"type": "job_description", "quote": q}
        return None

    def build(self, repo, quote=None):
        """Evidence from build.log / run_output.txt. quote is optional."""
        if repo not in self._builds:
            return None
        evidence = {"type": "build", "repo": repo}
        if quote is None:
            return evidence
        q = normalize(quote)
        if q and any(q in text for text in self._builds[repo]):
            evidence["quote"] = q
            return evidence
        return None

    def build_first(self, repo, words=12):
        """Evidence quoting the first few words of the build log (None if the log is empty)."""
        for text in self._builds.get(repo, [])[:1]:
            excerpt = " ".join(text.split(" ")[:words])
            if excerpt:
                return self.build(repo, excerpt)
        return self.build(repo)

    # ---- conversation -------------------------------------------------
    def add_answer(self, turn, text):
        self._answers[turn] = normalize(text)

    def answer(self, turn, quote):
        """Only answers already recorded can be cited (rule 9)."""
        if not _is_int(turn) or turn < 1:
            return None
        stored = self._answers.get(turn)
        q = normalize(quote)
        if stored and q and q in stored:
            return {"type": "answer", "turn": turn, "quote": q}
        return None

    # ---- repository ---------------------------------------------------
    def file_lines(self, repo, path):
        """The lines of a regular file on main, counted like the harness does; None if unusable."""
        key = (repo, path)
        if key not in self._lines_cache:
            self._lines_cache[key] = self._read_lines(repo, path)
        return self._lines_cache[key]

    def _read_lines(self, repo, path):
        repo_path = self._repos.get(repo)
        if repo_path is None or path_problem(path) is not None:
            return None
        code, listed = git(repo_path, "ls-tree", "-z", "main", "--", path)
        if code != 0:
            return None
        wanted = path.encode("utf-8")
        mode = None
        for entry in listed.split(b"\0"):
            meta, _tab, name = entry.partition(b"\t")
            if entry and name == wanted:
                mode = meta.split(b" ")[0].decode("ascii", "replace")
        if mode not in _FILE_MODES:
            return None
        code, blob = git(repo_path, "cat-file", "blob", "main:" + path)
        if code != 0:
            return None
        lines = blob.split(b"\n")
        if lines and lines[-1] == b"":
            lines.pop()
        return [line.decode("utf-8", "replace") for line in lines]

    def code(self, repo, path, needle=None, start_line=None, end_line=None):
        """Code evidence. Give a needle (first line containing it) or explicit lines."""
        lines = self.file_lines(repo, path)
        if lines is None:
            return None
        if needle is not None:
            if not needle:
                return None
            for number, text in enumerate(lines, 1):
                if needle in text:
                    start_line = end_line = number
                    break
            else:
                return None
        if not (_is_int(start_line) and _is_int(end_line)):
            return None
        if not (1 <= start_line <= end_line <= len(lines)):
            return None
        return {"type": "code", "repo": repo, "path": path, "start_line": start_line, "end_line": end_line}

    def commit(self, repo, sha):
        """Commit evidence; returns the full 40-character id of a commit reachable from main."""
        repo_path = self._repos.get(repo)
        if repo_path is None or not isinstance(sha, str) or not _COMMIT.fullmatch(sha):
            return None
        key = (repo, sha)
        if key not in self._commit_cache:
            full = None
            code, out = git(repo_path, "rev-parse", "--verify", "--quiet", sha + "^{commit}")
            candidate = out.decode("ascii", "replace").strip()
            if code == 0 and candidate:
                reach, _ = git(repo_path, "merge-base", "--is-ancestor", candidate, "main")
                if reach == 0:
                    full = candidate
            self._commit_cache[key] = full
        full = self._commit_cache[key]
        if full is None:
            return None
        return {"type": "commit", "repo": repo, "commit": full}


def keep(*evidence):
    """Drop the None entries: keep(cite.resume(a), cite.code(...)) -> list of verified evidence."""
    return [e for e in evidence if e is not None]
