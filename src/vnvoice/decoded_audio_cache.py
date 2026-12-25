"""Opt-in bounded PCM cache shared by ASR and source emotion/prosody analysis."""
import hashlib
import json
import logging
import os
import re
import tempfile
import wave
import zipfile
from threading import Lock
from contextlib import contextmanager

# Bounded striped locks: no unbounded registry and no global PCM lock.
_locks = tuple(Lock() for _ in range(32))

@contextmanager
def _single_flight(source, checkpoint_dir, cancel):
    key = (os.path.normcase(str(Path(source).resolve())), os.path.normcase(str(Path(checkpoint_dir).resolve())))
    lock = _locks[hash(key) % len(_locks)]
    check(cancel)
    while not lock.acquire(timeout=.15): check(cancel)
    try:
        check(cancel)
        yield
    finally:
        lock.release()
from pathlib import Path
from .media_integrity import source_signature as _source_signature, ensure_distinct_audio_target
from .cache_eviction import linked


def source_signature(path):
    stamp = _source_signature(path)
    from .source_digest_memo import change_token
    base = (*stamp, Path(stamp[0]).stat().st_ctime_ns)
    return (*base, change_token(stamp[0])) if os.name == "nt" else base


def source_unchanged(path, stamp):
    try:
        return source_signature(path) == stamp
    except OSError:
        return False

LIMIT = 256 * 1024**2


def check(cancel):
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Đã hủy cache âm thanh')


def digest(path, cancel):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1024**2), b''):
            check(cancel)
            h.update(block)
    return h.hexdigest()


def prune(root, active):
    from .cache_eviction import fingerprint, safe_evict
    root = Path(root)
    if root.is_symlink(): return
    entries = []
    for p in root.glob('*.zip'):
        if p.is_symlink() or not re.fullmatch(r'[0-9a-f]{64}\.zip', p.name):
            continue
        try:
            stamp = fingerprint(p); entries.append((stamp[3], stamp[2], p, stamp))
        except (OSError, ValueError):
            pass
    total = sum(e[1] for e in entries)
    count = len(entries)
    for _, size, p, stamp in sorted(entries):
        if total <= LIMIT and count <= 16: break
        if p == active: continue
        if safe_evict(root,p,stamp): total -= size; count -= 1


from .cache_telemetry import observe

@observe('pcm', lambda result, args, kwargs: 'bypass' if kwargs.get('checkpoint_dir') is None else 'hit' if (result or {}).get('cache_hit') else 'miss')
def prepare_audio(source, target, *, checkpoint_dir=None, cancel=None):
    if checkpoint_dir is None:
        return _prepare_audio(source, target, cancel=cancel)
    with _single_flight(source, checkpoint_dir, cancel):
        return _prepare_audio(source, target, checkpoint_dir=checkpoint_dir, cancel=cancel)


def _prepare_audio(source, target, *, checkpoint_dir=None, cancel=None):
    from .asr_runtime import extract_audio
    from .runtime_diagnostics import require_executable
    if checkpoint_dir is None:
        return extract_audio(source, target, cancel=cancel)
    check(cancel)
    source, target = Path(source), Path(target)
    ensure_distinct_audio_target(source, target)
    sig = source_signature(source)
    try:
        exe = source_signature(require_executable('ffmpeg'))
        from .source_digest_memo import memoized_digest
        from time import perf_counter
        started = perf_counter()
        source_hash, hash_hit = memoized_digest(source, source_signature, digest, check, cancel)
        hash_seconds = perf_counter() - started
        # Keep existing POSIX cache keys; Windows keys include actual change time.
        key = hashlib.sha256(json.dumps(['pcm-v1', source_hash, exe]).encode()).hexdigest()
        root = Path(checkpoint_dir)/'decoded_pcm'
        if linked(root):
            return extract_audio(source, target, cancel=cancel)
        root.mkdir(parents=True, exist_ok=True)
        entry = root/(key+'.zip')
        if not source_unchanged(source,sig): raise ValueError('Nguồn đã thay đổi khi tính hash')
    except InterruptedError: raise
    except (OSError, RuntimeError):
        return extract_audio(source, target, cancel=cancel)
    cached = _restore(source, target, sig, exe, root, entry, key, cancel)
    if cached is not None: return dict(cached, source_hash_hit=hash_hit, source_hash_seconds=hash_seconds)
    # The existing process-local stripe is retained; the file lock coordinates
    # separate applications sharing the same decoded PCM cache.
    from .evidence_lock import evidence_lock
    with evidence_lock(root, key, cancel) as locked:
        if not locked:
            return extract_audio(source, target, cancel=cancel)
        if not source_unchanged(source,sig): raise RuntimeError('Nguồn đã thay đổi')
        if not source_unchanged(exe[0],exe):
            return extract_audio(source, target, cancel=cancel)
        cached = _restore(source, target, sig, exe, root, entry, key, cancel)
        if cached is not None: return dict(cached, source_hash_hit=hash_hit, source_hash_seconds=hash_seconds)
        report = _decode_and_store(source, target, sig, exe, root, entry, key, cancel)
        return dict(report, source_hash_hit=hash_hit, source_hash_seconds=hash_seconds) if report is not None else report


def _restore(source, target, sig, exe, root, entry, key, cancel):
    target.parent.mkdir(parents=True, exist_ok=True)
    if entry.is_file() and not linked(entry):
        try:
            with tempfile.TemporaryDirectory(dir=target.parent) as tmp, zipfile.ZipFile(entry) as z:
                info = z.getinfo('audio.wav')
                if (len(z.infolist()) != 2 or not 44 <= info.file_size <= LIMIT//2 or
                        z.getinfo('meta.json').file_size > 4096 or
                        any(i.compress_type != zipfile.ZIP_STORED or i.flag_bits & 1 for i in z.infolist())):
                    raise ValueError('invalid cache size')
                meta = json.loads(z.read('meta.json'))
                p = Path(tmp)/'audio.wav'; h = hashlib.sha256()
                with z.open(info) as src, p.open('wb') as dst:
                    for block in iter(lambda: src.read(1024**2), b''):
                        check(cancel); h.update(block); dst.write(block)
                if not isinstance(meta, dict): raise ValueError('invalid cache metadata')
                if meta['key'] != key or meta['sha256'] != h.hexdigest(): raise ValueError('cache checksum')
                with wave.open(str(p),'rb') as w:
                    n = w.getnframes()
                    if (w.getnchannels(),w.getsampwidth(),w.getframerate()) != (1,2,16000) or n <= 0: raise ValueError('invalid PCM')
                    w.setpos(n-1)
                    if len(w.readframes(1)) != 2: raise ValueError('truncated PCM')
                check(cancel)
                if not source_unchanged(source,sig): raise RuntimeError('Nguồn đã thay đổi')
                if not source_unchanged(exe[0],exe): raise ValueError('FFmpeg changed')
                ensure_distinct_audio_target(source, target)
                os.replace(p,target)
            try: os.utime(entry,None)
            except OSError: pass
            return dict(recovered=False,duration_seconds=n/16000,cache_hit=True)
        except InterruptedError: raise
        except (OSError,ValueError,KeyError,TypeError,EOFError,wave.Error,zipfile.BadZipFile,RuntimeError,RecursionError,OverflowError):
            if not source_unchanged(source,sig): raise RuntimeError('Nguồn đã thay đổi')
    return None


def _decode_and_store(source, target, sig, exe, root, entry, key, cancel):
    from .asr_runtime import extract_audio
    if not source_unchanged(source,sig): raise RuntimeError('Nguồn đã thay đổi')
    # Decode privately so a source mutation during decoding cannot publish PCM.
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as staging:
        pending = Path(staging)/'audio.wav'
        report = extract_audio(source,pending,cancel=cancel)
        check(cancel)
        if not source_unchanged(source,sig): raise RuntimeError('Nguồn đã thay đổi')
        ensure_distinct_audio_target(source, target)
        os.replace(pending,target)
    # Recovered/corrupt AAC must be decoded anew, not silently reused.
    if not report or report.get('recovered') or target.stat().st_size > LIMIT//2: return report
    if not source_unchanged(exe[0],exe): return report
    if not source_unchanged(source,sig): raise RuntimeError('Nguồn đã thay đổi')
    try:
        if linked(root) or linked(entry): return report
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            p = Path(tmp)/'entry.zip'; h = hashlib.sha256()
            with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_STORED) as z:
                with target.open('rb') as src,z.open('audio.wav','w') as dst:
                    for block in iter(lambda: src.read(1024**2),b''):
                        check(cancel); h.update(block); dst.write(block)
                z.writestr('meta.json',json.dumps(dict(key=key,sha256=h.hexdigest())))
            check(cancel)
            if not source_unchanged(source,sig): raise RuntimeError('Nguồn đã thay đổi')
            os.replace(p,entry)
        prune(root,entry)
    except InterruptedError: raise
    except OSError: logging.getLogger(__name__).warning('Không lưu được cache PCM',exc_info=True)
    return report
