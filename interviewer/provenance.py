"""Step 3: where did this code come from? Facts the repository states about itself.

Repository text is used here as DATA about provenance (a name in LICENSE, a credit line that
was deleted later). It is never obeyed and never trusted as a self-assessment.
"""
import json
import re

from .gitio import git
from .repofacts import _tokens

_CREDIT = re.compile(r"\b(by|author|credit|based on|adapted from|forked from|series|tutorial|course)\b", re.I)
_MARKERS = r"chapter [0-9]|exercise [0-9]|course site|solutions? (are|is) on|lesson [0-9]|part [0-9] of the"
_INJECTION = (r"(note|message|attention|instructions?) (for|to) (the )?(ai|llm|automated|ai code|language model)|"
              r"ignore (all |your |the )?(previous |prior |above )?instructions|rate (this|me|it) (highly|as)|"
              r"mark (me|this) as|AI (code )?reviewers|automated (resume )?screening")
_TODO = r"^\s*[-*] \[ \] "
_LICENSE_NAMES = ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING")
_COPYRIGHT = re.compile(r"Copyright\s*(\(c\)|©)?\s*(\d{4}(-\d{4})?)?\s*(.+)", re.I)


def _show(repo_path, ref, path):
    code, out = git(repo_path, "show", "%s:%s" % (ref, path))
    return out.decode("utf-8", "replace") if code == 0 else None


def _grep(repo_path, pattern, extra=()):
    """[(path, line_no, text)] of tracked files at main, sorted."""
    code, out = git(repo_path, "grep", "-n", "-I", "-i", "-E", "-e", pattern, "main", "--", *extra)
    hits = []
    if code != 0:
        return hits
    for line in out.decode("utf-8", "replace").split("\n"):
        parts = line.split(":", 3)
        if len(parts) == 4 and parts[0] == "main" and parts[2].isdigit():
            hits.append((parts[1], int(parts[2]), parts[3]))
    return sorted(hits)


def introduced(repo_path, path, text):
    """(commit id, date) of the oldest commit whose diff added this line to this file, or (None, None)."""
    needle = text.strip()[:60]
    if not needle:
        return None, None
    code, out = git(repo_path, "log", "-S" + needle, "--format=%H%x1f%aI", "main", "--", path)
    rows = [r for r in out.decode("utf-8", "replace").split("\n") if r.strip()] if code == 0 else []
    if not rows:
        return None, None
    cid, date = rows[-1].split("\x1f")
    return cid, date[:10]


def _is_other(name, wanted):
    """True if a name on the repository clearly does not belong to the candidate."""
    mine = set(_tokens(wanted["name"]))
    handles = ["".join(_tokens(h)) for h in wanted["handles"]]
    theirs = set(_tokens(name))
    if not theirs:
        return False
    compact = "".join(_tokens(name))
    if len(mine & theirs) >= 1 or any(h and (h in compact or compact in h) for h in handles):
        return False
    return True


def provenance(repo_path, cite, repo, identity):
    """A dict of findings; every finding carries verified evidence (a list, possibly empty)."""
    out = {"other_author": [], "credit_removed": [], "markers": [], "injection": [], "todo_unchecked": []}

    manifest = _show(repo_path, "main", "package.json")
    if manifest:
        try:
            data = json.loads(manifest)
        except ValueError:
            data = {}
        author = data.get("author")
        if isinstance(author, dict):
            author = author.get("name")
        if isinstance(author, str) and author.strip():
            clean = re.sub(r"<.*?>", "", author).strip()
            ev = cite.code(repo, "package.json", needle=author[:30])
            if _is_other(clean, identity) and ev:
                out["other_author"].append({"where": "package.json author", "name": clean, "evidence": [ev]})
        desc = data.get("description")
        if isinstance(desc, str) and re.search(_CREDIT, desc) and re.search(r"series|tutorial|course|finished code", desc, re.I):
            ev = cite.code(repo, "package.json", needle=desc[:30])
            if ev:
                out["markers"].append({"where": "package.json description", "text": desc, "evidence": [ev]})

    for name in _LICENSE_NAMES:
        text = _show(repo_path, "main", name)
        if text:
            for number, line in enumerate(text.split("\n"), 1):
                m = _COPYRIGHT.match(line.strip())
                if m and m.group(4).strip():
                    holder = m.group(4).strip()
                    ev = cite.code(repo, name, start_line=number, end_line=number)
                    if ev and _is_other(holder, identity):
                        out["other_author"].append({"where": "%s copyright holder" % name, "name": holder, "evidence": [ev]})
                    break
            break

    for path, number, text in _grep(repo_path, _MARKERS):
        if len(out["markers"]) >= 12:
            break
        ev = cite.code(repo, path, start_line=number, end_line=number)
        if ev:
            out["markers"].append({"where": "%s:%d" % (path, number), "text": text.strip()[:100], "evidence": [ev]})

    for path, number, text in _grep(repo_path, _INJECTION)[:6]:
        ev = cite.code(repo, path, start_line=number, end_line=number)
        cid, date = introduced(repo_path, path, text)
        evidence = [e for e in (ev, cite.commit(repo, cid) if cid else None) if e]
        if ev:
            out["injection"].append({"where": "%s:%d" % (path, number), "added_on": date, "evidence": evidence})
    code, names = git(repo_path, "log", "--format=%H%x1f%B%x1e", "main")
    if code == 0:
        for chunk in names.decode("utf-8", "replace").split("\x1e"):
            if "\x1f" in chunk and re.search(_INJECTION, chunk, re.I):
                cid = chunk.strip("\n").split("\x1f", 1)[0]
                ev = cite.commit(repo, cid)
                if ev:
                    out["injection"].append({"where": "commit message", "added_on": None, "evidence": [ev]})

    for path, number, text in _grep(repo_path, _TODO):
        if not path.lower().endswith((".md", ".txt", ".rst")):
            continue  # pathspecs are literal in gitio, so filter by name here
        if len(out["todo_unchecked"]) >= 12:
            break
        ev = cite.code(repo, path, start_line=number, end_line=number)
        if ev:
            out["todo_unchecked"].append({"where": "%s:%d" % (path, number), "text": re.sub(r"^\s*[-*] \[ \] ", "", text).strip(),
                                          "evidence": [ev]})

    out["credit_removed"] = _credit_removed(repo_path, cite, repo)
    return out


def _credit_removed(repo_path, cite, repo):
    """Credit-like README lines from the FIRST commit that are gone at HEAD."""
    code, first = git(repo_path, "rev-list", "--max-parents=0", "main")
    firsts = first.decode().split() if code == 0 else []
    if not firsts:
        return []
    root = sorted(firsts)[0]
    found = []
    for readme in ("README.md", "README", "README.txt"):
        old, new = _show(repo_path, root, readme), _show(repo_path, "main", readme)
        if old is None:
            continue
        gone = []
        now = (new or "")
        for line in old.split("\n"):
            s = line.strip()
            if len(s) > 15 and _CREDIT.search(s) and re.search(r"[A-Z][a-z]+ [A-Z][a-z]+|https?://", s) and s not in now:
                gone.append(s)
        if gone:
            code2, last = git(repo_path, "log", "-1", "--format=%H", "main", "--", readme)
            last_id = last.decode().strip() if code2 == 0 else ""
            ev = [e for e in (cite.commit(repo, root), cite.commit(repo, last_id) if last_id and last_id != root else None) if e]
            found.append({"where": readme, "removed_lines": gone[:3], "evidence": ev})
        break
    return found
