"""Bounded, source-scoped history of explicitly accepted raw proposals.

Advisory yield only: neither an empty result nor a rejected proposal proves
silence. The existing ASR checkpoint binds PCM, model and decoder settings.
"""
import hashlib
import json
import re
from pathlib import Path

NAME='strategy-reviewed-rc902.json'
LIMIT=128

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def cue_key(c):
    return digest([c.start_ms,c.end_ms,c.text])

def valid_scope(folder):
    return folder is not None and re.fullmatch(r'[a-f0-9]{64}',Path(folder).name) is not None and not Path(folder).is_symlink()

def valid_record(r):
    return (isinstance(r,dict) and set(r)=={'id','route','target','gain'}
            and isinstance(r['id'],str) and re.fullmatch(r'[a-f0-9]{64}',r['id']) is not None
            and isinstance(r['route'],str) and 0<len(r['route'])<=80
            and type(r['target']) is int and type(r['gain']) is int
            and 0<r['gain']<=r['target']<=30000)

def load(folder):
    if not valid_scope(folder): return []
    try:
        p=Path(folder)/NAME
        if p.is_symlink() or p.stat().st_size>65536: return []
        data=json.loads(p.read_text(encoding='utf-8'))
        records=data['records']
        if data['scope']!=Path(folder).name or data['checksum']!=digest([data['scope'],records]): return []
        if not isinstance(records,list) or len(records)>LIMIT or not all(valid_record(r) for r in records): return []
        if len({r['id'] for r in records})!=len(records): return []
        return records
    except (OSError,ValueError,TypeError,KeyError,AttributeError): return []

def save_reviewed(root, report, approved, present):
    """Save only complete positive groups whose exact proposals were inserted."""
    scope=report.get('verified_strategy_scope')
    if not isinstance(scope,str) or not re.fullmatch(r'[a-f0-9]{64}',scope): return 0
    folder=Path(root)/scope
    if not valid_scope(folder) or not folder.is_dir(): return 0
    accepted={cue_key(c) for c in approved}&{cue_key(c) for c in present}
    records={r['id']:r for r in load(folder)}
    added=0
    for sample in report.get('verified_strategy_candidates',[]):
        keys=sample.get('keys',[])
        r={k:sample.get(k) for k in ('id','route','target','gain')}
        if not valid_record(r) or not keys or not set(keys)<=accepted or r['id'] in records: continue
        records[r['id']]=r; added+=1
    if not added: return 0
    rows=list(records.values())[-LIMIT:]
    try:
        from .autonomous import atomic_json
        atomic_json(folder/NAME,dict(scope=scope,records=rows,checksum=digest([scope,rows])))
    except OSError: return 0
    return added
