"""Conservative, deterministic resume claim checks against tracked repository text."""
import re

from . import heuristics as H
from .cite import keep

_STOP = set("about after again against all also and are because been before being between both built by can code did does done each for from had has have her here how into its just more most not of on one only our own project projects repository should that the their them then there these they this through was were what when where which while with worked you your".split())


def _terms(text):
    return {w for w in re.findall(r"[a-z0-9]{3,}", text.lower()) if w not in _STOP}


def check_claim(repo, claim, cite):
    """Verify a claim from tracked source or cite an explicit unchecked TODO.

    README prose alone is not implementation evidence. An unchecked checklist
    item can contradict a matching claim only when no matching source exists.
    """
    source_lines, todo_lines = [], []
    for path in sorted(cite._repos.get(repo, "") and _tracked_text_paths(cite, repo) or []):
        content = cite.file_lines(repo, path) or []
        claim_terms = _terms(claim)
        for index, line in enumerate(content, 1):
            overlap = claim_terms & _terms(line)
            if len(overlap) >= H.CLAIM_MIN_OVERLAP:
                ev = cite.code(repo, path, start_line=index, end_line=index)
                if ev:
                    if re.match(r"^\s*(?:[-*+]\s+|\d+[.)]\s*)\[\s\]\s*", line):
                        todo_lines.append((len(overlap), path, index, ev))
                    elif not path.lower().endswith(".md") and not path.lower().startswith("docs/"):
                        source_lines.append((len(overlap), path, index, ev))
    source_lines.sort(key=lambda x: (-x[0], x[1], x[2]))
    todo_lines.sort(key=lambda x: (-x[0], x[1], x[2]))
    if source_lines:
        best = source_lines[:3]
        return "verified", keep(*(x[3] for x in best))
    if todo_lines:
        return "contradicted", keep(*(x[3] for x in todo_lines[:3]))
    return "unverifiable", []


def check_answer(repo, answer, cite):
    """Match answer facts to tracked source, allowing small spelling differences.

    The score counts distinct meaningful terms, not answer length. A source line
    must support at least three terms before it can be cited as answer evidence.
    """
    from . import heuristics as H

    answer_terms = sorted(_terms(answer))
    if not answer_terms:
        return []
    lines = []
    for path in sorted(_tracked_text_paths(cite, repo)):
        for index, line in enumerate(cite.file_lines(repo, path) or [], 1):
            source_terms = sorted(_terms(line))
            matched = 0
            unused = set(source_terms)
            for term in answer_terms:
                best = None
                for source in unused:
                    similarity = _term_similarity(term, source, H.ANSWER_TRIGRAM_THRESHOLD)
                    if similarity and (best is None or similarity > best[0]):
                        best = (similarity, source)
                if best:
                    matched += 1
                    unused.remove(best[1])
            if matched >= H.ANSWER_MIN_MATCHES:
                citation = cite.code(repo, path, start_line=index, end_line=index)
                if citation:
                    lines.append((matched, path, index, citation))
    lines.sort(key=lambda row: (-row[0], row[1], row[2]))
    return [row[3] for row in lines[:3]]


def _term_similarity(left, right, trigram_threshold):
    """Return a score for exact, lightly stemmed, or character 3-gram matches."""
    if left == right:
        return 1.0
    if min(len(left), len(right)) >= 5:
        stems = ("ing", "ed", "es", "s")
        for suffix in stems:
            if left.endswith(suffix) and right == left[:-len(suffix)]:
                return 0.9
            if right.endswith(suffix) and left == right[:-len(suffix)]:
                return 0.9
    if min(len(left), len(right)) < 4:
        return 0.0
    grams_left = {left[i:i + 3] for i in range(len(left) - 2)}
    grams_right = {right[i:i + 3] for i in range(len(right) - 2)}
    score = len(grams_left & grams_right) / float(len(grams_left | grams_right) or 1)
    return score if score >= trigram_threshold else 0.0


def _tracked_text_paths(cite, repo):
    """Bound the scan and exclude binaries/large files; paths are read from Git, never executed."""
    from .gitio import git
    code, out = git(cite._repos[repo], "ls-tree", "-r", "--name-only", "main")
    if code:
        return []
    allowed = (".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rs", ".md", ".json", ".html", ".css", ".sql", ".sh")
    return [p for p in out.decode("utf-8", "replace").splitlines() if p.lower().endswith(allowed)][:300]

