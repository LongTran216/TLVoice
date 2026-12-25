import logging
_logger = logging.getLogger(__name__)
from contextlib import contextmanager
from datetime import datetime
import json
import sqlite3

from .config import DB_PATH


def connect():
    """Open a configured SQLite connection with WAL mode and busy timeout."""
    conn = sqlite3.connect(DB_PATH, timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout=5000")
    try:
        conn.execute("PRAGMA journal_mode=WAL")
    except sqlite3.OperationalError:
        pass
    return conn


@contextmanager
def _session():
    """Commit/rollback and always close the SQLite connection."""
    conn = connect()
    try:
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with _session() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS voices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            reference_path TEXT NOT NULL,
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            source_text TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL,
            status TEXT NOT NULL,
            output_path TEXT,
            created_at TEXT NOT NULL,
            error TEXT DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON jobs(created_at DESC);
        CREATE TABLE IF NOT EXISTS voice_settings (
            name TEXT PRIMARY KEY,
            tags TEXT DEFAULT '',
            settings_json TEXT DEFAULT '{}'
        );
        CREATE TABLE IF NOT EXISTS project_settings (
            name TEXT PRIMARY KEY,
            voice TEXT DEFAULT '',
            settings_json TEXT DEFAULT '{}',
            updated_at TEXT NOT NULL
        );
        """)


def save_project(name, voice, settings=None):
    with _session() as db:
        db.execute(
            "INSERT INTO project_settings(name,voice,settings_json,updated_at) VALUES(?,?,?,?) "
            "ON CONFLICT(name) DO UPDATE SET voice=excluded.voice,settings_json=excluded.settings_json,updated_at=excluded.updated_at",
            (name, voice, json.dumps(settings or {}), datetime.now().isoformat(timespec='seconds')),
        )


def list_projects():
    with _session() as db:
        return [dict(row) for row in db.execute('SELECT * FROM project_settings ORDER BY updated_at DESC')]


def set_voice_tags(name, tags):
    with _session() as db:
        db.execute(
            "INSERT INTO voice_settings(name,tags) VALUES(?,?) "
            "ON CONFLICT(name) DO UPDATE SET tags=excluded.tags",
            (name, tags),
        )


def list_jobs(limit=100):
    bounded = max(1, min(int(limit), 1000))
    with _session() as db:
        return [dict(row) for row in db.execute('SELECT * FROM jobs ORDER BY id DESC LIMIT ?', (bounded,))]


def add_voice(name: str, path: str, notes: str = ""):
    with _session() as db:
        db.execute(
            "INSERT INTO voices(name, reference_path, notes, created_at) VALUES(?,?,?,?) "
            "ON CONFLICT(name) DO UPDATE SET reference_path=excluded.reference_path, notes=excluded.notes",
            (name, path, notes, datetime.now().isoformat(timespec="seconds")),
        )


def list_voices():
    with _session() as db:
        return [dict(row) for row in db.execute("SELECT * FROM voices ORDER BY name")]


def get_voice(name: str):
    with _session() as db:
        row = db.execute("SELECT * FROM voices WHERE name=?", (name,)).fetchone()
        return dict(row) if row else None


def add_job(kind: str, status: str, output_path: str = "", error: str = ""):
    with _session() as db:
        db.execute(
            "INSERT INTO jobs(kind,status,output_path,created_at,error) VALUES(?,?,?,?,?)",
            (kind, status, output_path, datetime.now().isoformat(timespec="seconds"), error),
        )
