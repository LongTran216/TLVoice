"""Single offline CPU/int8 Whisper lease for full ASR and regional review. Access only under MODEL_LOCK.
One daemon timer reclaims an idle lease; task boundaries also check memory.
"""
from pathlib import Path
from .model_lease_policy import idle_seconds, windows_model_token
from time import monotonic
import os
import stat

from .resource_runtime import memory_snapshot, MODEL_LOCK
from threading import Timer, Lock

_entry=None
_timer=None
_generation=0
_reused=False
_deadline_ttl=90
TTL=90
MIN_FREE=5*2**30
_stats_lock=Lock()
_stats=dict(hits=0, loads=0, load_seconds=0., releases=0)


def status():
    with _stats_lock:
        data = dict(_stats, cached=_entry is not None, idle_ttl_seconds=_deadline_ttl if _entry is not None else 0)
    data["requested_device"] = os.environ.get("VNVOICE_ASR_DEVICE", "auto")
    data["cached_backend"] = (_entry[0][-2:] if _entry is not None else None)
    return data


def _record(**values):
    with _stats_lock:
        for k,v in values.items(): _stats[k]+=v


def _identity(factory, path, threads, device="cpu", compute_type="int8"):
    try:
        root=Path(path).resolve(strict=True)
        files=[]
        for p in sorted(root.rglob('*')):
            resolved=p.resolve(strict=True)
            st=resolved.stat()
            if stat.S_ISREG(st.st_mode):
                token = windows_model_token(resolved)
                if token is None: return None
                files.append((str(p.relative_to(root)), os.path.normcase(str(resolved)), st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns, token))
        files=tuple(files)
        return (factory,str(root),files,threads,device,compute_type) if files else None
    except (OSError, RuntimeError, ValueError):
        return None



def release():
    global _entry, _timer, _generation, _reused, _deadline_ttl
    _generation += 1
    _reused = False
    _deadline_ttl = TTL
    if _entry is not None: _record(releases=1)
    _entry=None
    if _timer is not None:
        _timer.cancel(); _timer=None


def reclaim(force=False):
    global _deadline_ttl
    if _entry is not None:
        if force:
            release()
            return
        from .resource_runtime import _profile
        _deadline_ttl = idle_seconds(memory_snapshot(), _profile, reused=_reused)
        if not _deadline_ttl or monotonic()-_entry[2] >= _deadline_ttl:
            release()


def _schedule_expiry(delay=None):
    global _timer, _generation
    _generation += 1
    token = _generation
    if _timer is not None: _timer.cancel()
    def expire():
        with MODEL_LOCK:
            global _timer
            if token != _generation: return
            _timer = None
            reclaim()
            if _entry is not None:
                _schedule_expiry(max(.1, _deadline_ttl - (monotonic()-_entry[2]) + .1))
    _timer=Timer(_deadline_ttl+.1 if delay is None else delay,expire); _timer.daemon=True; _timer.start()


def touch():
    global _entry
    if _entry is not None:
        _entry=(_entry[0],_entry[1],monotonic())
        if _timer is None: _schedule_expiry()


def _asr_backend():
    """Select only a compute type the installed CTranslate2 build reports.

    Auto deliberately prefers CPU/int8 on legacy GPUs that expose CUDA but
    lack an efficient low-precision kernel (e.g. 940MX reporting float32 only).
    Explicit CUDA remains available and uses the best supported type, including
    float32 when that is the only option. Auto mode still falls back to CPU if
    CUDA model construction fails.
    """
    requested = os.environ.get("VNVOICE_ASR_DEVICE", "auto").strip().lower()
    if requested not in ("auto", "cpu", "cuda"):
        raise ValueError("VNVOICE_ASR_DEVICE phải là auto, cpu hoặc cuda")
    if requested == "cpu":
        return "cpu", "int8"
    try:
        import ctranslate2
        if int(ctranslate2.get_cuda_device_count()) <= 0:
            raise RuntimeError("CUDA device count is zero")
        supported = set(ctranslate2.get_supported_compute_types("cuda"))
    except Exception as exc:
        if requested == "cuda":
            raise RuntimeError("Đã yêu cầu CUDA nhưng không đọc được compute type tương thích của CTranslate2.") from exc
        return "cpu", "int8"
    # Prefer efficient mixed/low precision. float32-only mobile GPUs are
    # intentionally CPU/int8 in auto mode to avoid slow VRAM-bound inference.
    priority = ("int8_float16", "float16", "int8", "float32")
    selected = next((kind for kind in priority if kind in supported), None)
    if selected is None:
        if requested == "cuda":
            raise RuntimeError("CTranslate2 không công bố compute type CUDA được hỗ trợ.")
        return "cpu", "int8"
    if requested == "auto" and selected == "float32":
        return "cpu", "int8"
    return "cuda", selected


def acquire(factory, path, threads):
    global _entry, _reused, _deadline_ttl
    from .resource_runtime import invalidate_failed_model_cache
    invalidate_failed_model_cache('region_model_cache', release)
    reclaim()
    device, compute_type = _asr_backend()
    key=_identity(factory, path, threads, device, compute_type)
    if key is not None and _entry is not None and _entry[0]==key:
        model=_entry[1]; _record(hits=1); _reused=True; touch(); reclaim(); return model,True
    release()
    from .resource_runtime import protect_model_load
    protect_model_load()
    started=monotonic()
    try:
        model=factory(path,device=device,compute_type=compute_type,cpu_threads=threads,local_files_only=True)
    except Exception:
        if device != "cuda" or os.environ.get("VNVOICE_ASR_DEVICE", "auto").strip().lower() == "cuda":
            raise
        # Older mobile GPUs (including some GeForce 940MX configurations) may
        # expose CUDA but lack a compatible kernel/runtime. Keep recognition usable.
        device, compute_type = "cpu", "int8"
        key=_identity(factory, path, threads, device, compute_type)
        model=factory(path,device=device,compute_type=compute_type,cpu_threads=threads,local_files_only=True)
    _record(loads=1, load_seconds=monotonic()-started)
    if key is not None and _identity(factory, path, threads, device, compute_type) != key:
        raise RuntimeError('Model Whisper đã thay đổi trong khi nạp; hãy thử lại.')
    mem=memory_snapshot()
    from .resource_runtime import _profile
    _deadline_ttl = idle_seconds(mem, _profile)
    if key is not None and _deadline_ttl:
        _entry=(key,model,monotonic()); _schedule_expiry()
    return model,False
