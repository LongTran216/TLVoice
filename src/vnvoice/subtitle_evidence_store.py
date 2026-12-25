"""RC652: bounded, atomic, source/model-bound subtitle evidence cache."""
import hashlib
import json
import os
from pathlib import Path
from importlib.metadata import version, PackageNotFoundError
from .subtitle_acceptance import cue_fingerprints, update_evidence

KINDS = frozenset(('match','addition','change','unknown'))
MAX_BYTES = 8 * 1024 * 1024
EPOCH = 'cue-review-rc1086-v3'


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':'), allow_nan=False).encode('utf-8')).hexdigest()


def model_identity(name):
    """Metadata identity, not a full cryptographic hash of multi-GB weights."""
    from .model_manager import model_path
    from .media_integrity import source_signature
    try:
        root = model_path(name).resolve(strict=True)
        for required in ('model.bin','config.json','tokenizer.json'):
            if not (root / required).is_file() or not (root / required).stat().st_size:
                return None
        files = [(str(p.relative_to(root)), source_signature(p), p.stat().st_ctime_ns)
                 for p in sorted(root.rglob('*')) if p.is_file()]
        return digest([EPOCH, version('faster-whisper'), version('ctranslate2'), files])
    except (OSError, ValueError, RuntimeError, PackageNotFoundError):
        return None


def review_scope(source, identity, settings, glossary, content):
    # Include ctime to detect ordinary in-place writes even if mtime is restored.
    try:
        ctime = Path(source).stat().st_ctime_ns
    except OSError:
        ctime = None
    return (source, identity, settings, glossary, content, model_identity(settings[0]), ctime, EPOCH)


def cache_path(root, scope):
    if not isinstance(scope, tuple) or len(scope) != 8 or not scope[5] or scope[6] is None or scope[7] != EPOCH:
        return None
    return Path(root) / 'subtitle_evidence' / (digest(scope) + '.json')


def restore_evidence(root, scope, cues, ledger=None):
    if ledger and ledger[0] == scope:
        return ledger
    path = cache_path(root, scope)
    if path is None:
        return None
    try:
        with path.open('rb') as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            return None
        data = json.loads(raw)
        if data['schema'] != EPOCH or data['scope'] != digest(scope) or not isinstance(data['entries'], dict):
            return None
        entries = data['entries']
        if data['checksum'] != digest(entries) or any(not isinstance(v,str) or v not in KINDS for v in entries.values()):
            return None
        return scope, {key:entries[digest(key)] for key in cue_fingerprints(cues).values() if digest(key) in entries}
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, RecursionError):
        return None


def record_evidence(root, scope, cues, evidence, ledger=None):
    ledger = update_evidence(restore_evidence(root, scope, cues, ledger), scope, cues, evidence)
    path = cache_path(root, scope)
    if path is None:
        return ledger
    try:
        entries = {digest(key):kind for key,kind in ledger[1].items() if kind in KINDS}
        raw = json.dumps(dict(schema=EPOCH, scope=digest(scope), entries=entries,
                              checksum=digest(entries)), separators=(',', ':')).encode('utf-8')
        if len(raw) > MAX_BYTES:
            return ledger
        from .atomic_storage import write_bytes
        write_bytes(path, raw, create_parent=True, durable=True)
    except (OSError, ValueError, TypeError):
        # Cache failure never blocks the actual review or changes project data.
        pass
    return ledger
