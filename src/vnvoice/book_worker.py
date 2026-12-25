"""Optional isolated audiobook execution. One worker per book, not per chunk.

Model memory is reclaimed by process exit. The same chapter/chunk checkpoint
pipeline remains authoritative; the parent never receives PCM or source text.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
from .worker_entry import worker_command
from .managed_process import managed_popen
import tempfile
import time
from threading import Event, Thread

from .book_jobs import run_audiobook, _write_manifest, _read_manifest
from .pipeline import Cancelled


class FileCancel:
    def __init__(self, path):
        self.path = Path(path)

    def is_set(self):
        return self.path.exists()

    def wait(self, timeout):
        deadline = time.monotonic() + timeout
        while not self.is_set() and time.monotonic() < deadline:
            time.sleep(max(0, min(.05, deadline-time.monotonic())))
        return self.is_set()


def _stop_tree(proc):
    """Terminate only this worker and its descendants, never unrelated apps."""
    if proc.poll() is not None:
        return
    if os.name == 'nt':
        try:
            subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'],
                           capture_output=True, timeout=10,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        except (OSError, subprocess.TimeoutExpired):
            pass
    else:
        import signal
        try: os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError: pass
    if proc.poll() is None:
        proc.terminate()
    try: proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        if os.name != 'nt':
            import signal
            try: os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError: pass
        proc.kill(); proc.wait(timeout=5)


def run_isolated_audiobook(path, output_dir, *, overall_progress=None, cancel=None,
                           auto_resume=False, **settings):
    """At most one fresh worker after a cooperative memory pause, never a crash.

    Explicit regeneration is never replayed. Edit plans may resume only if
    source, edit bytes and reference identity remain unchanged.
    """
    from .tts_memory import TTSMemoryPause
    from .resource_runtime import memory_snapshot
    eligible = bool(auto_resume and not settings.get('regenerate_selection'))
    # Protect automatic replay from source changes between worker attempts.
    from .media_integrity import source_signature, source_unchanged
    stamp = None
    if eligible:
        try:
            if Path(path).is_file():
                stamp = source_signature(path)
        except OSError:
            pass
        eligible = stamp is not None
    from .narration_content_cache import local_model_profile, digest_file
    edit_path = settings.get('edit_plan_path')
    edit_stamp = edit_digest = None
    if eligible and edit_path:
        try:
            edit_stamp = source_signature(edit_path)
            if stamp is None or edit_stamp[3] > 4_000_000:
                eligible = False
            else:
                edit_digest = digest_file(edit_path, cancel)
                eligible = source_unchanged(edit_path, edit_stamp)
        except InterruptedError:
            raise
        except OSError:
            eligible = False
    # Keep clone reference identity fixed across worker restarts, including DB
    # changes that switch a preset into a clone or point at another WAV.
    voice = settings.get('voice', 'Mặc định')
    def reference_state():
        from .db import get_voice
        row = get_voice(voice) if voice else None
        ref = row.get('reference_path') if row else None
        return (bool(row), source_signature(ref) if ref else None,
                digest_file(ref, cancel) if ref else None)
    ref_state = None
    if eligible and stamp is not None:
        try:
            ref_state = reference_state()
        except InterruptedError:
            raise
        except Exception:
            eligible = False
    cache_requested = bool(settings.get('content_cache'))
    cache_profile = local_model_profile() if eligible and cache_requested else None
    try:
        return _run_isolated_once(path, output_dir, overall_progress=overall_progress, cancel=cancel,
                                  **({'growth_guard':True} if eligible else {}), **settings)
    except TTSMemoryPause:
        if not eligible:
            raise
        deadline = time.monotonic() + 30
        stable = 0
        if overall_progress: overall_progress(0, 0, 'Worker đã giải phóng · chờ RAM để tiếp tục checkpoint')
        while time.monotonic() < deadline:
            if cancel is not None and cancel.is_set(): raise Cancelled('Đã dừng chờ RAM')
            snapshot = memory_snapshot()
            stable = stable + 1 if snapshot is not None and snapshot['available'] >= 3*2**30 else 0
            if stable >= 2:
                if overall_progress: overall_progress(0, 0, 'Đủ RAM · khởi động lại worker một lần')
                if not source_unchanged(path, stamp):
                    raise RuntimeError('Tài liệu đã thay đổi trong lúc chờ RAM; không tự chạy lại.')
                if edit_path and (not source_unchanged(edit_path, edit_stamp) or digest_file(edit_path, cancel) != edit_digest):
                    raise RuntimeError('Bản sửa đã thay đổi trong lúc chờ RAM; không tự chạy lại.')
                if ref_state is not None and reference_state() != ref_state:
                    raise RuntimeError('Mẫu giọng đã thay đổi trong lúc chờ RAM; không tự chạy lại.')
                if cache_requested and local_model_profile() != cache_profile:
                    raise RuntimeError('Hồ sơ model TTS đã thay đổi trong lúc chờ RAM; không tự chạy lại.')
                if cancel is not None and cancel.is_set():
                    raise Cancelled('Đã dừng chờ RAM')
                return _run_isolated_once(path, output_dir, overall_progress=overall_progress, cancel=cancel, growth_guard=True, **settings)
            if cancel is not None: cancel.wait(1)
            else: time.sleep(1)
        raise


def _run_isolated_once(path, output_dir, *, overall_progress=None, cancel=None, growth_guard=False, **settings):
    from .resource_runtime import model_scope, resource_plan, worker_environment
    from .config import DATA_DIR, LOG_DIR
    from .process_admission import worker_ticket
    if cancel is not None and cancel.is_set(): raise Cancelled('Đã dừng audiobook')
    # Keep the existing process-local admission occupied while the worker owns TTS.
    # The surrounding GUI task already holds its cross-instance execution lock.
    with model_scope(release_tts=True, cancel=cancel, task='audiobook worker'):
        plan = resource_plan()
        threads = str(plan['cpu_threads'])
        with tempfile.TemporaryDirectory(prefix='vnvoice-book-worker-') as td:
            work = Path(td)
            request = work/'request.json'; status = work/'progress.json'; result = work/'result.json'
            stop_path = work/'cancel'
            _write_manifest(request, {'path':str(Path(path).resolve()), 'output':str(Path(output_dir).expanduser().resolve()),
                                      'settings':settings, 'parent_pid':os.getpid(), 'admission':worker_ticket(), 'profile':plan['profile'], 'cpu_threads':int(threads), 'growth_guard':bool(growth_guard)})
            env = worker_environment(int(threads))
            env['VNVOICE_DATA_DIR'] = str(DATA_DIR.resolve())
            if settings.get('content_cache'):
                from .narration_content_cache import local_model_profile
                # The opt-in cache uses only the local SDK model inventory.
                # Never force offline mode when that inventory is unavailable.
                if local_model_profile():
                    env.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
            env['PYTHONPATH'] = str(Path(__file__).resolve().parents[1])+os.pathsep+env.get('PYTHONPATH','')
            if overall_progress: overall_progress(0,0,'Đang khởi động tiến trình audiobook riêng')
            with tempfile.TemporaryFile() as log, managed_popen(worker_command('book', request),
                        env=env, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0), start_new_session=os.name!='nt') as proc:
                last = None; emitted = 0.; cancelled_at = None
                started = time.monotonic(); peak = 0; min_available = None; samples = 0
                final = {}
                def emit():
                    nonlocal last, emitted, peak, min_available, samples
                    current = _read_manifest(status)
                    if not current: current = {'done':0,'total':0,'stage':'Đang khởi động worker'}
                    rss = None
                    try:
                        import psutil
                        rss = psutil.Process(proc.pid).memory_info().rss
                        available = psutil.virtual_memory().available
                        peak = max(peak, rss); samples += 1
                        min_available = available if min_available is None else min(available,min_available)
                    except Exception: pass
                    now = time.monotonic()
                    key = (current['done'],current['total'],current['stage'])
                    if overall_progress and (key!=last or now-emitted>=3):
                        label = str(current['stage'])
                        if rss is not None: label += f' · Worker RSS {rss/2**30:.2f} GiB'
                        overall_progress(int(current['done']),int(current['total']),label)
                        last=key; emitted=now
                try:
                    while proc.poll() is None:
                        if cancel is not None and cancel.is_set():
                            if cancelled_at is None:
                                stop_path.touch(); cancelled_at=time.monotonic()
                            elif time.monotonic()-cancelled_at>=15:
                                _stop_tree(proc)
                                raise Cancelled('Đã dừng worker; giữ các đoạn audio đã lưu. Chạy lại để tiếp tục.')
                        emit()
                        time.sleep(.3)
                    emit()
                    final = _read_manifest(result)
                    if final.get('status')=='paused':
                        if final.get('memory_pause'):
                            from .tts_memory import TTSMemoryPause
                            raise TTSMemoryPause(final.get('error','Tạm dừng tạo giọng để bảo vệ RAM'))
                        raise Cancelled(final.get('error','Đã dừng audiobook'))
                    if cancelled_at is not None and final.get('status')!='completed': raise Cancelled('Đã dừng audiobook')
                    if proc.returncode or final.get('status')!='completed':
                        log.seek(0,os.SEEK_END); log.seek(max(0,log.tell()-2400))
                        raise RuntimeError(final.get('error') or f'Worker audiobook thất bại ({proc.returncode}): '+log.read().decode('utf-8','replace'))
                    folder = Path(final['folder'])
                    if _read_manifest(folder/'audiobook.json').get('status')!='completed':
                        raise RuntimeError('Worker chưa ghi audiobook hoàn chỉnh.')
                    return str(folder)
                finally:
                    _stop_tree(proc)
                    # Persist only operational telemetry, not text/voice or API data.
                    try:
                        import uuid
                        report = LOG_DIR / ('book-worker-'+uuid.uuid4().hex+'.json')
                        _write_manifest(report, {'elapsed_seconds':round(time.monotonic()-started,3),
                             'sampled_peak_worker_rss_bytes':peak if samples else None,
                             'sampled_min_available_ram_bytes':min_available,'samples':samples,
                             'returncode':proc.returncode,'cpu_threads':int(threads),
                             'growth_guard':bool(growth_guard),'status':final.get('status','unknown'),
                             'memory_pause':bool(final.get('memory_pause'))})
                    except OSError: pass


def main():
    from .process_admission import child_admission
    request = Path(sys.argv[1]); data = json.loads(request.read_text(encoding='utf-8'))
    with child_admission(data.get('admission'), cancel=FileCancel(request.parent/'cancel')):
        return _main()


def _main():
    from .speaker_progress import write_progress
    from .tts_memory import TTSMemoryPause
    from .task_runtime import TaskCancelled
    from .resource_runtime import set_performance_profile, set_worker_cpu_limit
    from .db import init_db
    request = Path(sys.argv[1]); work = request.parent
    data = json.loads(request.read_text(encoding='utf-8'))
    stop = Event()
    # If the parent vanishes, do not leave an orphan holding the TTS model.
    def watch_parent():
        try:
            import psutil
            parent = psutil.Process(data['parent_pid'])
            while not stop.wait(1):
                if not parent.is_running(): os._exit(2)
        except Exception:
            # Parent telemetry unavailable; normal parent-managed shutdown still works.
            return
    Thread(target=watch_parent,daemon=True).start()
    try:
        set_performance_profile(data['profile']); set_worker_cpu_limit(data.get('cpu_threads')); init_db()
        from .narration_memory import NarrationMemoryGuard
        guard = NarrationMemoryGuard() if data.get('growth_guard') else None
        folder = run_audiobook(data['path'], data['output'], **data['settings'],
                   **({'committed_callback':guard.checkpoint} if guard else {}),
                   cancel=FileCancel(work/'cancel'),
                   overall_progress=lambda done,total,stage: write_progress(work/'progress.json',done,total,stage))
        _write_manifest(work/'result.json',{'status':'completed','folder':folder})
        return 0
    except (Cancelled, InterruptedError, TaskCancelled) as exc:
        _write_manifest(work/'result.json',{'status':'paused','error':str(exc),'memory_pause':isinstance(exc,TTSMemoryPause)})
        return 0
    except Exception as exc:
        _write_manifest(work/'result.json',{'status':'failed','error':str(exc)})
        return 1
    finally:
        stop.set()

if __name__=='__main__':
    sys.exit(main())
