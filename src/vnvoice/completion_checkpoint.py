"""RC654: snapshot-bound atomic timing summaries and reviewed batch checkpoints."""
import json
import math
import os
from pathlib import Path
from .subtitle_evidence_store import digest, cache_path
from .subtitle_completion import CompletionRun

LIMIT = 1024 * 1024
COUNTS = ('proposed','unchanged','no_evidence','ambiguous','conflict','protected','exact','near')


def _path(root, kind, key):
    if not isinstance(key, str) or len(key)!=64 or any(c not in '0123456789abcdef' for c in key):
        return None
    return Path(root)/'subtitle_completion'/kind/(key+'.json')


def _read(root, kind, key):
    path = _path(root, kind, key)
    if path is None: return None
    try:
        with path.open('rb') as f: raw=f.read(LIMIT+1)
        if len(raw)>LIMIT: return None
        data=json.loads(raw)
        payload=data['payload']
        if data['key']==key and data['kind']==kind and data['checksum']==digest(payload) and isinstance(payload,dict):
            return payload
    except (OSError,ValueError,TypeError,KeyError,RecursionError): pass
    return None


def _write(root, kind, key, payload):
    path=_path(root,kind,key)
    if path is None: return False
    try:
        raw=json.dumps(dict(key=key,kind=kind,payload=payload,checksum=digest(payload)),allow_nan=False).encode()
        if len(raw)>LIMIT: return False
        from .atomic_storage import write_bytes
        write_bytes(path, raw, create_parent=True, durable=True)
        return True
    except (OSError,ValueError,TypeError): return False


def valid_timing(data,key):
    from .boundary_sync import valid_boundary
    return (isinstance(data,dict) and data.get('key')==key and key is not None
            and ('boundary' not in data or valid_boundary(data['boundary']))
            and all(type(data.get(k)) is int and data[k]>=0 for k in COUNTS)
            and type(data.get('elapsed')) in (float,int) and math.isfinite(data['elapsed']) and data['elapsed']>=0)


def restore_timing(root,key,current=None):
    if valid_timing(current,key): return current
    data=_read(root,'timing',key)
    return data if valid_timing(data,key) else None


def save_timing(root,key,data):
    return valid_timing(data,key) and _write(root,'timing',key,data)


def recovery_key(root,scope,cues,spans,duration,verifier):
    if cache_path(root,scope) is None or spans is None: return None
    return digest(['rc1077-reviewed-v2',scope,[(c.start_ms,c.end_ms,c.text,c.speaker,c.karaoke) for c in cues],spans,duration,verifier])


def save_reviewed_batch(root,key,run):
    # Only called after a successful, user-approved edit; never mark an in-flight batch complete.
    if len(run.prior_attempted)>2400: return False
    return _write(root,'reviewed_rc887',key,dict(batches=run.batches,before=run.before,attempted=run.confirmed_attempted,prior=run.prior_attempted))


def clear_reviewed_batch(root,key):
    """Explicit retry invalidates the current checkpoint and its legacy fallback."""
    return _write(root,'reviewed_rc887',key,{'reset':True})


def restore_run(root,key,duration):
    data=_read(root,'reviewed_rc887',key)
    if data is None:
        data=_read(root,'reviewed_rc886',key)
        if data is not None: data=dict(data,prior=[])
    if not data: return None
    batches=data.get('batches'); before=data.get('before'); attempted=data.get('attempted')
    if type(batches) is not int or not 1<=batches<=2 or type(before) is not int or not 0<=before<=duration: return None
    if not isinstance(attempted,list) or not len(attempted)<=24: return None
    last=-1; total=0
    for p in attempted:
        if not isinstance(p,list) or len(p)!=2 or any(type(t) is not int for t in p): return None
        a,b=p
        if not 0<=a<b<=duration or a<last: return None
        last=b; total+=b-a
    if total>batches*45000: return None
    run=CompletionRun(); run.batches=batches; run.before=before; run.attempted=[tuple(p) for p in attempted]
    run.confirmed_attempted=list(run.attempted)
    prior=data.get('prior')
    if not isinstance(prior,list) or len(prior)>2400: return None
    last=-1
    for p in prior:
        if not isinstance(p,list) or len(p)!=2 or any(type(t) is not int for t in p): return None
        a,b=p
        if not 0<=a<b<=duration or a<last: return None
        last=b
    run.prior_attempted=[tuple(p) for p in prior]
    return run
