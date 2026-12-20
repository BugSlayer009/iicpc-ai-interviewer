"""Conservative, deterministic resume claim checks against tracked repository text."""
import re

from .cite import keep

_STOP = set("about after again against all also and are because been before being between both built by can code did does done each for from had has have her here how into its just more most not of on one only our own project projects repository should that the their them then there these they this through was were what when where which while with worked you your".split())


def _terms(text):
    return {w for w in re.findall(r"[a-z0-9]{3,}", text.lower()) if w not in _STOP}


def check_claim(repo, claim, cite):
    """Return verified or unverifiable. Absence of a match is never contradiction."""
    lines = []
    for path in sorted(cite._repos.get(repo, "") and _tracked_text_paths(cite, repo) or []):
        content = cite.file_lines(repo, path) or []
        claim_terms = _terms(claim)
        for index, line in enumerate(content, 1):
            overlap = claim_terms & _terms(line)
            # Two generic words such as "Redis cache" are weak evidence for a
            # much broader performance claim. Require three meaningful terms
            # before calling a resume statement text-supported.
            if len(overlap) >= 3:
                ev = cite.code(repo, path, start_line=index, end_line=index)
                if ev:
                    lines.append((len(overlap), path, index, ev))
    lines.sort(key=lambda x: (-x[0], x[1], x[2]))
    if lines:
        best = lines[:3]
        return "verified", keep(*(x[3] for x in best))
    return "unverifiable", []


def _tracked_text_paths(cite, repo):
    """Bound the scan and exclude binaries/large files; paths are read from Git, never executed."""
    from .gitio import git
    code, out = git(cite._repos[repo], "ls-tree", "-r", "--name-only", "main")
    if code:
        return []
    allowed = (".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rs", ".md", ".json", ".html", ".css", ".sql", ".sh")
    return [p for p in out.decode("utf-8", "replace").splitlines() if p.lower().endswith(allowed)][:300]

