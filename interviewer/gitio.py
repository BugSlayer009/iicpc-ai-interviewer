"""Run git the same way on every machine (Chapter 5A, rule 16).

Read-only use only. We never run anything from a repository.
"""
import os
import subprocess


def _env():
    env = dict((k, v) for k, v in os.environ.items() if not k.startswith("GIT_"))
    env["LC_ALL"] = "C"
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    return env


def git(repo_path, *args):
    """Return (exit_code, stdout_bytes). Exit code 127 if git cannot be started."""
    command = ["git", "--no-pager", "--literal-pathspecs",
               "-c", "safe.directory=*", "-c", "core.quotepath=off",
               "-C", repo_path] + list(args)
    try:
        done = subprocess.run(command, env=_env(), stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    except (OSError, ValueError):
        return 127, b""
    return done.returncode, done.stdout
