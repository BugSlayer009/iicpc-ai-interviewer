"""Step 6 (baseline): the concrete requirements of the job, as exact text.

Bullets under 'Must have' and 'Nice to have' labels; if the job description has
no such labels, bullets under a heading that mentions requirements or skills.
"""
import re

_MUST = ("must have", "must-have", "required", "requirements: must have")
_NICE = ("nice to have", "nice-to-have", "good to have", "good-to-have", "preferred")
_FALLBACK_HEADING = re.compile(r"requirement|qualification|skills|what you", re.I)


def _label(line):
    low = line.strip().lower().rstrip(":").strip()
    if low in _MUST:
        return "must"
    if low in _NICE:
        return "nice"
    return None


def parse_requirements(text):
    """Return [{'text','kind'}] in the order of the job description."""
    found, kind = [], None
    for line in text.replace("\r\n", "\n").split("\n"):
        stripped = line.strip()
        label = _label(stripped)
        if label is not None:
            kind = label
        elif stripped.startswith("#"):
            kind = None
        elif stripped.startswith(("- ", "* ")):
            if kind is not None:
                found.append({"text": stripped[2:].strip(), "kind": kind})
        elif stripped:
            kind = None
    if found:
        return found
    fallback, active = [], False
    for line in text.replace("\r\n", "\n").split("\n"):
        stripped = line.strip()
        if stripped.startswith("#"):
            active = _FALLBACK_HEADING.search(stripped) is not None
        elif active and stripped.startswith(("- ", "* ")):
            fallback.append({"text": stripped[2:].strip(), "kind": "must"})
    return fallback
