"""Bounded preview extraction; no Qt objects in background threads."""
import subprocess, shutil, tempfile
from threading import Timer, Thread, Event, local, RLock, Lock
from contextlib import contextmanager
from .task_runtime import TaskCancelled
from .runtime_diagnostics import find_executable
from pathlib import Path
from functools import wraps
from inspect import signature as callable_signature
from .media_integrity import source_signature as _base_signature
from .media_decode_diagnostics import inspect_log, TRUNCATION_MARKERS
from collections import OrderedDict, namedtuple
from sys import getsizeof
from .preview_cache import persistent_preview, thumbnail_times
from .resource_runtime import background_cpu_budget as cpu_budget
from .media_execution import preview_slot

_context = local()

def source_signature(path):
    return (*_base_signature(path), Path(path).stat().st_ctime_ns)

def source_unchanged(path, signature):
    try:
        return source_signature(path) == signature
    except OSError:
        return False

def _optional_signature(path):
    try:
        return source_signature(path)
    except (OSError, TypeError, ValueError):
        return None

def _check_cancel():
    token = getattr(_context, 'token', None)
    if token is not None and token.is_set():
        raise TaskCancelled('Preview extraction cancelled')

def cancellable_preview(token, fn, *args):
    old = getattr(_context, 'token', None)
    _context.token = token
    try:
        _check_cancel()
        result = fn(*args)
        _check_cancel()
        return result
    finally:
        _context.token = old

@contextmanager
def _watch_cancel(proc):
    token = getattr(_context, 'token', None)
    done = Event()
    def watch():
        while not done.wait(.05):
            if token.is_set():
                try: proc.kill()
                except OSError: pass
                return
    worker = Thread(target=watch, daemon=True) if token is not None else None
    if worker: worker.start()
    try:
        yield
    finally:
        done.set()
        if worker: worker.join()
        _check_cancel()

def _run(args):
    with preview_slot(_check_cancel):
        return _run_admitted(args)

def _run_admitted(args):
    exe=find_executable('ffmpeg')
    if not exe: raise RuntimeError('FFmpeg not found')
    _check_cancel()
    threads = str(cpu_budget(2))
    with subprocess.Popen([exe,'-nostdin','-v','error','-filter_threads',threads,'-threads',threads,*args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as proc:
        with _watch_cancel(proc):
            try: out, err = proc.communicate(timeout=60)
            except subprocess.TimeoutExpired:
                proc.kill(); proc.communicate(); raise
            _check_cancel()
            if proc.returncode: raise subprocess.CalledProcessError(proc.returncode, proc.args, out, err)
            return out

def _accumulate_peaks(peaks, raw, index, total):
    """Vectorized bounded PCM binning, exact integer bin mapping."""
    import numpy as np
    samples = np.frombuffer(raw, dtype='<i2')
    if not samples.size: return index
    first = min(len(peaks)-1, index*len(peaks)//total)
    last = min(len(peaks)-1, (index+samples.size-1)*len(peaks)//total)
    if first == last and isinstance(first, (int, np.integer)):
        peaks[first] = max(peaks[first], max(int(samples.max()), -int(samples.min()))/32768.0)
        return index+samples.size
    # Generate only occupied bin boundaries when bins span multiple samples.
    # Dense/sparse windows retain vectorized per-sample mapping; guard integer
    # arithmetic for extremely large offsets before choosing either path.
    n = len(peaks)
    limit = np.iinfo(np.int64).max
    if total >= n and last-first+1 <= samples.size//4 and (last*total+n-1) <= limit:
        bins = np.arange(first, last+1, dtype=np.int64)
        starts = (bins*total+n-1)//n-index
        starts[0] = 0
    else:
        if (index+samples.size-1)*n <= limit and total <= limit:
            indices = np.minimum(n-1, (np.arange(index,index+samples.size,dtype=np.int64)*n)//total)
        else:
            indices = np.fromiter((min(n-1, i*n//total)
                                   for i in range(index,index+samples.size)),
                                  dtype=np.intp, count=samples.size)
        starts = np.r_[0, np.flatnonzero(indices[1:] != indices[:-1])+1]
        bins = indices[starts]
    values = np.asarray(peaks, dtype=np.float64)
    # int16 minimum (-32768) must not overflow during absolute value.
    values[bins] = np.maximum(values[bins], np.maximum.reduceat(np.abs(samples.astype(np.int32)), starts)/32768.0)
    if values is not peaks:
        peaks[:] = values.tolist()
    return index+samples.size

@contextmanager
def _preview_lock(locks, key):
    lock = locks[hash(key) % len(locks)]
    while not lock.acquire(timeout=.05):
        _check_cancel()
    try:
        _check_cancel()
        yield
    finally:
        lock.release()


def _successful_cache(maxsize, valid, *, canonical=False, maxbytes=8 * 1024 * 1024):
    """Bounded cache which does not poison later seeks with transient failures."""
    def decorate(fn):
        entries = OrderedDict(); lock = RLock(); stripes = tuple(Lock() for _ in range(32))
        used = 0
        generation = 0
        parameters = callable_signature(fn) if canonical else None
        @wraps(fn)
        def call(*args, **kwargs):
            nonlocal used
            _check_cancel()
            if parameters is not None:
                bound = parameters.bind(*args, **kwargs)
                bound.apply_defaults()
                # All equivalent requests share both memory and disk keys.
                for name, cap in (("count", 32), ("bins", 4096)):
                    if name in bound.arguments:
                        bound.arguments[name] = max(1, min(cap, int(bound.arguments[name])))
                args, kwargs = bound.args, bound.kwargs
            # The caller's timestamp alone does not identify replaced media.
            path = args[0] if args else kwargs.get('path')
            try:
                signature = source_signature(path)
            except (OSError, TypeError, ValueError):
                return fn(*args, **kwargs)
            key = (signature, args, tuple(sorted(kwargs.items())))
            with _preview_lock(stripes, key):
                with lock:
                    if key in entries and source_unchanged(path, signature):
                        entries.move_to_end(key)
                        return list(entries[key][0])
                    epoch = generation
                result = fn(*args, **kwargs)
                _check_cancel()
                if not source_unchanged(path, signature):
                    return []
                if valid(result,args,kwargs):
                    import sys
                    payload = tuple(result)
                    weight = sys.getsizeof(payload) + sum(sys.getsizeof(v) + (sum(sys.getsizeof(x) for x in v) if isinstance(v, tuple) else 0) for v in payload)
                    with lock:
                        if epoch == generation and weight <= maxbytes:
                            if key in entries: used -= entries.pop(key)[1]
                            entries[key] = (payload, weight); used += weight
                            while len(entries)>maxsize or used>maxbytes:
                                used -= entries.popitem(last=False)[1][1]
                return result
        def clear():
            nonlocal used, generation
            with lock:
                entries.clear(); used = 0; generation += 1
        call.cache_clear = clear
        return call
    return decorate


def _complete_viewport(result,args,kwargs):
    count = kwargs.get('count', args[4] if len(args)>4 else 0)
    return len(result) == max(1,min(32,int(count)))


# The component caches below are sufficient; don't retain partial aggregate results.
def extract(path, stamp, duration):
    return overview_thumbnails(path,stamp,duration),audio_peaks(path,stamp,duration)

@_successful_cache(8, lambda result,a,k: len(result)==8 and
                   [i for i,_ in result]==list(range(8)) and
                   all(b.startswith(b"\xff\xd8") for _,b in result), canonical=True)
@persistent_preview("overview-thumbs", exact_thumbnail_times=True)
def overview_thumbnails(path,stamp,duration):
    thumbs=[]
    initial = _optional_signature(path)
    for i in range(8):
        _check_cancel()
        if initial is not None and not source_unchanged(path, initial):
            return []
        try:
            data=_preview_frame(path, stamp, str(duration*(i+.5)/8000), '120:68')
            if data: thumbs.append((i,data))
        except (OSError, subprocess.SubprocessError): pass
    return thumbs if initial is None or source_unchanged(path, initial) else []

def _stream_peaks(path, start, duration, bins, rate):
    with preview_slot(_check_cancel):
        return _stream_peaks_admitted(path, start, duration, bins, rate)

def _stream_peaks_admitted(path, start, duration, bins, rate):
    """Bounded streaming decode; reject known truncation even on FFmpeg exit 0."""
    import numpy as np
    exe = find_executable('ffmpeg')
    if not exe or duration <= 0: return []
    _check_cancel()
    initial = _optional_signature(path)
    peaks = np.zeros(bins, dtype=np.float64)
    args = [exe, '-nostdin', '-v', 'error', '-threads', str(cpu_budget(2))]
    if start: args += ['-ss', str(start/1000)]
    args += ['-i', path, '-t', str(duration/1000), '-vn', '-ac', '1', '-ar', str(rate), '-f', 's16le', 'pipe:1']
    with tempfile.TemporaryFile() as err:
        proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=err, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        expired = Event()
        def timeout():
            expired.set()
            try: proc.kill()
            except OSError: pass
        watchdog = Timer(120, timeout); watchdog.daemon = True; watchdog.start()
        try:
            with _watch_cancel(proc):
                index = 0; total = max(1, duration*(rate//1000))
                blocks = 0
                while raw := proc.stdout.read(8192):
                    _check_cancel()
                    if blocks % 16 == 0 and initial is not None and not source_unchanged(path, initial):
                        return []
                    blocks += 1
                    if len(raw)%2: return []
                    index = _accumulate_peaks(peaks, raw, index, total)
                if proc.wait(timeout=10) != 0 or not index or expired.is_set(): return []
                diagnostic = inspect_log(err, _check_cancel)
                if any(marker in diagnostic.lower() for marker in TRUNCATION_MARKERS): return []
                _check_cancel()
                return peaks.tolist() if initial is None or source_unchanged(path, initial) else []
        finally:
            watchdog.cancel()
            if proc.poll() is None: proc.kill(); proc.wait()
            proc.stdout.close()

@_successful_cache(8, lambda result,a,k: len(result)==256, canonical=True)
@persistent_preview("overview-audio", expected_peaks=lambda args, kwargs: 256)
def audio_peaks(path,stamp,duration):
    return _stream_peaks(path, 0, duration, 256, 2000)

_frame_locks = tuple(Lock() for _ in range(32))

_FrameCacheInfo = namedtuple('FrameCacheInfo', 'hits misses maxsize currsize')


def _bounded_frame_cache(maxsize=128, maxbytes=8 * 1024 * 1024):
    """Byte-bounded LRU; external stripe locks provide cancellable single-flight.

    Generation fences prevent an in-flight seek from undoing a cache clear.
    Only payload bytes and their Python bytes header are accounted for.
    """
    def decorate(fn):
        entries = OrderedDict()
        lock = RLock()
        used = hits = misses = generation = 0

        @wraps(fn)
        def call(*args):
            nonlocal used, hits, misses
            _check_cancel()
            with lock:
                if args in entries:
                    hits += 1
                    entries.move_to_end(args)
                    return entries[args][0]
                misses += 1
                epoch = generation
            data = fn(*args)
            _check_cancel()
            weight = getsizeof(data)
            with lock:
                if epoch == generation and weight <= maxbytes:
                    if args in entries:
                        used -= entries.pop(args)[1]
                    entries[args] = (data, weight)
                    used += weight
                    while len(entries) > maxsize or used > maxbytes:
                        used -= entries.popitem(last=False)[1][1]
            return data

        def clear():
            nonlocal used, hits, misses, generation
            with lock:
                entries.clear()
                used = hits = misses = 0
                generation += 1

        def info():
            with lock:
                return _FrameCacheInfo(hits, misses, maxsize, len(entries))

        def bytes_used():
            with lock:
                return used

        call.cache_clear = clear
        call.cache_info = info
        call.cache_bytes = bytes_used
        return call
    return decorate


@_bounded_frame_cache()
def _viewport_frame_cached(path, stamp, timestamp, signature, scale="160:90"):
    """Reuse exact frames across overlapping viewports; never cache failed seeks."""
    data = _run(['-ss',(str(timestamp/1000) if not isinstance(timestamp,str) else timestamp),'-an','-sn','-dn','-i',path,'-map','0:v:0','-an','-frames:v','1','-vf',f'scale={scale}:force_original_aspect_ratio=decrease','-f','image2pipe','-vcodec','mjpeg','pipe:1'])
    if not data or (scale == '120:68' and not data.startswith(b'\xff\xd8')):
        raise OSError('Invalid preview frame')
    _check_cancel()
    if signature is not None and not source_unchanged(path, signature):
        raise OSError('Media changed during preview extraction')
    return data


def _preview_frame(path, stamp, timestamp, scale):
    try:
        signature = source_signature(path)
    except (OSError, TypeError, ValueError):
        return _viewport_frame_cached.__wrapped__(path, stamp, timestamp, None, scale)
    # lru_cache alone permits duplicate concurrent misses. Serialize only
    # matching stripes, with cancellation while waiting and no cached failures.
    with _preview_lock(_frame_locks, (path, stamp, timestamp, signature, scale)):
        if not source_unchanged(path, signature):
            raise OSError('Media changed before preview extraction')
        return _viewport_frame_cached(path, stamp, timestamp, signature, scale)


def _viewport_frame(path, stamp, timestamp):
    return _preview_frame(path, stamp, timestamp, "160:90")


_viewport_frame.cache_clear = _viewport_frame_cached.cache_clear
_viewport_frame.cache_info = _viewport_frame_cached.cache_info
_viewport_frame.cache_bytes = _viewport_frame_cached.cache_bytes


@_successful_cache(24, _complete_viewport, canonical=True)
@persistent_preview("thumbs", exact_thumbnail_times=True)
def viewport_thumbnails(path, stamp, start, end, count):
    """Timestamped frames for the visible window, bounded to 32 seeks."""
    count=max(1,min(32,int(count)))
    result=[]
    frames = {}
    initial = _optional_signature(path)
    for t in thumbnail_times(start, end, count):
        _check_cancel()
        if initial is not None and not source_unchanged(path, initial):
            return []
        try:
            if t not in frames:
                frames[t] = None
                frames[t] = _viewport_frame(path, stamp, t)
            data = frames[t]
            _check_cancel()
            if data: result.append((t,data))
        except (OSError, subprocess.SubprocessError): pass
    return result


def _viewport_bins(args, kwargs):
    return max(1,min(4096,int(kwargs.get('bins', args[2] if len(args)>2 else 512))))

@_successful_cache(24, lambda result,a,k: len(result)==_viewport_bins(a[2:],k), canonical=True)
@persistent_preview("viewport-audio", expected_peaks=_viewport_bins)
def viewport_audio(path, stamp, start, end, bins=512):
    return _stream_peaks(path, start, end-start, max(1,min(4096,int(bins))), 4000)

def viewport_preview(path,stamp,start,end,count):
    return viewport_thumbnails(path,stamp,start,end,count),viewport_audio(path,stamp,start,end)
