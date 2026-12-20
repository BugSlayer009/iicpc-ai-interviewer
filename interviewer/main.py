"""Docker / command entry: one JSON request per line on stdin, one reply per line on stdout.

Standard output is reserved for replies. Logs go to standard error.
"""
import json
import sys
import traceback

from .copilot import Copilot

METHODS = ("start", "suggest", "asked", "record", "notes", "report", "rank")


def main():
    copilot = Copilot()
    for raw in sys.stdin.buffer:
        if not raw.strip():
            continue
        try:
            request = json.loads(raw.decode("utf-8"))
            if request["method"] not in METHODS:
                raise ValueError("unknown method %r" % (request["method"],))
            result = getattr(copilot, request["method"])(**request["params"])
            reply = {"result": {} if result is None else result}
        except Exception as exc:  # report the problem, keep the process alive
            traceback.print_exc(file=sys.stderr)
            reply = {"error": {"message": "%s: %s" % (type(exc).__name__, exc)}}
        sys.stdout.buffer.write(json.dumps(reply).encode("ascii") + b"\n")  # ASCII escapes any text
        sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
