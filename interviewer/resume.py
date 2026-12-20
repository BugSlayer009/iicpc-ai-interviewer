"""Step 2 (baseline): read the resume text into projects, and match each to a repository.

This first version handles the layout of the six samples and a few variants
(no link, wrapped bullet lines, different bullet marks). Improve it in Step 2
by testing it on resumes you write in other layouts.
"""
import re

_URL = re.compile(r"https?://\S+")
_BARE_LINK = re.compile(r"^(?:https?://)?[a-z0-9.-]+\.[a-z]{2,}/\S+$", re.I)
_PROJECT_HEADING = re.compile(r"^\s*(personal\s+|academic\s+|selected\s+|technical\s+|key\s+)?projects?(\s+experience)?\s*:?\s*$", re.I)
_BULLET_MARKS = ("- ", "* ", "\u2022 ", "\u2013 ")


def _is_heading(line):
    s = line.strip()
    return (bool(s) and len(s) <= 40 and s.upper() == s and re.search(r"[A-Z]", s) is not None
            and _URL.search(s) is None and not s.startswith(("-", "*", "\u2022")))


def _name_of(title):
    return re.split(r"\s+[-\u2013\u2014|:]\s+|\s*\(", title, maxsplit=1)[0].strip()


def parse_projects(text):
    """Return [{'title','name','url','bullets'}] in resume order."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    start = None
    for index, line in enumerate(lines):
        if _PROJECT_HEADING.match(line):
            start = index + 1
            break
    if start is None:
        return []
    projects, current = [], None
    for line in lines[start:]:
        stripped = line.strip()
        if not stripped:
            continue
        if _is_heading(line):
            break
        if stripped.startswith(_BULLET_MARKS):
            if current is not None:
                current["bullets"].append(stripped[2:].strip())
        elif _URL.fullmatch(stripped) or _BARE_LINK.match(stripped):
            if current is not None and current["url"] is None:
                current["url"] = stripped
        elif line[:1] in (" ", "\t") and current is not None and current["bullets"]:
            current["bullets"][-1] += " " + stripped
        else:
            current = {"title": stripped, "name": _name_of(stripped), "url": None, "bullets": [],
                       "period": parse_period(stripped)}
            projects.append(current)
    return projects


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _canon(url):
    url = url.strip().rstrip("/").lower()
    return url[:-4] if url.endswith(".git") else url


def match_repos(projects, repos):
    """Set project['repo'] to a repository name or None. Returns the repos nobody matched.

    Order of tests: same link, same last part of the link, same slug of the project name.
    A repository is used at most once.
    """
    by_url = dict((_canon(r["url"]), r["name"]) for r in repos if r.get("url"))
    names = [r["name"] for r in repos]
    used = set()
    for project in projects:
        found = None
        if project["url"]:
            found = by_url.get(_canon(project["url"]))
            if found is None:
                tail = _slug(project["url"].rstrip("/").split("/")[-1])
                found = tail if tail in names else None
        if found is None and _slug(project["name"]) in names:
            found = _slug(project["name"])
        if found in used:
            found = None
        project["repo"] = found
        if found:
            used.add(found)
    return [name for name in names if name not in used]


_MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
_MONTH_YEAR = re.compile(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{4})\b", re.I)
_HANDLE = re.compile(r"(?:https?://)?[a-z0-9.-]+\.[a-z]{2,}/([A-Za-z0-9_.-]+)", re.I)


def parse_period(title):
    """('2026-02', '2026-03') from a project title such as 'X (Feb 2026 - Mar 2026)'; None if absent."""
    found = _MONTH_YEAR.findall(title)
    if not found:
        return None
    def ym(item):
        return "%s-%02d" % (item[1], _MONTHS.index(item[0][:3].lower()) + 1)
    return ym(found[0]), ym(found[-1])


def parse_identity(text):
    """The candidate's name and link handles, used ONLY to find the candidate's own commits.

    Name, college, gender and place are never used to judge anything.
    """
    lines = [l.strip() for l in text.replace("\r\n", "\n").split("\n") if l.strip()]
    name = lines[0] if lines and "@" not in lines[0] and "http" not in lines[0] else ""
    handles = []
    for line in lines[:6] + [l for l in lines if l.startswith(("http", "gitforge"))]:
        for handle in _HANDLE.findall(line):
            if handle not in handles:
                handles.append(handle)
    return {"name": name, "handles": handles}
