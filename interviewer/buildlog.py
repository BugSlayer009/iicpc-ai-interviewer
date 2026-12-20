"""Extract compact, quoted build/run diagnostics from harness-provided logs."""
import re

from .cite import keep

_ERROR = re.compile(r"(error:|fatal:|traceback|exception|failed|cannot find|no such file|undefined reference|not found)", re.I)


def diagnose(repo, result, cite):
    if not result:
        return None
    status = result.get("status", "unknown")
    text = ""
    for field in ("build_log_path", "run_output_path"):
        path = result.get(field)
        if path:
            try:
                with open(path, "rb") as f:
                    text += f.read(512 * 1024).decode("utf-8", "replace") + "\n"
            except OSError:
                pass
    excerpts = []
    for line in text.splitlines():
        line = " ".join(line.split())
        if line and _ERROR.search(line) and line not in excerpts:
            excerpts.append(line[:240])
        if len(excerpts) == 3:
            break
    return {"status": status, "build_command": result.get("build_command", ""),
            "run_exit_code": result.get("run_exit_code"), "diagnostics": excerpts,
            "evidence": [e for e in (cite.build(repo, q) for q in excerpts) if e] or keep(cite.build_first(repo))}

