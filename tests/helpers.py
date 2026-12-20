"""Test helpers: build a tiny git repository with scripted content."""
import os
import subprocess
import tempfile


def make_repo(files, branch="main"):
    """Create a repository with one commit holding `files` ({path: text}); return (path, sha)."""
    folder = tempfile.mkdtemp(prefix="iicpc-test-repo-")
    run = lambda *a: subprocess.run(["git", "-C", folder] + list(a), check=True, capture_output=True,
                                    env=dict(os.environ, GIT_AUTHOR_NAME="T", GIT_AUTHOR_EMAIL="t@example.com",
                                             GIT_COMMITTER_NAME="T", GIT_COMMITTER_EMAIL="t@example.com"))
    run("init", "-q", "-b", branch)
    for path, text in files.items():
        full = os.path.join(folder, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
    run("add", "-A")
    run("commit", "-q", "-m", "first")
    sha = subprocess.run(["git", "-C", folder, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    return folder, sha


def make_history(commits, branch="main"):
    """commits: list of dicts {files, msg, author, email, date}. Returns (path, [commit ids oldest first])."""
    folder = tempfile.mkdtemp(prefix="iicpc-test-hist-")
    base = dict(os.environ)

    def run(*a, **env):
        return subprocess.run(["git", "-C", folder] + list(a), check=True, capture_output=True, text=True,
                              env=dict(base, **env))
    run("init", "-q", "-b", branch)
    ids = []
    for c in commits:
        for path, text in c.get("files", {}).items():
            full = os.path.join(folder, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8", newline="") as handle:
                handle.write(text)
        for path in c.get("delete", []):
            os.remove(os.path.join(folder, path))
        run("add", "-A")
        who = dict(GIT_AUTHOR_NAME=c["author"], GIT_AUTHOR_EMAIL=c["email"], GIT_AUTHOR_DATE=c["date"],
                   GIT_COMMITTER_NAME=c["author"], GIT_COMMITTER_EMAIL=c["email"], GIT_COMMITTER_DATE=c["date"])
        run("commit", "-q", "--allow-empty", "-m", c["msg"], **who)
        ids.append(run("rev-parse", "HEAD").stdout.strip())
    return folder, ids
