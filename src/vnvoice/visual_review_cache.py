"""Opt-in bounded local AV diagnostic cache; no images or voice samples persisted."""
import hashlib
import json
from pathlib import Path
from .atomic_storage import write_bytes
from importlib.metadata import version, PackageNotFoundError

LIMIT = 512 * 1024


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode('utf-8')


def runtime_key(signature, model, repo, weights, cancel=None):
    # Hash trusted local Python source and weights, not just path/mtime.
    root = Path(repo).resolve(strict=True)
    files = sorted(set((root/'model').rglob('*.py')) | set(root.glob('*.py')))
    if not files or len(files)>256: raise ValueError('Unsupported ASD source layout')
    h = hashlib.sha256()
    def add(p, name):
        h.update(encoded(name)); h.update(b'\0')
        with p.open('rb') as f:
            while chunk := f.read(1024*1024):
                if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng')
                h.update(chunk)
        h.update(b'\0')
    for p in files: add(p, str(p.relative_to(root)))
    add(Path(model),'yunet'); add(Path(weights),'weights')
    deps={}
    for name in ('torch','numpy','opencv-python','opencv-python-headless','python-speech-features'):
        try: deps[name]=version(name)
        except PackageNotFoundError: deps[name]=None
    return hashlib.sha256(encoded(['rc1005-temporal-av',signature,h.hexdigest(),deps])).hexdigest()


def plan_key(runtime, selected):
    return hashlib.sha256(encoded([runtime, selected])).hexdigest()


def evidence_key(signature, selected, model, repo, weights, cancel=None):
    return plan_key(runtime_key(signature, model, repo, weights, cancel), selected)


def key(signature, report, selected, model, repo, weights, cancel=None):
    return report_key(evidence_key(signature, selected, model, repo, weights, cancel), report)

def report_key(identity, report):
    return hashlib.sha256(encoded([identity,report['rows']])).hexdigest()

def load(path, identity, *, evidence=False, runtime=False):
    try:
        with Path(path).open('rb') as f: raw=f.read(LIMIT+1)
        if len(raw)>LIMIT: return None
        data=json.loads(raw)
        if (data['result'].get('runtime_key') if runtime else data['result'].get('evidence_key') if evidence else data['key'])!=identity or data['sha256']!=hashlib.sha256(encoded(data['result'])).hexdigest(): return None
        result=data['result']
        if result.get('schema')!=1 or 'previews' in result: return None
        return result
    except (OSError, ValueError, KeyError, TypeError, AttributeError): return None


def save(path, identity, result):
    # Single slot: bounded storage, atomically replace only after successful review.
    path=Path(path)
    try:
        data={k:v for k,v in result.items() if k not in ('previews','cache_status','execution')}
        raw=encoded(dict(key=identity,sha256=hashlib.sha256(encoded(data)).hexdigest(),result=data))
        if len(raw)>LIMIT: return False
        write_bytes(path, raw, create_parent=True)
        return True
    except (OSError,ValueError,TypeError): return False
