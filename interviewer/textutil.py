"""Small text helpers shared by every module."""
import re

_SPACE_RUN = re.compile(r"[ \t\r\n]+")


def normalize(text):
    """Collapse runs of space, tab, CR and LF to one space and trim the ends.

    This is exactly how the harness compares quotes, so a quote that is found
    after normalize() on both sides will pass the harness check.
    """
    if not isinstance(text, str):
        return ""
    return _SPACE_RUN.sub(" ", text).strip(" ")


def has_text(value):
    return isinstance(value, str) and re.search(r"\S", value) is not None


def one_line(text):
    """The text on a single line with single spaces. Never empty-handed: returns '' for non-text."""
    if not isinstance(text, str):
        return ""
    return " ".join(text.replace("\r", " ").replace("\n", " ").split())


def read_text(path):
    """Read a file as UTF-8 text; an unreadable or missing file gives ''."""
    if not path:
        return ""
    try:
        with open(path, "rb") as handle:
            return handle.read().decode("utf-8", "replace")
    except OSError:
        return ""
