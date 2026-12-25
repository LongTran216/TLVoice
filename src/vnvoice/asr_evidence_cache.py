"""Cache independent ASR evidence with process-shared miss coordination."""
import json
from pathlib import Path
from .asr_checkpoint import checkpoint_path, _checksum, prune_cache, AudioFingerprintSession
from .emotional_dubbing import atomic_json
from .decoded_audio_cache import check
from .resource_runtime import model_scope
from .evidence_lock import evidence_lock
from .cache_telemetry import record as record_cache
from .cache_eviction import linked

MAX_EVIDENCE_BYTES = 2*1024**2


def _valid(rows, indices):
    return (isinstance(rows,list) and len(rows)==len(indices) and
            all(isinstance(r,dict) and type(r.get('row')) is int and r['row']==i+1 and
                isinstance(r.get('reference_text',''),str) and isinstance(r.get('event',''),str)
                for r,i in zip(rows,indices)))


def _load(folder, indices, cancel):
    p = folder/'evidence.json'
    try:
        if linked(p) or p.stat().st_size>MAX_EVIDENCE_BYTES:
            return None
        data=json.loads(p.read_text(encoding='utf-8'))
        if isinstance(data,dict) and data['checksum']==_checksum(dict(key=folder.name,rows=data['rows'])) and _valid(data['rows'],indices):
            check(cancel)
            try: p.touch()
            except OSError: pass
            record_cache('asr_evidence', 'hit')
            return data['rows']
    except InterruptedError: raise
    except (OSError,ValueError,TypeError,KeyError,RecursionError,OverflowError): pass
    return None


def evidence(wav, cues, indices, engine, language, model_path, compute, *, checkpoint_dir=None, cancel=None):
    check(cancel)
    if checkpoint_dir is None: return compute()
    # Never traverse a redirected cache root, including Windows junctions.
    try:
        if linked(Path(checkpoint_dir)/'consensus_evidence'):
            record_cache('asr_evidence', 'bypass')
            return compute()
    except OSError:
        return compute()
    root = Path(checkpoint_dir)/'consensus_evidence'
    options = ['evidence-v1', engine, language, indices, [(c.start_ms,c.end_ms,c.text) for c in cues]]
    fingerprints = AudioFingerprintSession(Path(wav).resolve().parent, shared=True)
    def identity():
        return checkpoint_path(root,wav,model_path,options,cancel,engine='sherpa-onnx', fingerprints=fingerprints)
    try:
        folder = identity()
        cached = _load(folder, indices, cancel)
        if cached is not None: return cached
    except InterruptedError: raise
    except (OSError,ValueError,TypeError): pass
    # Double-check only on miss, under existing model admission. Avoid a cache
    # lock/model lock inversion and do not reserve inference resources on hits.
    with model_scope(cancel=cancel, task='ASR evidence'):
        try:
            folder = identity()
            cached = _load(folder, indices, cancel)
            if cached is not None: return cached
        except InterruptedError: raise
        except (OSError,ValueError,TypeError):
            return compute()
        with evidence_lock(root, folder.name, cancel) as locked:
            if not locked: return compute()
            # Do not reuse results for a source/model changed during the wait.
            try:
                if folder != identity(): return compute()
            except InterruptedError: raise
            except (OSError, ValueError, TypeError): return compute()
            # A different worker may have published while we waited.
            cached = _load(folder, indices, cancel)
            if cached is not None: return cached
            rows=compute(); check(cancel)
            record_cache('asr_evidence', 'miss')
            if _valid(rows,indices):
                try:
                    if folder==identity() and not linked(folder / 'evidence.json'):
                        data=dict(key=folder.name,rows=rows); data['checksum']=_checksum(data)
                        if len(json.dumps(data, ensure_ascii=False, indent=2).encode('utf-8')) > MAX_EVIDENCE_BYTES:
                            record_cache('asr_evidence', 'bypass')
                            return rows
                        atomic_json(folder/'evidence.json',data)
                        record_cache('asr_evidence', 'store')
                        prune_cache(root,folder,max_bytes=32*1024**2,max_entries=64)
                except InterruptedError: raise
                except (OSError,ValueError,TypeError): pass
            return rows
