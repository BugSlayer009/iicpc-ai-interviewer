"""Step 3: facts about a repository, computed from git and nothing else.

Facts are neutral numbers and places. Interpretation happens later (claims, verdict rules).
Everything is sorted, so the same repository always gives the same facts.
"""
import datetime
import re

from .gitio import git

MAX_COMMITS = 3000
MAX_BLAME_FILES = 300
MAX_BLAME_BYTES = 200000
_SKIP_PARTS = ("node_modules/", "vendor/", "dist/", "build/", ".min.", "package-lock.json", "yarn.lock")
_BINARY_EXT = (".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".zip", ".bundle", ".woff", ".woff2", ".ttf", ".class", ".jar")
_FIX = re.compile(r"\b(fix|fixes|fixed|bug|handle|correct|repair|patch)\b", re.I)
_REVERT = re.compile(r"\brevert", re.I)
_TEST_PATH = re.compile(r"(^|/)(tests?|spec|__tests__)(/|_)|(_test|\.test|\.spec)\.|(^|/)test_", re.I)


def _text(repo_path, *args):
    code, out = git(repo_path, *args)
    return out.decode("utf-8", "replace") if code == 0 else ""


def commit_log(repo_path):
    """Newest first: [{id, author, email, date, subject, added, deleted, files, has_body}]."""
    raw = _text(repo_path, "log", "--format=@@%H%x1f%an%x1f%ae%x1f%aI%x1f%s", "--numstat", "main")
    commits, current = [], None
    for line in raw.split("\n"):
        if line.startswith("@@"):
            parts = line[2:].split("\x1f")
            if len(parts) < 5:
                continue
            current = {"id": parts[0], "author": parts[1], "email": parts[2], "date": parts[3], "subject": parts[4],
                       "added": 0, "deleted": 0, "files": 0, "has_body": False, "paths": []}
            commits.append(current)
        elif current is not None and "\t" in line:
            added, deleted, path = (line.split("\t", 2) + ["", ""])[:3]
            current["added"] += int(added) if added.isdigit() else 0
            current["deleted"] += int(deleted) if deleted.isdigit() else 0
            current["files"] += 1
            current["paths"].append(path)
        if len(commits) >= MAX_COMMITS:
            break
    bodies = _text(repo_path, "log", "--format=%H%x1f%b%x1e", "main").split("\x1e")
    has_body = {}
    for chunk in bodies:
        if "\x1f" in chunk:
            cid, body = chunk.strip("\n").split("\x1f", 1)
            has_body[cid] = bool(body.strip())
    for commit in commits:
        commit["has_body"] = has_body.get(commit["id"], False)
    return commits


def _days(first, last):
    try:
        a = datetime.date.fromisoformat(first[:10])
        b = datetime.date.fromisoformat(last[:10])
        return (b - a).days
    except ValueError:
        return 0


def blame_shares(repo_path):
    """Surviving lines per author at HEAD (bounded, sorted). Returns (list, files_used, truncated)."""
    listing = _text(repo_path, "ls-tree", "-r", "-l", "-z", "main").split("\0")
    files = []
    for entry in listing:
        meta, _tab, path = entry.partition("\t")
        fields = meta.split()
        if len(fields) < 4 or not path or fields[1] != "blob" or not fields[3].isdigit():
            continue
        if int(fields[3]) > MAX_BLAME_BYTES or path.lower().endswith(_BINARY_EXT):
            continue
        if any(part in path for part in _SKIP_PARTS):
            continue
        files.append(path)
    files.sort()
    truncated = len(files) > MAX_BLAME_FILES
    files = files[:MAX_BLAME_FILES]
    counts = {}
    for path in files:
        code, out = git(repo_path, "blame", "--line-porcelain", "-w", "main", "--", path)
        if code != 0:
            continue
        for line in out.split(b"\n"):
            if line.startswith(b"author "):
                name = line[7:].decode("utf-8", "replace")
                counts[name] = counts.get(name, 0) + 1
    total = sum(counts.values()) or 1
    shares = [{"author": a, "lines": n, "share": round(n / total, 4)}
              for a, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]
    return shares, len(files), truncated


def repo_facts(repo_path):
    commits = commit_log(repo_path)
    facts = {"commit_count": len(commits), "commits": commits}
    if not commits:
        facts.update({"authors": [], "blame": [], "blame_files": 0, "blame_truncated": False,
                      "first_commit": None, "last_commit": None, "first_date": None, "last_date": None,
                      "span_days": 0, "active_days": 0, "max_commit_id": None, "max_commit_share": 0.0,
                      "fix_commits": [], "revert_commits": [], "test_commits": [], "body_commits": 0})
        return facts
    oldest, newest = commits[-1], commits[0]
    authors = {}
    for c in commits:
        a = authors.setdefault(c["author"], {"name": c["author"], "email": c["email"], "commits": 0, "added": 0,
                                             "latest_commit": c["id"]})
        a["commits"] += 1
        a["added"] += c["added"]
    total_added = sum(c["added"] for c in commits) or 1
    biggest = max(commits, key=lambda c: (c["added"], c["id"]))
    shares, used, truncated = blame_shares(repo_path)
    facts.update({
        "authors": sorted(authors.values(), key=lambda a: (-a["commits"], a["name"])),
        "first_commit": oldest["id"], "last_commit": newest["id"],
        "first_date": oldest["date"][:10], "last_date": newest["date"][:10],
        "span_days": _days(oldest["date"], newest["date"]),
        "active_days": len(set(c["date"][:10] for c in commits)),
        "max_commit_id": biggest["id"], "max_commit_share": round(biggest["added"] / total_added, 4),
        "fix_commits": [c["id"] for c in commits if _FIX.search(c["subject"]) and not _REVERT.search(c["subject"])],
        "revert_commits": [c["id"] for c in commits if _REVERT.search(c["subject"])],
        "test_commits": [c["id"] for c in commits if any(_TEST_PATH.search(p) for p in c["paths"])],
        "body_commits": sum(1 for c in commits if c["has_body"]),
        "blame": shares, "blame_files": used, "blame_truncated": truncated,
    })
    return facts


def _tokens(text):
    return [t for t in re.split(r"[^a-z0-9]+", text.lower()) if t]


def match_identity(facts, name, handles):
    """Which git authors are the candidate? Returns (author names, basis).

    The name is used only to find the candidate's own commits. If nothing matches and there is
    a single author, that author is assumed (basis says so); otherwise ownership is 'unknown',
    which later steps treat as unclear, never as negative.
    """
    wanted = set(_tokens(name))
    compact_handles = set("".join(_tokens(h)) for h in handles if h)
    matched = []
    for author in facts.get("authors", []):
        a_tokens = set(_tokens(author["name"])) | set(_tokens(author["email"].split("@")[0]))
        a_compact = "".join(_tokens(author["name"]))
        e_compact = "".join(_tokens(author["email"].split("@")[0]))
        by_name = len(wanted & a_tokens) >= 2 or (wanted and "".join(sorted(wanted)) == "".join(sorted(set(_tokens(author["name"])))))
        by_handle = bool(compact_handles & {a_compact, e_compact}) or any(h and (h in a_compact or h in e_compact) and len(h) >= 5 for h in compact_handles)
        if by_name or by_handle:
            matched.append(author["name"])
    if matched:
        return sorted(matched), "name or link handle"
    if len(facts.get("authors", [])) == 1:
        return [facts["authors"][0]["name"]], "the only author (no name match)"
    return [], "unknown"


def candidate_share(facts, matched_names):
    return round(sum(b["share"] for b in facts.get("blame", []) if b["author"] in matched_names), 4)
