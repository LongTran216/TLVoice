"""Validated, bounded persistent cache for the built-in Speech-First VAD map.

Only complete scans are published. Unknown runtime identity bypasses caching.
The cache stores evidence, not transcript truth, and never suppresses recovery.
"""
import hashlib
import json
import logging
import os
import threading
import wave
from contextlib import contextmanager

_flights = {}
_flights_guard = threading.Lock()

@contextmanager
def _scan_slot(key, cancel):
    """Serialize matching cache misses, without blocking unrelated evidence."""
    with _flights_guard:
        lock, count = _flights.get(key, (threading.Lock(), 0))
        _flights[key] = (lock, count + 1)
    acquired = False
    try:
        while not acquired:
            check(cancel)
            acquired = lock.acquire(timeout=0.05)
        check(cancel)
        yield
    finally:
        if acquired:
            lock.release()
        with _flights_guard:
            _, count = _flights[key]
            if count == 1:
                del _flights[key]
            else:
                _flights[key] = (lock, count - 1)

from pathlib import Path
from importlib import metadata
from .asr_checkpoint import _checksum, prune_cache
from .speech_first import check

MAX_BYTES = 4 * 1024**2


def runtime_identity():
    """Fingerprint the installed VAD asset and relevant runtime versions."""
    try:
        dist = metadata.distribution('faster-whisper')
        assets = []
        for item in dist.files or ():
            if str(item).endswith('.onnx') and 'vad' in str(item).lower():
                p = Path(dist.locate_file(item)).resolve(strict=True)
                s = p.stat()
                if not p.is_file(): return None
                assets.append([str(p), s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_dev, s.st_ino])
        if not assets: return None
        from . import __version__
        return [__version__, dist.version, metadata.version('onnxruntime'), metadata.version('numpy'), sorted(assets)]
    except (OSError, metadata.PackageNotFoundError, ValueError, TypeError):
        return None


def valid_map(spans, total, expected):
    if type(total) is not int or total != expected or total < 0 or not isinstance(spans, list): return False
    end = -1
    for pair in spans:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2: return False
        a,b = pair
        if type(a) is not int or type(b) is not int or not (end < a < b <= total and a >= 0): return False
        end = b
    return True


def scan_cached(scan, wav, options, cancel=None, progress=None, *, checkpoint_dir=None, fingerprints=None, acoustic_report=None, telemetry=None):
    """Cache only the complete base scan; visual and speaker hints stay live."""
    from .speech_pcm_identity import identity as pcm_identity
    stats = telemetry if telemetry is not None else {}
    stats.clear()
    stats.update(status='bypass')
    check(cancel)
    def run(report):
        return scan(wav, options, cancel, progress, **({'acoustic_report':report} if report is not None else {}))
    identity = runtime_identity() if checkpoint_dir is not None and os.environ.get('VNVOICE_DISABLE_VAD_CACHE') != '1' else None
    if identity is None: return run(acoustic_report)
    root = Path(checkpoint_dir)/'speech_map'
    if root.is_symlink(): return run(acoustic_report)
    # fingerprints remains accepted for callers; PCM has its own memo namespace.
    try:
        digest, expected = pcm_identity(wav, cancel)
        key = hashlib.sha256(json.dumps(["pcm-map-v2",digest,expected,identity,options,acoustic_report is not None],sort_keys=True).encode()).hexdigest()
    except InterruptedError: raise
    except (OSError, ValueError, TypeError, RuntimeError, EOFError, wave.Error): return run(acoustic_report)
    # Recheck identity after waiting: never consume evidence for modified PCM.
    with _scan_slot((str(root.resolve()), key), cancel):
        try:
            compatible = pcm_identity(wav, cancel) == (digest, expected) and runtime_identity() == identity
        except InterruptedError:
            raise
        except (OSError, ValueError, TypeError, RuntimeError, EOFError, wave.Error):
            compatible = False
        if not compatible:
            return run(acoustic_report)
        return _scan_locked(run, wav, cancel, progress, root, key, expected, digest,
                            identity, pcm_identity, acoustic_report, stats)


def _scan_locked(run, wav, cancel, progress, root, key, expected, digest,
                 identity, pcm_identity, acoustic_report, stats):
    folder = root/key; path = folder/'evidence.json'
    if root.is_symlink() or folder.is_symlink() or path.is_symlink(): return run(acoustic_report)
    try:
        if path.stat().st_size <= MAX_BYTES:
            data = json.loads(path.read_text(encoding='utf-8'))
            payload = data['payload']
            counters = payload['counters']
            if (data['checksum']==_checksum(payload) and payload['key']==key
                    and valid_map(payload['spans'],payload['total'],expected)
                    and isinstance(counters,dict) and all(isinstance(k,str) and type(v) is int and v>=0 for k,v in counters.items())):
                check(cancel)
                if progress: progress(expected,max(1,expected),'Speech-First: kiểm tra bản đồ lời nói đã lưu')
                check(cancel)
                if pcm_identity(wav, cancel) == (digest, expected) and runtime_identity() == identity:
                    if acoustic_report is not None: acoustic_report.update(counters)
                    stats.update(status='hit',spans=len(payload['spans']))
                    try: path.touch()
                    except OSError: pass
                    return [tuple(p) for p in payload['spans']], expected
    except InterruptedError: raise
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError, EOFError, wave.Error, OverflowError): pass
    local = {} if acoustic_report is not None else None
    spans,total = run(local)
    check(cancel)
    if acoustic_report is not None: acoustic_report.update(local)
    stats.update(status='miss',spans=len(spans))
    try:
        if (valid_map(spans,total,expected) and pcm_identity(wav,cancel)==(digest,expected) and runtime_identity()==identity
                and not root.is_symlink() and not folder.is_symlink() and not path.is_symlink()):
            payload=dict(key=key,spans=spans,total=total,counters=local or {})
            data=dict(payload=payload,checksum=_checksum(payload))
            if len(json.dumps(data).encode()) <= MAX_BYTES:
                from .autonomous import atomic_json
                folder.mkdir(parents=True,exist_ok=True)
                check(cancel)
                atomic_json(path,data)
                prune_cache(root,folder,max_bytes=32*1024**2,max_entries=64)
                stats['stored']=True
    except InterruptedError: raise
    except (OSError,ValueError,TypeError,RuntimeError,EOFError,wave.Error):
        logging.getLogger(__name__).debug('Không lưu được bản đồ lời nói',exc_info=True)
    return spans,total
