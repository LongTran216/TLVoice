"""CPU speaker processing: Sherpa-ONNX only."""
from dataclasses import dataclass
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import time
import threading
from .runtime_diagnostics import require_executable
from .managed_process import managed_popen
from .worker_entry import worker_command

@dataclass(frozen=True)
class SpeakerTurn:
    start_ms: int
    end_ms: int
    speaker: str
    support_score: float | None = None


def assign_speakers(cues, turns):
    from .speaker_quality import assess_cues
    return [a.speaker if not a.ambiguous and not a.overlap else 'Chưa rõ'
            for a in assess_cues(cues, turns)]


def _root():
    return Path(os.environ.get('VNVOICE_PORTABLE_ROOT', Path(__file__).resolve().parents[2])).resolve()


def speaker_python(engine):
    """Shared environment, independent worker processes."""
    if engine == 'sherpa_onnx':
        return sys.executable
    raise ValueError('Engine không hỗ trợ; hãy chọn Sherpa-ONNX.')


def engine_ready(engine):
    """Cheap dependency discovery, NOT an import or model-readiness guarantee."""
    if engine != 'sherpa_onnx':
        return False
    python = speaker_python(engine)
    if python != sys.executable:
        return Path(python).is_file()
    import importlib.util
    try:
        return importlib.util.find_spec(engine) is not None
    except (ImportError, ValueError, ModuleNotFoundError):
        return False


def verify_engine(engine, timeout=75):
    """Import in a disposable subprocess so broken AI packages cannot freeze Qt."""
    if engine != 'sherpa_onnx':
        raise ValueError('Engine không hỗ trợ; hãy chọn Sherpa-ONNX.')
    python = speaker_python(engine)
    if getattr(sys, 'frozen', False):
        with tempfile.TemporaryDirectory(prefix='vnvoice-speaker-probe-') as tmp:
            request = Path(tmp)/'request.json'
            request.write_text(json.dumps({'engine': engine}), encoding='utf-8')
            _run_guarded(worker_command('speaker_probe', request), timeout=timeout, stage=f'Kiểm tra {engine}')
        return True
    flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    code = 'import sherpa_onnx'
    try:
        result = subprocess.run([python, '-c', code], capture_output=True,
                                text=True, encoding='utf-8', errors='replace',
                                timeout=timeout, creationflags=flags)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f'Không thể kiểm tra {engine}: {exc}') from exc
    if result.returncode:
        tail = (result.stderr or result.stdout).strip()[-1600:]
        raise RuntimeError(f'{engine} đã được tìm thấy nhưng không import được.\n{tail}')
    return True


def _run_guarded(command, *, env=None, timeout=1800, cancel=None, progress=None,
                 stage='Đang xử lý', log_path=None):
    """Poll child without blocking Qt; terminate its process tree on cancellation.

    Intended to run inside TaskWorker/QThread, NEVER in GUI thread.
    """
    import subprocess
    import time
    import os
    from pathlib import Path
    flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    startup = None
    log_path = Path(log_path) if log_path else None
    with (log_path.open('w+b') if log_path else tempfile.TemporaryFile()) as log, managed_popen(
            command, stdout=log, stderr=subprocess.STDOUT, env=env, creationflags=flags) as process:
        started = time.monotonic()
        try:
            while process.poll() is None:
                if cancel is not None and cancel.is_set():
                    raise InterruptedError(f'Đã hủy: {stage}')
                if time.monotonic() - started > timeout:
                    raise TimeoutError(f'{stage} vượt thời gian {timeout}s')
                time.sleep(0.2)
            if process.returncode:
                log.flush()
                log.seek(0)
                details = log.read()[-2400:].decode('utf-8', errors='replace')
                raise RuntimeError(f'{stage} thất bại (mã {process.returncode}): {details}')
        except BaseException:
            if process.poll() is None:
                if os.name == 'nt':
                    subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'],
                                   capture_output=True, creationflags=flags, timeout=15)
                else:
                    process.terminate()
                try: process.wait(timeout=5)
                except subprocess.TimeoutExpired: process.kill(); process.wait(timeout=5)
            raise


from .resource_runtime import coordinated_speaker, activate_speaker_handoff

@coordinated_speaker
def _diarize_once(video_path, hf_token='', num_speakers=0, model_path='',
                  backend='sherpa_onnx', cues=None, timeout=1800, cancel=None, progress=None, *, split_clusters=None, pcm_checkpoint_dir=None):
    """Manual diarization with cancellable FFmpeg and isolated CPU model process."""
    if backend != 'sherpa_onnx':
        raise ValueError('Engine không hỗ trợ; hãy chọn Sherpa-ONNX.')
    video = Path(video_path).resolve()
    if not video.is_file(): raise FileNotFoundError(str(video))
    if not 0 <= int(num_speakers) <= 12: raise ValueError('Số người nói phải từ 0 đến 12')
    if not cues: raise ValueError('Cần phụ đề có timecode trước khi phân vai.')
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Đã hủy trước khi bắt đầu phân vai')
    if not engine_ready(backend):
        raise RuntimeError(f'Không tìm thấy {backend}. Xem docs/SHERPA.md')
    if backend == "sherpa_onnx":
        from .sherpa_models import require_models
        sherpa_root = require_models()
    regions = []
    for c in cues:
        a, b = (c.start_ms, c.end_ms) if hasattr(c, 'start_ms') else c[:2]
        if int(b) > int(a) >= 0:
            regions.append([int(a), int(b)])
    if not regions: raise ValueError('Không có khoảng thoại hợp lệ.')
    def report(done, total, label):
        if progress: progress(done, total, label)
    from .media_integrity import source_signature, source_unchanged
    signature = source_signature(video)
    with tempfile.TemporaryDirectory(prefix='vnvoice_speakers_') as tmp:
        work = Path(tmp)
        wav = work / 'speech.wav'
        from .speech_preprocessing import speech_filter_args
        filter_args = speech_filter_args(preserve_timeline=True)
        from .resource_runtime import cpu_budget
        threads = cpu_budget(4)
        cmd = [require_executable('ffmpeg'), '-nostdin', '-hide_banner', '-loglevel', 'error', '-threads', str(min(2, threads)), '-filter_threads', '1',
               '-y', '-i', str(video), '-map', '0:a:0', '-vn', *filter_args, '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', str(wav)]
        report(0, 100, 'Đang chuẩn bị audio')
        from .acoustic_runtime import prepare_speaker_wav
        shared = backend == 'sherpa_onnx' and filter_args == ['-af', 'aresample=16000:async=1:first_pts=0'] and prepare_speaker_wav(video, wav, pcm_checkpoint_dir, ffmpeg=cmd[0], cancel=cancel)
        if not shared:
            _run_guarded(cmd, timeout=900, cancel=cancel, stage='FFmpeg', log_path=work/'ffmpeg.log')
        if not wav.is_file(): raise RuntimeError('FFmpeg không tạo được audio.')
        if not source_unchanged(video,signature): raise RuntimeError('Nguồn đã thay đổi trong khi phân vai')
        ident = None
        if backend == 'sherpa_onnx':
            from . import speaker_result_cache as result_cache
            cache_root = Path(os.environ.get('VNVOICE_SPEAKER_CACHE', str(_root() / 'data' / 'speaker_cache'))) / 'results'
            ident = result_cache.identity(wav,sherpa_root,num_speakers,cancel,split_clusters=split_clusters) if os.environ.get("VNVOICE_DISABLE_SPEAKER_CACHE") != "1" else None
            rows = result_cache.load(cache_root,ident,num_speakers,cancel)
            if rows is not None:
                if not source_unchanged(video,signature): raise RuntimeError('Nguồn đã thay đổi')
                report(99,100,'Tái sử dụng kết quả phân vai Sherpa')
                return [SpeakerTurn(*row) for row in rows]
            activate_speaker_handoff(cancel)
            verify_engine(backend)
        report(5, 100, 'Đang khởi động engine')
        request = work/'request.json'; output = work/'result.json'; status = work/'progress.json'
        from .speaker_embedding_cache import refinement_cache_root
        refinement_root = refinement_cache_root()
        from .process_admission import worker_ticket
        request.write_text(json.dumps({'admission':worker_ticket(), 'wav':str(wav), 'regions':regions,
            'engine':backend, 'cpu_threads':threads, 'num_speakers':int(num_speakers), 'output':str(output),
            'progress':str(status), 'model_dir':str(sherpa_root),
            'refinement_cache_dir':str(refinement_root)}), encoding='utf-8')
        child = worker_command('speaker', request)
        from .resource_runtime import worker_environment
        env = worker_environment(threads)
        if split_clusters is not None:
            env['VNVOICE_EXPERIMENTAL_SPEAKER_SPLIT'] = '1' if split_clusters and not num_speakers else '0'
        from .config import DATA_DIR
        env['VNVOICE_DATA_DIR'] = str(DATA_DIR.resolve())
        # The isolated interpreter must still locate VNVoice source without installation.
        src = str(_root() / 'src')
        env['PYTHONPATH'] = src + os.pathsep + env.get('PYTHONPATH', '')
        # Monitor progress in a separate lightweight thread, never from the GUI.
        stopped = threading.Event()
        def monitor():
            last = None
            last_emitted = 0.0
            started_at = time.monotonic()
            while not stopped.wait(0.5):
                try:
                    state = json.loads(status.read_text(encoding='utf-8'))
                    key = (state.get('done'), state.get('total'), state.get('stage'))
                    now = time.monotonic()
                    # Refresh elapsed time without fabricating progress.
                    if key != last or now - last_emitted >= 5:
                        elapsed = int(now - started_at)
                        label = f"{state.get('stage', 'Đang phân vai')} · {elapsed//60:02d}:{elapsed%60:02d} đã chạy"
                        report(5 + round(90*int(state.get('done',0))/max(1,int(state.get('total',1)))),
                               100, label)
                        last = key
                        last_emitted = now
                except (OSError, ValueError, TypeError): pass
        watcher = threading.Thread(target=monitor, daemon=True)
        watcher.start()
        try:
            _run_guarded(child, env=env, timeout=timeout, cancel=cancel,
                         stage=f'Phân vai {backend}', log_path=work/'engine.log')
        finally:
            stopped.set(); watcher.join(timeout=2)
        if not output.is_file(): raise RuntimeError('Engine chưa ghi kết quả phân vai.')
        data = json.loads(output.read_text(encoding='utf-8'))
        turns = [SpeakerTurn(int(t[0]),int(t[1]),str(t[2]), float(t[3]) if len(t)>3 and t[3] is not None else None) for t in data['turns']]
        if len({t.speaker for t in turns}) > 12 and not (backend == 'sherpa_onnx' and int(num_speakers) == 0):
            raise RuntimeError('Số nhãn vượt 12, từ chối kết quả bất thường.')
        if not source_unchanged(video,signature): raise RuntimeError('Nguồn đã thay đổi trong khi phân vai')
        if ident is not None and ident == result_cache.identity(wav,sherpa_root,num_speakers,cancel,split_clusters=split_clusters):
            result_cache.save(cache_root,ident,num_speakers,data['turns'],cancel)
        report(99, 100, 'Đã nhận kết quả, đang cập nhật giao diện')
        return turns


@coordinated_speaker
def diarize_video(video_path, hf_token='', num_speakers=0, model_path='',
                  backend='sherpa_onnx', cues=None, timeout=1800, cancel=None, progress=None, *, split_clusters=None, pcm_checkpoint_dir=None):
    args = (video_path, hf_token, num_speakers, model_path)
    kwargs = dict(cues=cues, timeout=timeout, cancel=cancel, progress=progress)
    if pcm_checkpoint_dir is not None:
        kwargs['pcm_checkpoint_dir'] = pcm_checkpoint_dir
    if split_clusters is not None:
        kwargs['split_clusters'] = bool(split_clusters)
    if backend != 'sherpa_onnx':
        raise ValueError('Engine không hỗ trợ; hãy chọn Sherpa-ONNX.')
    return _diarize_once(*args, backend=backend, **kwargs)
