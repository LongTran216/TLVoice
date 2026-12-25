"""Local quota accounting. Limits are user supplied, not provider quota discovery."""
import os, sqlite3, time, hashlib, threading
from contextlib import closing, contextmanager
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

_lock = threading.RLock()

def root():
    return Path(os.environ.get('LOCALAPPDATA') or Path.home()/'.cache')/'VNVoice'

@contextmanager
def connect():
    root().mkdir(parents=True, exist_ok=True)
    db=sqlite3.connect(root()/'gemini_usage.sqlite3', timeout=10)
    db.execute('CREATE TABLE IF NOT EXISTS requests (scope TEXT, model TEXT, ts REAL, input INTEGER, output INTEGER, thinking INTEGER, total INTEGER, status TEXT)')
    try:
        with db:
            yield db
    finally:
        db.close()

def scope(key):
    return hashlib.sha256(key.encode()).hexdigest()[:24]

def limit(name, default=0):
    try: return max(0,int(os.environ.get('VNVOICE_GEMINI_'+name,default)))
    except ValueError: return default

def reserve(key, model, tokens, sleeper=time.sleep):
    rpm,tpm,rpd=(limit('RPM',7),limit('TPM'),limit('RPD'))
    if tpm and tokens>tpm: raise RuntimeError('Gemini: lô vượt ngân sách TPM cục bộ; giảm kích thước lô.')
    while True:
        with _lock, connect() as db:
            now=time.time(); day=datetime.fromtimestamp(now,ZoneInfo('America/Los_Angeles')).replace(hour=0,minute=0,second=0,microsecond=0).timestamp() if rpd else 0
            db.execute('BEGIN IMMEDIATE')
            args=(scope(key),model)
            if rpd and db.execute('SELECT count(*) FROM requests WHERE scope=? AND model=? AND ts>=?',(*args,day)).fetchone()[0]>=rpd:
                raise RuntimeError('Gemini: đạt RPD cục bộ; checkpoint được giữ nguyên.')
            rows=db.execute('SELECT ts,input FROM requests WHERE scope=? AND model=? AND ts>? ORDER BY ts',(*args,now-60)).fetchall()
            if (not rpm or len(rows)<rpm) and (not tpm or sum(r[1] for r in rows)+tokens<=tpm):
                return db.execute('INSERT INTO requests VALUES (?,?,?,?,?,?,?,?)',(*args,now,tokens,0,0,0,'pending')).lastrowid
            delay=max(.1,rows[0][0]+60-now+.05)
        sleeper(delay)

def finish(row, usage=None, status='failed'):
    u=usage or {}
    with _lock, connect() as db:
        db.execute('UPDATE requests SET input=coalesce(?,input),output=?,thinking=?,total=?,status=? WHERE rowid=?',(u.get('promptTokenCount'),u.get('candidatesTokenCount',0),u.get('thoughtsTokenCount',0),u.get('totalTokenCount',0),status,row))

def summary(key, model):
    with _lock, connect() as db:
        return db.execute('SELECT count(*),coalesce(sum(input),0),coalesce(sum(output),0),coalesce(sum(thinking),0),coalesce(sum(total),0) FROM requests WHERE scope=? AND model=?',(scope(key),model)).fetchone()
