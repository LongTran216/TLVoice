"""Persistent, dependency-aware task records for VNVoice Studio 8.

No Qt dependency. A worker runner can use this store across restarts.
Only a task's owner may execute it; this store does not execute arbitrary code.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import sqlite3
import threading
import uuid
import os
import psutil

STATES = {'queued', 'validating', 'running', 'pausing', 'paused', 'retrying',
          'finalizing', 'completed', 'failed', 'cancelling', 'cancelled', 'interrupted', 'incomplete', 'needs_review'}
TRANSITIONS = {
    'queued': {'validating', 'cancelling', 'cancelled'},
    'validating': {'running', 'failed', 'cancelling'},
    'running': {'pausing', 'finalizing', 'failed', 'cancelling', 'interrupted'},
    'pausing': {'paused', 'failed', 'interrupted'},
    'paused': {'queued', 'cancelled'},
    'retrying': {'validating', 'failed'},
    'finalizing': {'completed', 'failed', 'interrupted', 'incomplete', 'needs_review'},
    'incomplete': set(), 'needs_review': set(),
    'failed': {'retrying', 'cancelled'},
    'interrupted': {'queued', 'cancelled'},
    'cancelling': {'cancelled', 'failed'},
    'cancelled': set(), 'completed': set(),
}

def _now():
    return datetime.now(timezone.utc).isoformat()

class JobStore:
    def __init__(self, db_path, *, recover_on_open=True, timeout=20):
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.timeout = max(.05, min(20., float(timeout)))
        with self._db() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS studio_jobs (
                id TEXT PRIMARY KEY, kind TEXT NOT NULL, state TEXT NOT NULL,
                payload TEXT NOT NULL, checkpoint TEXT NOT NULL DEFAULT '{}',
                progress REAL NOT NULL DEFAULT 0, attempts INTEGER NOT NULL DEFAULT 0,
                error TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL)''')
            columns = {r[1] for r in db.execute('PRAGMA table_info(studio_jobs)')}
            for name, decl in [('owner_pid','INTEGER'), ('owner_started','REAL'), ('owner_token','TEXT'), ('heartbeat','TEXT'), ('volatile','INTEGER NOT NULL DEFAULT 0')]:
                if name not in columns:
                    db.execute(f'ALTER TABLE studio_jobs ADD COLUMN {name} {decl}')
            db.execute('CREATE INDEX IF NOT EXISTS studio_jobs_created ON studio_jobs(created_at DESC)')
            db.execute('CREATE INDEX IF NOT EXISTS studio_jobs_state_updated ON studio_jobs(state, updated_at DESC)')
        if recover_on_open:
            self.recover()

    @contextmanager
    def _db(self, *, write=True):
        with self.lock:
            db = sqlite3.connect(self.path, timeout=self.timeout)
            try:
                db.row_factory = sqlite3.Row
                db.execute(f'PRAGMA busy_timeout={int(self.timeout*1000)}')
                if write:
                    db.execute('PRAGMA journal_mode=WAL')
                with db:
                    if write:
                        db.execute('BEGIN IMMEDIATE')
                    yield db
            finally:
                db.close()

    def create(self, kind, payload):
        if not kind or not isinstance(payload, dict):
            raise ValueError('Invalid job kind/payload')
        job_id = uuid.uuid4().hex
        with self._db() as db:
            db.execute('INSERT INTO studio_jobs (id,kind,state,payload,created_at,updated_at) VALUES (?,?,?,?,?,?)',
                       (job_id, kind, 'queued', json.dumps(payload, ensure_ascii=False), _now(), _now()))
        return job_id

    def reserve_volatile(self, kind):
        """Persist a session-bound GUI ticket, never callable, arguments or secrets."""
        if not isinstance(kind,str) or not kind or len(kind)>160:
            raise ValueError('Invalid GUI task kind')
        job_id, token = uuid.uuid4().hex, uuid.uuid4().hex
        pid = os.getpid()
        started = psutil.Process(pid).create_time()
        now = _now()
        with self._db() as db:
            db.execute("""INSERT INTO studio_jobs
                (id,kind,state,payload,created_at,updated_at,owner_pid,owner_started,owner_token,heartbeat,volatile)
                VALUES (?,?,?,?,?,?,?,?,?,?,1)""",
                (job_id,kind,'queued',json.dumps({'scope':'GUI execution audit; not replayable'}),now,now,pid,started,token,now))
        return job_id, token

    def cancel_volatile_batch(self, tickets):
        """Cancel queued reservations all-or-nothing."""
        with self._db() as db:
            for job_id,token in tickets:
                row=db.execute("""UPDATE studio_jobs SET state='cancelled',checkpoint=?,updated_at=?,
                    owner_pid=NULL,owner_started=NULL,owner_token=NULL,heartbeat=NULL
                    WHERE id=? AND owner_token=? AND owner_pid=? AND state='queued' AND volatile=1""",
                    (json.dumps({'publication_state':'not_published'}),_now(),job_id,token,os.getpid()))
                if row.rowcount != 1:
                    raise ValueError('GUI queue changed before cancellation')

    def start_volatile(self, job_id, token, kind):
        """Activate only the reservation created by the live GUI session."""
        with self._db() as db:
            row = db.execute("""UPDATE studio_jobs SET state='running',updated_at=?,heartbeat=?
                WHERE id=? AND owner_token=? AND owner_pid=? AND kind=? AND state='queued' AND volatile=1""",
                (_now(),_now(),job_id,token,os.getpid(),kind))
            if row.rowcount != 1:
                raise ValueError('GUI ticket unavailable, stale or already started')

    def stage_volatile(self, job_id, token, state, data, progress):
        if state not in {'completed','failed','cancelled','paused','incomplete','needs_review'} or not isinstance(data,dict) or not 0 <= progress < 1:
            raise ValueError('Invalid engine outcome')
        # Atomic handoff: no completed row may exist before GUI publication.
        data=dict(data,engine_outcome=state,publication_state='pending')
        with self._db() as db:
            row=db.execute("""UPDATE studio_jobs SET state='finalizing',checkpoint=?,progress=?,updated_at=?
                WHERE id=? AND volatile=1 AND owner_token=? AND owner_pid=? AND state='running'""",
                (json.dumps(data,ensure_ascii=False),float(progress),_now(),job_id,token,os.getpid()))
            if row.rowcount != 1:
                raise ValueError('GUI ticket not active')

    def finish_volatile(self, job_id, token, state=None, *, publication=False, error_type='', receipt=None, applied=None):
        """Commit execution/publication outcome once. No late callback overwrites a terminal row.

        A completed engine does not yield completed task until its UI callback returns.
        Nonreplayable rows remain audit evidence, not runnable checkpoints.
        """
        terminal = {'completed','failed','cancelled','interrupted','paused','incomplete','needs_review'}
        if state is not None and state not in terminal:
            raise ValueError('Invalid GUI outcome')
        if not publication and state not in {'failed','cancelled','interrupted','paused'}:
            raise ValueError('Explicit exit outcome required before publication')
        with self._db() as db:
            row=db.execute('SELECT * FROM studio_jobs WHERE id=? AND volatile=1 AND owner_token=? AND owner_pid=?',
                           (job_id,token,os.getpid())).fetchone()
            if row is None or row['state'] not in {'queued','running','finalizing'}:
                return False
            if not publication and state=='paused' and row['state']!='running':
                return False
            if publication and row['state']!='finalizing':
                return False
            checkpoint=json.loads(row['checkpoint'])
            target=state or checkpoint.get('engine_outcome')
            if publication and target=='completed' and checkpoint.get('engine_outcome')!='completed':
                raise ValueError('Cannot promote an unverified engine outcome')
            if target not in terminal:
                raise ValueError('Missing validated engine outcome')
            # Only enum-like exception class names; never persist arbitrary exception text.
            safe_error=error_type if isinstance(error_type,str) and error_type.isidentifier() and len(error_type)<=80 else ''
            if receipt is not None:
                from .workflow_outcome import workflow_outcome
                receipt=workflow_outcome(receipt)
                if not publication or receipt is None or receipt['outcome']!=target or receipt['disposition']=='pending':
                    raise ValueError('Invalid workflow publication receipt')
                earlier=checkpoint.get('workflow_outcome')
                if earlier and (earlier['kind']!=receipt['kind'] or earlier['total']!=receipt['total']
                                or earlier['done']!=receipt['done'] or earlier['outcome']!=receipt['outcome']):
                    raise ValueError('Workflow publication does not match engine accounting')
                checkpoint['workflow_publication']=receipt
                checkpoint['publication_state']=receipt['disposition']
            elif publication and applied is not None:
                if type(applied) is not bool or (not applied and target=='completed'):
                    raise ValueError('Invalid publication flag')
                checkpoint['publication_state']='applied' if applied else 'not_applied'
            else:
                checkpoint['publication_state']='callback_returned' if publication else 'not_published'
            progress=1. if target=='completed' else min(.999,float(row['progress']))
            if publication and (applied is False or (receipt is not None and receipt['disposition']=='not_applied')):
                progress=0.
            elif receipt is not None and receipt['total'] and target!='completed':
                progress=min(progress,receipt['done']/receipt['total'],.999)
            db.execute("""UPDATE studio_jobs SET state=?,checkpoint=?,progress=?,error=?,updated_at=?,
                owner_pid=NULL,owner_started=NULL,owner_token=NULL,heartbeat=NULL WHERE id=? AND owner_token=?""",
                (target,json.dumps(checkpoint,ensure_ascii=False),progress,safe_error,_now(),job_id,token))
            return True

    @staticmethod
    def _decode(row):
        result = dict(row)
        result['payload'] = json.loads(result['payload'])
        result['checkpoint'] = json.loads(result['checkpoint'])
        return result

    def get(self, job_id):
        with self._db(write=False) as db:
            row = db.execute('SELECT * FROM studio_jobs WHERE id=?', (job_id,)).fetchone()
        if row is None:
            raise KeyError(job_id)
        return self._decode(row)

    def list(self, limit=100):
        with self._db(write=False) as db:
            rows = db.execute('SELECT * FROM studio_jobs ORDER BY created_at DESC LIMIT ?', (min(max(int(limit), 1), 1000),)).fetchall()
        return [self._decode(row) for row in rows]

    def transition(self, job_id, target, *, error=None, owner=None):
        if target not in STATES:
            raise ValueError(target)
        with self._db() as db:
            row = db.execute('SELECT state,attempts,owner_token,volatile FROM studio_jobs WHERE id=?', (job_id,)).fetchone()
            if row is None:
                raise KeyError(job_id)
            if row['volatile'] or (owner is not None and row['owner_token'] != owner):
                raise ValueError('Task ownership changed')
            if target not in TRANSITIONS[row['state']]:
                raise ValueError(f"Invalid transition: {row['state']} -> {target}")
            attempts = row['attempts'] + (target == 'retrying')
            db.execute("UPDATE studio_jobs SET state=?,attempts=?,error=?,progress=CASE WHEN ?='completed' THEN 1.0 ELSE progress END,updated_at=? WHERE id=?",
                       (target, attempts, error or '', target, _now(), job_id))
            if target in ('queued','paused','failed','completed','cancelled','interrupted','incomplete','needs_review'):
                db.execute('UPDATE studio_jobs SET owner_pid=NULL,owner_started=NULL,owner_token=NULL,heartbeat=NULL WHERE id=?', (job_id,))
            row = db.execute('SELECT * FROM studio_jobs WHERE id=?', (job_id,)).fetchone()
        return self._decode(row)

    def checkpoint(self, job_id, data, progress, *, owner=None):
        if not isinstance(data, dict) or not 0 <= progress < 1:
            raise ValueError('Invalid checkpoint')
        with self._db() as db:
            row = db.execute('SELECT state,owner_token,volatile FROM studio_jobs WHERE id=?', (job_id,)).fetchone()
            if row is None:
                raise KeyError(job_id)
            if (row['volatile'] and owner is None) or (owner is not None and row['owner_token'] != owner):
                raise ValueError('Task ownership changed')
            if row['state'] not in {'running', 'pausing', 'finalizing'}:
                raise ValueError('Job is not active')
            db.execute('UPDATE studio_jobs SET checkpoint=?,progress=?,updated_at=? WHERE id=?',
                       (json.dumps(data, ensure_ascii=False), float(progress), _now(), job_id))

    def set_progress(self, job_id, progress):
        """Record final 100% only after a completed transition."""
        if not 0 <= progress <= 1:
            raise ValueError('Invalid progress')
        with self._db() as db:
            row = db.execute('SELECT state,progress FROM studio_jobs WHERE id=?', (job_id,)).fetchone()
            if row is None:
                raise KeyError(job_id)
            if row['state'] != 'completed' or progress != 1:
                raise ValueError('Final progress requires a completed job')
            db.execute('UPDATE studio_jobs SET progress=1,updated_at=? WHERE id=?', (_now(), job_id))

    def resumable(self, limit=100):
        """Jobs eligible for explicit resume/retry; does not execute work."""
        with self._db(write=False) as db:
            rows = db.execute(
                "SELECT * FROM studio_jobs WHERE volatile=0 AND state IN ('paused','interrupted','failed') "
                "ORDER BY updated_at DESC LIMIT ?", (min(max(int(limit), 1), 1000),)
            ).fetchall()
        return [item for row in rows if (item:=self._decode(row))['payload'].get('scope')!='GUI execution audit; not replayable']

    def request_cancel(self, job_id):
        """Atomic cooperative cancel request, including across runner instances."""
        with self._db() as db:
            row = db.execute('SELECT * FROM studio_jobs WHERE id=?', (job_id,)).fetchone()
            if row is None:
                raise KeyError(job_id)
            if row['volatile']:
                raise ValueError('Volatile GUI task requires its reservation owner')
            state = row['state']
            if state in {'queued', 'paused', 'failed', 'interrupted'}:
                db.execute("UPDATE studio_jobs SET state='cancelled',owner_pid=NULL,owner_started=NULL,owner_token=NULL,heartbeat=NULL,updated_at=? WHERE id=?", (_now(), job_id))
            elif state in {'validating', 'running'}:
                db.execute("UPDATE studio_jobs SET state='cancelling',updated_at=? WHERE id=?", (_now(), job_id))
            elif state not in {'cancelling', 'cancelled', 'completed', 'finalizing'}:
                raise ValueError(f'Cannot cancel job in state {state}')
            row = db.execute('SELECT * FROM studio_jobs WHERE id=?', (job_id,)).fetchone()
        return self._decode(row)

    def claim(self, job_id, *, start=False):
        """Atomically claim work; start=True for handlers without a validation phase."""
        token = uuid.uuid4().hex
        pid = os.getpid()
        started = psutil.Process(pid).create_time()
        with self._db() as db:
            row = db.execute('SELECT state,attempts,volatile FROM studio_jobs WHERE id=?', (job_id,)).fetchone()
            if row is None:
                raise KeyError(job_id)
            if row['volatile'] or row['state'] not in ('queued','paused','interrupted','failed','retrying'):
                raise ValueError('Task not claimable')
            db.execute("UPDATE studio_jobs SET state=?,owner_pid=?,owner_started=?,owner_token=?,heartbeat=?,updated_at=?,error='',attempts=? WHERE id=?",
                       ('running' if start else 'validating', pid, started, token, _now(), _now(), row['attempts']+(row['state']=='failed'), job_id))
        return token

    def heartbeat(self, job_id, token):
        with self._db() as db:
            result = db.execute("UPDATE studio_jobs SET heartbeat=? WHERE id=? AND owner_token=? AND state IN ('validating','running','pausing','finalizing','cancelling')", (_now(),job_id,token))
            return result.rowcount == 1

    def recover(self):
        with self._db() as db:
            rows = db.execute("SELECT id,owner_pid,owner_started,volatile,checkpoint FROM studio_jobs WHERE state IN ('running','validating','pausing','finalizing','cancelling') OR (volatile=1 AND state='queued')").fetchall()
            for row in rows:
                live = False
                if row['owner_pid'] is not None:
                    try:
                        process = psutil.Process(row['owner_pid'])
                        live = abs(process.create_time()-row['owner_started']) < .01 and process.status() != psutil.STATUS_ZOMBIE
                    except psutil.AccessDenied:
                        live = True  # conservative: never steal an unverifiable live owner
                    except (psutil.NoSuchProcess, TypeError):
                        pass
                if not live:
                    if row['volatile']:
                        data=json.loads(row['checkpoint'])
                        data['publication_state']='not_published'
                        db.execute('UPDATE studio_jobs SET checkpoint=? WHERE id=?',(json.dumps(data,ensure_ascii=False),row['id']))
                    db.execute("UPDATE studio_jobs SET state='interrupted',owner_pid=NULL,owner_started=NULL,owner_token=NULL,heartbeat=NULL,updated_at=? WHERE id=?", (_now(),row['id']))
