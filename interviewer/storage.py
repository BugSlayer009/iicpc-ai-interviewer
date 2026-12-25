"""Lightweight SQLite persistence for the Probe AI local web workspace.

This module is used only by the local HTTP adapter (`webapp.py`) so saved
candidates, interview transcripts, and reports persist across server restarts.
The core IICPC harness (`copilot.py`, `main.py`, `entry.py`) does not use it.
"""
import json
import os
import shutil
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / ".probe_ai" / "workspace.db"

ALLOWED_MODES = {"copilot", "ai_only"}
ALLOWED_FOCUSES = {
    "project", "software_engineering", "backend", "frontend", "system_design",
    "data_structures", "computer_science", "database", "machine_learning", "custom",
}
MAX_NOTES_LENGTH = 10000


class WorkspaceStore:
    def __init__(self, db_path=None):
        self.db_path = Path(db_path or os.environ.get("PROBE_AI_DB", DEFAULT_DB_PATH))
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self):
        conn = sqlite3.connect(str(self.db_path), timeout=5.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with closing(self._connect()) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS interviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    candidate_id TEXT NOT NULL,
                    repo_name TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    focus TEXT NOT NULL,
                    duration_minutes INTEGER NOT NULL,
                    verdict TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    brief_json TEXT NOT NULL,
                    transcript_json TEXT NOT NULL,
                    report_json TEXT NOT NULL,
                    github_json TEXT,
                    session_notes TEXT NOT NULL DEFAULT ''
                )
                """
            )
            columns = {row["name"] for row in conn.execute("PRAGMA table_info(interviews)").fetchall()}
            if "job_description" not in columns:
                conn.execute("ALTER TABLE interviews ADD COLUMN job_description TEXT NOT NULL DEFAULT ''")
            conn.commit()

    def save_interview(self, *, candidate_id, repo_name, mode, focus, duration_minutes,
                       brief, transcript, report, github=None, session_notes="", job_description=""):
        verdict = str((report or {}).get("verdict") or "Inconclusive")
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with closing(self._connect()) as conn:
            cur = conn.execute(
                """
                INSERT INTO interviews (
                    candidate_id, repo_name, mode, focus, duration_minutes,
                    verdict, created_at, brief_json, transcript_json, report_json,
                    github_json, session_notes, job_description
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    candidate_id or "Candidate",
                    repo_name or "repository",
                    mode or "copilot",
                    focus or "project",
                    int(duration_minutes or 30),
                    verdict,
                    created_at,
                    json.dumps(brief or {}),
                    json.dumps(transcript or []),
                    json.dumps(report or {}),
                    json.dumps(github) if github is not None else None,
                    session_notes or "",
                    str(job_description or ""),
                ),
            )
            conn.commit()
            return cur.lastrowid

    def list_interviews(self, limit=50, offset=0):
        with closing(self._connect()) as conn:
            rows = conn.execute(
                """
                SELECT id, candidate_id, repo_name, mode, focus, duration_minutes,
                       verdict, created_at, brief_json, transcript_json, report_json,
                       github_json, session_notes, job_description
                FROM interviews
                ORDER BY id DESC
                LIMIT ?
                """,
                (int(limit),),
            ).fetchall()
        items = []
        for row in rows:
            items.append({
                "id": row["id"],
                "candidate_id": row["candidate_id"],
                "repo_name": row["repo_name"],
                "mode": row["mode"],
                "focus": row["focus"],
                "duration_minutes": row["duration_minutes"],
                "verdict": row["verdict"],
                "created_at": row["created_at"],
                "brief": json.loads(row["brief_json"]),
                "transcript": json.loads(row["transcript_json"]),
                "report": json.loads(row["report_json"]),
                "github": json.loads(row["github_json"]) if row["github_json"] else None,
                "session_notes": row["session_notes"],
                "job_description": row["job_description"],
            })
        return items

    def delete_interview(self, interview_id):
        with closing(self._connect()) as conn:
            cur = conn.execute("DELETE FROM interviews WHERE id = ?", (int(interview_id),))
            conn.commit()
            return cur.rowcount > 0

    def get_interview(self, interview_id):
        """Return a single interview dict by id, or None if not found."""
        with closing(self._connect()) as conn:
            row = conn.execute(
                """
                SELECT id, candidate_id, repo_name, mode, focus, duration_minutes,
                       verdict, created_at, brief_json, transcript_json, report_json,
                       github_json, session_notes, job_description
                FROM interviews
                WHERE id = ?
                """,
                (int(interview_id),),
            ).fetchone()
        if row is None:
            return None
        return self._row_to_item(row)

    @staticmethod
    def _row_to_item(row):
        return {
            "id": row["id"],
            "candidate_id": row["candidate_id"],
            "repo_name": row["repo_name"],
            "mode": row["mode"],
            "focus": row["focus"],
            "duration_minutes": row["duration_minutes"],
            "verdict": row["verdict"],
            "created_at": row["created_at"],
            "brief": json.loads(row["brief_json"]),
            "transcript": json.loads(row["transcript_json"]),
            "report": json.loads(row["report_json"]),
            "github": json.loads(row["github_json"]) if row["github_json"] else None,
            "session_notes": row["session_notes"],
            "job_description": row["job_description"],
        }

    def update_interview(self, interview_id, **fields):
        allowed = {
            "candidate_id", "repo_name", "mode", "focus", "duration_minutes",
            "verdict", "brief", "transcript", "report", "github", "session_notes",
            "job_description",
        }
        updates = []
        params = []
        for key, value in fields.items():
            if key not in allowed:
                raise ValueError("Unknown field: %s" % key)
            if key == "candidate_id" and len(str(value)) > 100:
                raise ValueError("candidate_id must be 100 characters or fewer")
            if key == "repo_name" and len(str(value)) > 100:
                raise ValueError("repo_name must be 100 characters or fewer")
            if key == "mode" and value not in ALLOWED_MODES:
                raise ValueError("mode must be 'copilot' or 'ai_only'")
            if key == "focus" and value not in ALLOWED_FOCUSES:
                raise ValueError("Choose a supported interview focus")
            if key == "duration_minutes":
                try:
                    value = int(value)
                except (TypeError, ValueError):
                    raise ValueError("duration_minutes must be a number")
                if value not in (15, 30, 45, 60):
                    raise ValueError("duration_minutes must be 15, 30, 45, or 60")
            if key == "session_notes" and len(str(value)) > MAX_NOTES_LENGTH:
                raise ValueError("session_notes must be %d characters or fewer" % MAX_NOTES_LENGTH)
            if key == "job_description" and len(str(value)) > 50000:
                raise ValueError("job_description must be 50,000 characters or fewer")
            if key in ("brief", "transcript", "report", "github"):
                value = json.dumps(value if value is not None else ({} if key != "github" else None))
            updates.append("%s = ?" % key)
            params.append(value)
        if not updates:
            return False
        params.append(int(interview_id))
        with closing(self._connect()) as conn:
            cur = conn.execute(
                "UPDATE interviews SET %s WHERE id = ?" % ", ".join(updates),
                params,
            )
            conn.commit()
            return cur.rowcount > 0

    def count_interviews(self, candidate_id=None, repo_name=None, verdict=None,
                         mode=None, focus=None, from_date=None, to_date=None):
        """Count interviews matching optional filters."""
        conditions, params = self._filter_conditions(candidate_id, repo_name, verdict,
                                                      mode, focus, from_date, to_date)
        where = "WHERE " + " AND ".join(conditions) if conditions else ""
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM interviews %s" % where, params).fetchone()
        return int(row["cnt"])

    @staticmethod
    def _filter_conditions(candidate_id, repo_name, verdict, mode, focus, from_date, to_date):
        conditions, params = [], []
        if candidate_id:
            conditions.append("candidate_id = ?")
            params.append(candidate_id)
        if repo_name:
            conditions.append("repo_name = ?")
            params.append(repo_name)
        if verdict:
            conditions.append("verdict = ?")
            params.append(verdict)
        if mode:
            conditions.append("mode = ?")
            params.append(mode)
        if focus:
            conditions.append("focus = ?")
            params.append(focus)
        if from_date:
            conditions.append("created_at >= ?")
            params.append(from_date)
        if to_date:
            conditions.append("created_at <= ?")
            params.append(to_date)
        return conditions, params

    def search_interviews(self, candidate_id=None, repo_name=None, verdict=None,
                          mode=None, focus=None, from_date=None, to_date=None,
                          limit=50, offset=0):
        """Return interviews matching optional filters with pagination."""
        conditions, params = self._filter_conditions(candidate_id, repo_name, verdict,
                                                      mode, focus, from_date, to_date)
        where = "WHERE " + " AND ".join(conditions) if conditions else ""
        with closing(self._connect()) as conn:
            rows = conn.execute(
                """
                SELECT id, candidate_id, repo_name, mode, focus, duration_minutes,
                       verdict, created_at, brief_json, transcript_json, report_json,
                       github_json, session_notes, job_description
                FROM interviews %s
                ORDER BY id DESC
                LIMIT ? OFFSET ?
                """ % where,
                params + [int(limit), int(offset)],
            ).fetchall()
        return [self._row_to_item(row) for row in rows]

    def backup(self, dest_path):
        """Copy the database file to dest_path. Returns the destination path."""
        dest = Path(dest_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(self.db_path), str(dest))
        return str(dest)

    def restore(self, src_path):
        """Replace the current database with src_path. Re-initializes schema."""
        src = Path(src_path)
        if not src.is_file():
            raise FileNotFoundError("Backup file not found: %s" % src)
        shutil.copy2(str(src), str(self.db_path))
        self._init_db()