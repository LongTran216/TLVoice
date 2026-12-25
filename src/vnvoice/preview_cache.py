"""Bounded, optional persistent timeline cache. Never deserialize executable data."""
import base64
import hashlib
import json
import os
import tempfile
from functools import wraps
from pathlib import Path
from threading import RLock

MAX_BYTES = 128 * 1024 * 1024
MAX_ENTRY = 4 * 1024 * 1024
_lock = RLock()


def cache_root():
    return Path(os.environ.get('VNVOICE_PREVIEW_CACHE') or (Path(os.environ.get('LOCALAPPDATA') or Path.home()/'.cache')/'VNVoice'/'preview-v1'))


def thumbnail_times(start, end, count):
    count = max(1, min(32, int(count)))
    return [round(start + (end-start)*(i+.5)/count) for i in range(count)]


def _expected_times(kind, args, kwargs):
    if kind == 'overview-thumbs':
        return list(range(8))
    return thumbnail_times(kwargs.get('start', args[0] if args else 0),
                           kwargs.get('end', args[1] if len(args)>1 else 0),
                           kwargs.get('count', args[2] if len(args)>2 else 0))


def _valid_frames(result, kind, args, kwargs, exact):
    times = [t for t, _ in result]
    count = 8 if kind == 'overview-thumbs' else max(1, min(32, int(kwargs.get('count', args[2] if len(args)>2 else 0))))
    return (len(times) == count and
            (times == _expected_times(kind, args, kwargs) if exact else len(set(times)) == count) and
            all(b.startswith(b'\xff\xd8') for _, b in result))


def persistent_preview(kind, *, expected_peaks=None, exact_thumbnail_times=False):
    def decorate(fn):
        @wraps(fn)
        def call(path, stamp, *args, **kwargs):
            if os.environ.get('VNVOICE_DISABLE_PREVIEW_CACHE') == '1':
                return fn(path, stamp, *args, **kwargs)
            try:
                source = Path(path).resolve(strict=True)
                stat = source.stat()
                key = hashlib.sha256(json.dumps([kind if expected_peaks is None else kind+":verified-pcm-v2", str(source), stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stamp, args, kwargs], sort_keys=True).encode()).hexdigest()
                root = cache_root(); target = root/(key+'.json')
                with _lock:
                    if not root.is_symlink() and not target.is_symlink() and target.is_file() and target.stat().st_size <= MAX_ENTRY:
                        try:
                            data = json.loads(target.read_text(encoding='utf-8'))
                            if not isinstance(data, list): raise ValueError('invalid cache shape')
                            if kind in ('thumbs','overview-thumbs'):
                                result = [(int(t), base64.b64decode(b, validate=True)) for t,b in data]
                                if not _valid_frames(result, kind, args, kwargs, exact_thumbnail_times): raise ValueError('invalid frames')
                            else:
                                if any(type(v) not in (int, float) for v in data): raise ValueError('invalid peak type')
                                result = [float(v) for v in data]
                                if not result or len(result)>4096 or (expected_peaks is not None and len(result)!=expected_peaks(args,kwargs)) or not all(0<=v<=1 for v in result): raise ValueError('invalid peaks')
                            current = source.stat()
                            if (current.st_dev, current.st_ino, current.st_size, current.st_mtime_ns, current.st_ctime_ns) != (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns):
                                raise ValueError("source changed")
                            os.utime(target, None)
                            return result
                        except (ValueError, TypeError, OSError, OverflowError, KeyError, RecursionError):
                            pass
            except (OSError, ValueError, TypeError, RecursionError):
                return fn(path, stamp, *args, **kwargs)
            result = fn(path, stamp, *args, **kwargs)
            if not result: return result
            # Never persist incomplete thumbnail extractions or non-JPEG data.
            if kind in ('thumbs','overview-thumbs'):
                if not _valid_frames(result, kind, args, kwargs, exact_thumbnail_times): return result
                data = [(t,base64.b64encode(b).decode('ascii')) for t,b in result]
            else:
                if expected_peaks is not None and len(result)!=expected_peaks(args,kwargs): return result
                data = result
            try:
                current = source.stat()
                if (current.st_dev, current.st_ino, current.st_size, current.st_mtime_ns, current.st_ctime_ns) != (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns): return result
                payload = json.dumps(data, allow_nan=False, separators=(',',':')).encode()
                if len(payload)>min(MAX_ENTRY,MAX_BYTES): return result
                with _lock:
                    if root.is_symlink(): return result
                    root.mkdir(parents=True,exist_ok=True)
                    fd, tmp = tempfile.mkstemp(dir=root,suffix='.tmp')
                    try:
                        with os.fdopen(fd,'wb') as f: f.write(payload)
                        os.replace(tmp,target)
                    finally:
                        Path(tmp).unlink(missing_ok=True)
                    from .cache_eviction import fingerprint, safe_evict
                    import re
                    entries=[]
                    for p in root.glob('*.json'):
                        if not re.fullmatch(r'[0-9a-f]{64}\.json',p.name): continue
                        try:
                            st=fingerprint(p); entries.append((st[3],st[2],p,st))
                        except (OSError,ValueError): pass
                    total=sum(size for _,size,_,_ in entries)
                    for _,size,p,st in sorted(entries):
                        if total<=MAX_BYTES: break
                        if safe_evict(root,p,st): total-=size
            except (OSError, ValueError, TypeError, RecursionError): pass
            return result
        return call
    return decorate
