"""Loopback-only HTTP adapter for the live interview room MVP."""
import json
import os
import tempfile
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Timer
from urllib.parse import urlparse

from . import heuristics as H
from .copilot import Copilot
from .github_public import public_repository_facts
from .storage import WorkspaceStore

WEB_ROOT = Path(__file__).resolve().parent.parent / "web"
MAX_BODY = 1_000_000


class InterviewServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, db_path=None):
        super().__init__(address, Handler)
        self.store = WorkspaceStore(db_path=db_path)
        self.copilot = None
        self.session_files = None
        self.pending_question = False
        self.github_facts = None
        self.brief = None
        self.transcript = []
        self.candidate_id = "Candidate"
        self.repo_name = "repository"
        self.mode = "copilot"
        self.focus = "project"
        self.duration_minutes = 30
        self.session_notes = ""
        self.job_description = ""

    def clear_session(self):
        self.copilot = None
        self.pending_question = False
        self.github_facts = None
        self.brief = None
        self.transcript = []
        self.candidate_id = "Candidate"
        self.repo_name = "repository"
        self.mode = "copilot"
        self.focus = "project"
        self.duration_minutes = 30
        self.session_notes = ""
        self.job_description = ""
        if self.session_files:
            self.session_files.cleanup()
            self.session_files = None


class Handler(BaseHTTPRequestHandler):
    server_version = "IICPCInterviewRoom/0.1"

    def log_message(self, _format, *args):
        pass

    def send_json(self, status, value):
        data = json.dumps(value, ensure_ascii=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length < 0 or length > MAX_BODY:
            raise ValueError("Request is too large")
        value = json.loads(self.rfile.read(length).decode("utf-8"))
        if not isinstance(value, dict):
            raise ValueError("Expected a JSON object")
        return value

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/status":
            active = self.server.copilot is not None
            self.send_json(200, {"active": active, "brief": self.server.brief,
                                "suggestion": self.server.copilot.suggest() if active else None,
                                "github": self.server.github_facts, "pending": self.server.pending_question,
                                "transcript": self.server.transcript,
                                "candidate_id": getattr(self.server, "candidate_id", "Candidate"),
                                "repo_name": getattr(self.server, "repo_name", "repository"),
                                "mode": getattr(self.server, "mode", "copilot"),
                                "focus": getattr(self.server, "focus", "project"),
                                "duration_minutes": getattr(self.server, "duration_minutes", 30),
                                "session_notes": getattr(self.server, "session_notes", "")})
            return
        if path == "/api/history":
            store = getattr(self.server, "store", None)
            items = store.list_interviews() if store is not None else []
            self.send_json(200, {"items": items})
            return
        if path == "/api/heuristics":
            self.send_json(200, {"heuristics": [
                {"name": "BULK_COMMIT_SHARE", "value": H.BULK_COMMIT_SHARE, "description": "Share of added lines in one commit"},
                {"name": "BULK_MAX_COMMITS", "value": H.BULK_MAX_COMMITS, "description": "Maximum commits for bulk commit flag"},
                {"name": "PERIOD_GRACE_MONTHS", "value": H.PERIOD_GRACE_MONTHS, "description": "Months after resume period before flagging late commits"},
                {"name": "CLAIM_MIN_OVERLAP", "value": H.CLAIM_MIN_OVERLAP, "description": "Distinct meaningful words on one tracked line"},
                {"name": "ANSWER_MIN_MATCHES", "value": H.ANSWER_MIN_MATCHES, "description": "Distinct repository terms needed to ground an answer"},
                {"name": "ANSWER_TRIGRAM_THRESHOLD", "value": H.ANSWER_TRIGRAM_THRESHOLD, "description": "Character 3-gram similarity allowed for spelling variants"},
                {"name": "RANK_POINTS_OVERALL", "value": H.RANK_POINTS_OVERALL, "description": "Ranking weight for overall Author verdict"},
                {"name": "RANK_POINTS_PROJECT", "value": H.RANK_POINTS_PROJECT, "description": "Ranking weight per authored project"},
                {"name": "RANK_POINTS_SKILL", "value": H.RANK_POINTS_SKILL, "description": "Ranking weight per skill level"},
                {"name": "RANK_POINTS_JOB_FIT", "value": H.RANK_POINTS_JOB_FIT, "description": "Ranking weight per job-fit level"},
            ]})
            return
        if path not in ("/", "/index.html", "/app.js", "/scene3d.js", "/styles.css"):
            self.send_error(404)
            return
        filename = "index.html" if path == "/" else path.lstrip("/")
        target = (WEB_ROOT / filename).resolve()
        if target.parent != WEB_ROOT.resolve() or not target.is_file():
            self.send_error(404)
            return
        content_type = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
                        ".css": "text/css; charset=utf-8"}.get(target.suffix, "application/octet-stream")
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        try:
            payload = self.read_json()
            result = self.dispatch(urlparse(self.path).path, payload)
            self.send_json(200, result)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            self.send_json(400, {"error": str(exc)})
        except RuntimeError as exc:
            self.send_json(409, {"error": str(exc)})

    def dispatch(self, path, payload):
        if path == "/api/start":
            return self.start_session(payload)
        copilot = self.server.copilot
        if path == "/api/stop":
            self.server.clear_session()
            return {"stopped": True}
        if path == "/api/session-note":
            notes = str(payload.get("notes", ""))
            if len(notes) > 10000:
                raise ValueError("Private notes must be 10,000 characters or fewer")
            self.server.session_notes = notes
            return {"saved": True}
        if path == "/api/delete-session":
            store = getattr(self.server, "store", None)
            if store is None:
                raise RuntimeError("Workspace database is unavailable")
            deleted = store.delete_interview(int(payload.get("id")))
            return {"deleted": deleted}
        if path == "/api/compare":
            store = getattr(self.server, "store", None)
            items = store.list_interviews() if store is not None else []
            wanted_ids = set(int(i) for i in payload.get("ids", []) if str(i).isdigit())
            selected = [it for it in items if not wanted_ids or it["id"] in wanted_ids]
            if len(selected) < 2:
                raise ValueError("Select at least two saved interviews to compare")
            candidates = [str(it.get("candidate_id", "Candidate")).strip().casefold() for it in selected]
            if len(candidates) != len(set(candidates)):
                raise ValueError("Select one saved interview per candidate")
            job_keys = {" ".join(str(it.get("job_description", "")).split()).casefold() for it in selected}
            if "" in job_keys or len(job_keys) != 1:
                raise ValueError("Compare interviews that share the same saved job description")
            role = selected[0].get("job_description", "")
            rank_input = [{"candidate": f"{it['candidate_id']} (#{it['id']})", "report": it["report"]} for it in selected]
            ranked = Copilot().rank(role, rank_input)
            return {"ranking": ranked.get("ranking", []), "items": selected}
        if copilot is None:
            raise RuntimeError("Start an interview before sending turns")
        if path == "/api/save-session":
            store = getattr(self.server, "store", None)
            if store is None:
                raise RuntimeError("Workspace database is unavailable")
            report = copilot.report()
            row_id = store.save_interview(
                candidate_id=getattr(self.server, "candidate_id", "Candidate"),
                repo_name=getattr(self.server, "repo_name", "repository"),
                mode=getattr(self.server, "mode", "copilot"),
                focus=getattr(self.server, "focus", "project"),
                duration_minutes=getattr(self.server, "duration_minutes", 30),
                brief=getattr(self.server, "brief", {}),
                transcript=getattr(self.server, "transcript", []),
                report=report,
                github=getattr(self.server, "github_facts", None),
                session_notes=getattr(self.server, "session_notes", ""),
                job_description=getattr(self.server, "job_description", ""),
            )
            return {"id": row_id, "report": report}
        if path == "/api/suggest":
            return copilot.suggest()
        if path == "/api/asked":
            question = str(payload.get("question", "")).strip()
            if not question:
                raise ValueError("Question cannot be empty")
            self.server.pending_question = True
            copilot.asked(question)
            self.server.transcript.append({"speaker": "interviewer", "text": question,
                                           "time": datetime.now().astimezone().strftime("%H:%M")})
            return {"saved": True}
        if path == "/api/record":
            answer = str(payload.get("answer", "")).strip()
            if not self.server.pending_question:
                raise RuntimeError("Record a question before its answer")
            self.server.pending_question = False
            result = copilot.record(answer)
            self.server.transcript.append({"speaker": "candidate", "text": answer,
                                           "time": datetime.now().astimezone().strftime("%H:%M")})
            return result
        if path == "/api/notes":
            return copilot.notes()
        if path == "/api/report":
            return copilot.report()
        raise ValueError("Unknown API route")

    def start_session(self, payload):
        resume_text = str(payload.get("resume", "")).strip()
        job_text = str(payload.get("job", "")).strip()
        repo_name = str(payload.get("repo_name", "")).strip()
        repo_path = str(payload.get("repo_path", "")).strip()
        repo_url = str(payload.get("repo_url", "")).strip()
        github_login = str(payload.get("github_login", "")).strip()
        build_output = str(payload.get("build_output", "")).strip()
        candidate_id = str(payload.get("candidate_id", "")).strip()[:100] or "Candidate"
        mode = str(payload.get("mode", "copilot"))
        focus = str(payload.get("focus", "project"))
        focus_options = {"project", "software_engineering", "backend", "frontend", "system_design",
                         "data_structures", "computer_science", "database", "machine_learning", "custom"}
        if mode not in ("copilot", "ai_only"):
            raise ValueError("Interview mode must be copilot or ai_only")
        if focus not in focus_options:
            raise ValueError("Choose a supported interview focus")
        try:
            duration_minutes = int(payload.get("duration_minutes", 30))
        except (TypeError, ValueError):
            raise ValueError("Interview duration must be a number of minutes")
        if duration_minutes not in (15, 30, 45, 60):
            raise ValueError("Interview duration must be 15, 30, 45, or 60 minutes")
        if not resume_text or not job_text or not repo_name or not repo_path:
            raise ValueError("Resume, job description, repository name, and local repository path are required")
        if not os.path.isdir(repo_path):
            raise ValueError("The repository path is not an existing folder")
        files = tempfile.TemporaryDirectory(prefix="iicpc-session-")
        resume_path = os.path.join(files.name, "resume.txt")
        job_path = os.path.join(files.name, "job.txt")
        try:
            with open(resume_path, "w", encoding="utf-8") as handle:
                handle.write(resume_text)
            with open(job_path, "w", encoding="utf-8") as handle:
                handle.write(job_text)
            build_results = []
            if build_output:
                log_path = os.path.join(files.name, "build-output.txt")
                with open(log_path, "w", encoding="utf-8") as handle:
                    handle.write(build_output[:512 * 1024])
                build_results.append({"repo": repo_name, "status": "provided output", "build_command": "pasted by interviewer",
                                      "build_log_path": log_path, "run_output_path": None})
            copilot = Copilot()
            brief = copilot.start(
                resume={"text_path": resume_path},
                repos=[{"name": repo_name, "url": repo_url or None, "path": repo_path}],
                job_description={"path": job_path}, build_results=build_results, mode=mode)
        except Exception:
            files.cleanup()
            raise
        self.server.clear_session()
        self.server.session_files = files
        self.server.copilot = copilot
        self.server.brief = brief
        self.server.transcript = []
        self.server.candidate_id = candidate_id
        self.server.repo_name = repo_name
        self.server.mode = mode
        self.server.focus = focus
        self.server.duration_minutes = duration_minutes
        self.server.session_notes = ""
        self.server.job_description = job_text
        self.server.github_facts = public_repository_facts(repo_url, github_login) if repo_url else {
            "available": False, "reason": "No public GitHub repository URL was supplied."}
        return {"brief": brief, "suggestion": copilot.suggest(), "github": self.server.github_facts,
                "candidate_id": candidate_id, "mode": mode, "focus": focus,
                "duration_minutes": duration_minutes}


def serve(host="127.0.0.1", port=8765):
    server = None
    last_error = None
    for candidate in range(port, port + 6):
        try:
            server = InterviewServer((host, candidate))
            port = candidate
            break
        except OSError as exc:
            last_error = exc
    if server is None:
        raise SystemExit("Could not open the local interview room on ports %d-%d: %s\n"
                         "Close another copy of the app, then try again. If Windows shows a firewall prompt, "
                         "allow Python on Private networks only." % (port, port + 5, last_error))
    url = "http://%s:%d" % (host, port)
    print("IICPC Interview Room: " + url, flush=True)
    print("Local server; close this window to stop it. Mic transcription depends on browser settings.")
    Timer(0.35, lambda: webbrowser.open(url, new=2)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.clear_session()
        server.server_close()


if __name__ == "__main__":
    serve()

