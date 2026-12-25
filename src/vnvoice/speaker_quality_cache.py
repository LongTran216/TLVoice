"""Persistent disposable PCM diagnostics, never speaker identities or audio."""
import hashlib
import json
import math
import os
import sqlite3
from pathlib import Path
from contextlib import closing
import numpy as np
from .speaker_signal_quality import signal_quality
from .cache_eviction import linked

POLICY = 'pcm-quality-rc488-v1-16khz'

class QualityCache:
    def __init__(self, path=None, *, limit=4096):
        self.path = Path(path) if path is not None else None
        self.limit = max(1, min(4096, int(limit)))
        self.hits = self.misses = self.errors = 0

    @classmethod
    def default(cls):
        from .config import DATA_DIR
        enabled = os.environ.get('VNVOICE_ENABLE_PCM_QUALITY_CACHE') == '1' and os.environ.get('VNVOICE_DISABLE_SPEAKER_CACHE') != '1'
        return cls(DATA_DIR / 'speaker_quality.sqlite3' if enabled else None)

    def connect(self):
        if linked(self.path): raise OSError('Linked quality cache')
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=.2)
        try:
            db.execute('CREATE TABLE IF NOT EXISTS quality (key TEXT PRIMARY KEY, payload TEXT NOT NULL, checksum TEXT NOT NULL, touched INTEGER NOT NULL)')
        except Exception:
            db.close(); raise
        return db

    @staticmethod
    def valid(q):
        if not isinstance(q, dict) or type(q.get('usable')) is not bool: return False
        if q.get('reason') not in ('', 'clipping', 'low_ac_energy', 'sparse_signal'): return False
        if q['usable'] != (q['reason'] == ''): return False
        for k in ('ac_rms','clipping_fraction','active_fraction','dc_offset'):
            v=q.get(k)
            if type(v) not in (float,int) or not math.isfinite(v): return False
        if not (0 <= q['clipping_fraction'] <= 1 and 0 <= q['active_fraction'] <= 1 and q['ac_rms'] >= 0): return False
        expected='clipping' if q['clipping_fraction']>.005 else 'low_ac_energy' if q['ac_rms']<.003 else 'sparse_signal' if q['active_fraction']<.25 else ''
        return q['reason']==expected

    def __call__(self, samples):
        import time
        x=np.ascontiguousarray(samples,dtype=np.float32)
        if self.path is None or x.ndim!=1 or not 16000<=x.size<=48000 or not np.isfinite(x).all():
            return signal_quality(x)
        key=hashlib.sha256(POLICY.encode()+x.dtype.str.encode()+x.tobytes()).hexdigest()
        def checksum(payload): return hashlib.sha256((key+payload).encode()).hexdigest()
        try:
            with closing(self.connect()) as db, db:
                row=db.execute('SELECT payload,checksum FROM quality WHERE key=? AND length(payload)<=2048',(key,)).fetchone()
                if row and checksum(row[0])==row[1]:
                    q=json.loads(row[0])
                    if self.valid(q):
                        db.execute('UPDATE quality SET touched=? WHERE key=?',(time.time_ns(),key))
                        self.hits+=1; return q
        except (OSError,sqlite3.Error,ValueError,TypeError,RecursionError,OverflowError): self.errors+=1
        self.misses+=1
        q=signal_quality(x)
        if self.valid(q):
            try:
                payload=json.dumps(q,sort_keys=True,allow_nan=False)
                with closing(self.connect()) as db, db:
                    db.execute('INSERT OR REPLACE INTO quality VALUES (?,?,?,?)',(key,payload,checksum(payload),time.time_ns()))
                    db.execute('DELETE FROM quality WHERE key IN (SELECT key FROM quality ORDER BY touched DESC,key LIMIT -1 OFFSET ?)',(self.limit,))
            except (OSError,sqlite3.Error,ValueError,TypeError): self.errors+=1
        return q

    def stats(self): return dict(hits=self.hits, misses=self.misses, errors=self.errors)
