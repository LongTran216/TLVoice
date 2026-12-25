"""Bounded, best-effort persistent cache of verified visual segments."""
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path
from .composer_cache_manager import cache_lock

LIMIT = 512 * 1024 * 1024
MUX_LIMIT = 4 * 1024 * 1024 * 1024

def _limit(root):
    return MUX_LIMIT if root.name == ".vnvoice-mux-cache" else LIMIT


def key_for(source, identity, args, executable):
    exe = Path(executable).resolve()
    st = exe.stat()
    payload = ['rc794-v1', str(source), identity, args, str(exe), st.st_size, st.st_mtime_ns]
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def digest(path, check):
    h = hashlib.sha256()
    with path.open('rb') as f:
        while True:
            check()
            block = f.read(1024 * 1024)
            if not block: return h.hexdigest()
            h.update(block)


def _copy(source, target, check):
    """Copy and compute the checksum in one pass, including cancellation."""
    h = hashlib.sha256()
    with source.open("rb") as f, target.open("wb") as out:
        while True:
            check()
            block = f.read(1024 * 1024)
            if not block: break
            out.write(block)
            h.update(block)
    check()
    return h.hexdigest()


def _restore(root, key, target, check, *, suffix=".mp4"):
    try:
        src = root / (key + suffix)
        expected = (root / (key + '.sha256')).read_text().strip()
        size = src.stat().st_size
        if size > _limit(root) or shutil.disk_usage(target.parent).free < size + 16*1024*1024: return False
        if _copy(src, target, check) != expected:
            target.unlink(missing_ok=True)
            return False
        os.utime(src, None)
        return True
    except InterruptedError:
        target.unlink(missing_ok=True)
        raise
    except OSError:
        target.unlink(missing_ok=True)
        return False


def _store(root, key, source, check, *, suffix=".mp4"):
    temporary = []
    try:
        size = source.stat().st_size
        if size > LIMIT: return
        root.mkdir(parents=True, exist_ok=True)
        extensions = ('.pcm', '.wav') if suffix in ('.pcm', '.wav') else (suffix,)
        entries = sorted((p for ext in extensions for p in root.glob('*'+ext)
                          if len(p.stem)==64 and all(c in '0123456789abcdef' for c in p.stem)),
                         key=lambda p: p.stat().st_mtime_ns)
        total = sum(p.stat().st_size for p in entries)
        for p in entries:
            if total + size <= LIMIT: break
            total -= p.stat().st_size
            p.unlink()
            p.with_suffix('.sha256').unlink(missing_ok=True)
        if shutil.disk_usage(root).free < size + 16*1024*1024: return
        for extension in (suffix, '.sha256'):
            fd, name = tempfile.mkstemp(dir=root, suffix=extension+'.tmp')
            os.close(fd); temporary.append(Path(name))
        checksum = _copy(source, temporary[0], check)
        temporary[1].write_text(checksum, encoding='ascii')
        check()
        os.replace(temporary[0], root/(key+suffix))
        os.replace(temporary[1], root/(key+'.sha256'))
    except InterruptedError:
        raise
    except OSError:
        pass
    finally:
        for p in temporary: p.unlink(missing_ok=True)


def restore(root, key, target, check, *, suffix=".mp4"):
    if not root.is_dir(): return False
    try:
        with cache_lock(root): return _restore(root,key,target,check,suffix=suffix)
    except InterruptedError: raise
    except OSError: return False


def store(root, key, source, check, *, suffix=".mp4"):
    try:
        with cache_lock(root): _store(root,key,source,check,suffix=suffix)
    except InterruptedError: raise
    except OSError: pass


def checkpoint_mux(root, key, source, check):
    """Publish a completed immutable mux without duplicating its data blocks."""
    temporary = []
    try:
        with cache_lock(root):
            size = source.stat().st_size
            if not size or size > _limit(root): return False
            checksum = digest(source, check)
            entries = sorted((p for p in root.glob('*.mp4') if len(p.stem)==64 and all(c in '0123456789abcdef' for c in p.stem)), key=lambda p:p.stat().st_mtime_ns)
            total = sum(p.stat().st_size for p in entries)
            for p in entries:
                if total + size <= _limit(root): break
                total -= p.stat().st_size
                p.unlink(); p.with_suffix('.sha256').unlink(missing_ok=True)
            for suffix in ('.mp4', '.sha256'):
                fd, name = tempfile.mkstemp(dir=root, suffix=suffix+'.tmp')
                os.close(fd); temporary.append(Path(name))
            temporary[0].unlink()
            os.link(source, temporary[0])
            temporary[1].write_text(checksum, encoding='ascii')
            check()
            os.replace(temporary[0], root/(key+'.mp4'))
            os.replace(temporary[1], root/(key+'.sha256'))
            return True
    except InterruptedError: raise
    except OSError: return False
    finally:
        for p in temporary:
            try: p.unlink(missing_ok=True)
            except OSError: pass
