"""One isolated dubbing job, using the existing authoritative render pipeline.
No automatic replay of explicit regeneration. IPC carries JSON, never PCM.
"""
import inspect
import json
import os
import subprocess
import sys
from .worker_entry import worker_command
from .managed_process import managed_popen
import tempfile
import time
from dataclasses import asdict
from pathlib import Path
from threading import Event, Thread
from .subtitle_dubbing import render_subtitle_dubbing as render
from .book_worker import FileCancel, _stop_tree
from .book_jobs import _write_manifest, _read_manifest
from .tts_memory import TTSMemoryPause


def _json_path(value):
    if isinstance(value, Path):
        return str(value)
    raise TypeError(f'Không hỗ trợ dữ liệu worker: {type(value).__name__}')


def active_dubbing_settings(settings):
    """Discard retired fields at both IPC boundaries; preserve input mapping."""
    return {key: value for key, value in settings.items() if key not in (
        'prosody_source', 'emotion_bank', 'emotion_language', 'transfer_dynamics', 'emotion_report')}


def wait_for_memory(cancel, progress=None, *, timeout=45, snapshot=None, clock=None, sleep=None):
    """Require three consecutive cold-load-safe samples; fail closed on missing telemetry."""
    from .resource_runtime import memory_snapshot
    snapshot = snapshot or memory_snapshot
    clock = clock or time.monotonic
    sleep = sleep or time.sleep
    deadline = clock() + timeout
    streak = 0
    while clock() < deadline:
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Đã dừng khi chờ RAM')
        sample = snapshot()
        available = sample.get('available') if sample else None
        streak = streak + 1 if available is not None and isinstance(available, (int, float)) and not isinstance(available, bool) and available >= 2 * 2**30 else 0
        if progress: progress(available, max(0, deadline-clock()))
        if streak >= 3: return True
        sleep(min(1, max(0, deadline-clock())))
    return False


def render_subtitle_dubbing(*args, auto_resume=False, **kwargs):
    """Opt-in bounded replay only for checkpointed, non-regeneration jobs."""
    settings = inspect.signature(render).bind(*args, **kwargs).arguments
    eligible = (auto_resume and settings.get('checkpoint_dir') is not None
                and not settings.get('regenerate_rows') and not settings.get('review_only')
                and not settings.get('quality_retry'))
    callback = settings.get('progress')
    last = [0, 0]
    def report(done, total, message):
        if total > 0: last[:] = [done, total]
        if callback: callback(done, total, message)
    if eligible:
        settings['progress'] = report
        args, kwargs = (), dict(settings)
    try:
        return _render_once(*args, **kwargs)
    except TTSMemoryPause as pause_error:
        if not eligible: raise
        last_available = [None]
        def waiting(available, remaining):
            last_available[0] = available
            ram = f'{available/2**30:.2f} GiB' if available is not None else 'chưa đo được'
            if callback:
                callback(*last, f'Chờ RAM ổn định · {ram} / cần 2.00 GiB · còn {remaining:.0f}s')
        if not wait_for_memory(settings.get('cancel'), waiting):
            final_ram = (f'{last_available[0]/2**30:.2f} GiB'
                         if last_available[0] is not None else 'không có số đo')
            raise TTSMemoryPause(
                f'{pause_error} Chưa thể tự tiếp tục: sau tối đa 45 giây RAM vẫn chưa đạt '
                f'2.00 GiB trong 3 lần đo liên tiếp (lần đo cuối: {final_ram}). '
                'Checkpoint được giữ; hãy giải phóng RAM rồi tiếp tục tác vụ.'
            ) from pause_error
        from .subtitle_dubbing import check_cancel
        check_cancel(settings.get('cancel'))
        if callback: callback(*last, 'RAM ổn định · phục hồi checkpoint (1/1)')
        return _render_once(*args, **kwargs)


def _render_once(*args, **kwargs):
    """GUI entry point; source and onedir use the same isolated pipeline."""
    bound = inspect.signature(render).bind(*args, **kwargs)
    settings = active_dubbing_settings(bound.arguments)
    cues = [asdict(c) for c in settings.pop('cues')]
    cancel = settings.pop('cancel', None)
    progress = settings.pop('progress', None)
    timing = settings.pop('timing_out', None)
    if timing is not None:
        if not isinstance(timing, dict): raise ValueError('Báo cáo thời lượng không hợp lệ')
        timing.clear()
    from .resource_runtime import model_scope, resource_plan, worker_environment
    from .config import DATA_DIR, LOG_DIR
    from .process_admission import worker_ticket
    from .subtitle_dubbing import check_cancel
    from .performance_monitor import PerformanceMonitor
    import uuid
    check_cancel(cancel)
    with model_scope(release_tts=True, cancel=cancel, task='dubbing worker'):
        plan = resource_plan()
        with tempfile.TemporaryDirectory(prefix='vnvoice-dubbing-worker-') as td:
            work = Path(td)
            request = work/'request.json'
            request.write_text(json.dumps(dict(cues=cues, settings=settings, timing=timing is not None,
                parent_pid=os.getpid(), admission=worker_ticket(), profile=plan['profile'], cpu_threads=plan['cpu_threads']),
                ensure_ascii=False, default=_json_path), encoding='utf-8')
            env = worker_environment(plan['cpu_threads'])
            env['VNVOICE_DATA_DIR'] = str(DATA_DIR.resolve())
            env['PYTHONPATH'] = str(Path(__file__).resolve().parents[1])+os.pathsep+env.get('PYTHONPATH','')
            if progress: progress(0,0,'Đang khởi động worker lồng tiếng riêng')
            with tempfile.TemporaryFile() as log, managed_popen(worker_command('dubbing', request),
                    env=env, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                    creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0), start_new_session=os.name!='nt') as proc:
                monitor = PerformanceMonitor(); monitor.start()
                stopped = None; last = None; emitted = 0.; final = {}
                try:
                    while proc.poll() is None:
                        if cancel is not None and cancel.is_set():
                            if stopped is None:
                                (work/'cancel').touch(); stopped = time.monotonic()
                            elif time.monotonic()-stopped >= 15:
                                _stop_tree(proc)
                                raise InterruptedError('Đã dừng worker lồng tiếng; giữ checkpoint đã lưu.')
                        current = _read_manifest(work/'progress.json')
                        key = (current.get('done',0),current.get('total',0),current.get('stage','Đang khởi động worker'))
                        now = time.monotonic()
                        if progress and (key != last or now-emitted >= 3):
                            label = key[2]
                            try:
                                import psutil
                                rss = psutil.Process(proc.pid).memory_info().rss
                                if rss > 0: label += f' · Worker RSS {rss/2**20:.0f} MiB'
                            except Exception: pass
                            progress(key[0],key[1],label); last=key; emitted=now
                        time.sleep(.15)
                    final = _read_manifest(work/'result.json')
                    if final.get('status') == 'paused':
                        exc = TTSMemoryPause if final.get('memory_pause') else InterruptedError
                        raise exc(final.get('error','Đã dừng lồng tiếng'))
                    if final.get('status') != 'completed' or proc.returncode:
                        if stopped is not None: raise InterruptedError('Đã dừng lồng tiếng')
                        raise RuntimeError(final.get('error') or f'Worker lồng tiếng kết thúc bất thường ({proc.returncode}); giữ checkpoint.')
                    if timing is not None: timing.update(final['timing'])
                    return final['result']
                finally:
                    _stop_tree(proc)
                    telemetry = monitor.finish()
                    try:
                        _write_manifest(LOG_DIR/('dubbing-worker-'+uuid.uuid4().hex+'.json'),
                            dict(telemetry, status=final.get('status','unknown'), cpu_threads=plan['cpu_threads'],
                                 returncode=proc.returncode, elapsed_seconds=round(time.monotonic()-monitor.started,3)))
                    except OSError: pass


def main():
    from .process_admission import child_admission
    request = Path(sys.argv[1]); data = json.loads(request.read_text(encoding='utf-8'))
    with child_admission(data.get('admission'), cancel=FileCancel(request.parent/'cancel')):
        return _main()


def _main():
    from .video_tools import Cue
    from .db import init_db, add_job
    from .resource_runtime import set_performance_profile, set_worker_cpu_limit
    from .speaker_progress import write_progress
    from .service import suppress_tts_history
    from .task_runtime import TaskCancelled
    from .pipeline import Cancelled
    request = Path(sys.argv[1]); work = request.parent
    data = json.loads(request.read_text(encoding='utf-8'))
    stop = Event()
    def watch_parent():
        try:
            import psutil
            parent = psutil.Process(data['parent_pid'])
            while not stop.wait(1):
                if not parent.is_running(): os._exit(2)
        except Exception: return
    Thread(target=watch_parent, daemon=True).start()
    try:
        init_db(); set_performance_profile(data['profile']); set_worker_cpu_limit(data['cpu_threads'])
        timing = {} if data['timing'] else None
        with suppress_tts_history():
            result = render([Cue(**c) for c in data['cues']], **active_dubbing_settings(data['settings']),
                timing_out=timing, cancel=FileCancel(work/'cancel'),
                progress=lambda d,t,m:write_progress(work/'progress.json',d,t,m))
        if isinstance(result,str):
            add_job('dubbing','completed',result)
        _write_manifest(work/'result.json',dict(status='completed',result=result,timing=timing))
        return 0
    except (InterruptedError, TaskCancelled, Cancelled) as exc:
        _write_manifest(work/'result.json',dict(status='paused',error=str(exc),memory_pause=isinstance(exc,TTSMemoryPause)))
        return 0
    except Exception as exc:
        _write_manifest(work/'result.json',dict(status='failed',error=str(exc)))
        return 1
    finally: stop.set()


if __name__ == '__main__':
    raise SystemExit(main())
