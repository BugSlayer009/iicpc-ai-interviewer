"""Lightweight SQLite persistence for the Probe AI local web workspace.

This module is used only by the local HTTP adapter (`webapp.py`) so saved
candidates, interview transcripts, and reports persist across server restarts.
The core IICPC harness (`copilot.py`, `main.py`, `entry.py`) does not use it.
"""
import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / ".probe_ai" / "workspace.db"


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
            conn.commit()

    def save_interview(self, *, candidate_id, repo_name, mode, focus, duration_minutes,
                       brief, transcript, report, github=None, session_notes=""):
        verdict = str((report or {}).get("verdict") or "Inconclusive")
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with closing(self._connect()) as conn:
            cur = conn.execute(
                """
                INSERT INTO interviews (
                    candidate_id, repo_name, mode, focus, duration_minutes,
                    verdict, created_at, brief_json, transcript_json, report_json,
                    github_json, session_notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                ),
            )
            conn.commit()
            return cur.lastrowid

    def list_interviews(self, limit=50):
        with closing(self._connect()) as conn:
            rows = conn.execute(
                """
                SELECT id, candidate_id, repo_name, mode, focus, duration_minutes,
                       verdict, created_at, brief_json, transcript_json, report_json,
                       github_json, session_notes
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
            })
        return items

    def delete_interview(self, interview_id):
        with closing(self._connect()) as conn:
            cur = conn.execute("DELETE FROM interviews WHERE id = ?", (int(interview_id),))
            conn.commit()
            return cur.rowcount > 0
