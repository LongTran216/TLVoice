"""Bounded, optional local checkpoint for exact text-review batches."""
import hashlib
import json
import sqlite3
from pathlib import Path

POLICY = 'subtitle-review-v1-rc472'

class Checkpoint:
    def __init__(self, path, namespace):
        self.path = Path(path) if path else None
        self.namespace = namespace
        self.errors = 0

    def key(self, endpoint, model, prompt):
        raw = json.dumps([POLICY, self.namespace, endpoint, model, prompt], ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(raw.encode()).hexdigest()

    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=2)
        try:
            db.execute('CREATE TABLE IF NOT EXISTS batches (key TEXT PRIMARY KEY, payload TEXT NOT NULL, touched INTEGER DEFAULT (unixepoch()))')
        except Exception:
            db.close(); raise
        return db

    def get(self, key):
        if not self.path: return None
        try:
            from contextlib import closing
            with closing(self.connect()) as db, db:
                row = db.execute('SELECT payload FROM batches WHERE key=?', (key,)).fetchone()
                if row:
                    db.execute('UPDATE batches SET touched=unixepoch() WHERE key=?', (key,))
                    if len(row[0]) <= 262144: return json.loads(row[0])
        except (OSError, sqlite3.Error, ValueError, TypeError): self.errors += 1
        return None

    def put(self, key, result):
        if not self.path: return
        try:
            from contextlib import closing
            payload = json.dumps(result, ensure_ascii=False)
            if len(payload) > 262144: return
            with closing(self.connect()) as db, db:
                db.execute('INSERT OR REPLACE INTO batches(key,payload) VALUES (?,?)', (key,payload))
                db.execute('DELETE FROM batches WHERE key IN (SELECT key FROM batches ORDER BY touched DESC, rowid DESC LIMIT -1 OFFSET 2048)')
        except (OSError, sqlite3.Error, ValueError, TypeError): self.errors += 1
