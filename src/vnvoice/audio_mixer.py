"""Offline, bounded FFmpeg post-production mixer. Outputs are published atomically."""
from pathlib import Path
import math
import json
import re
import os
import subprocess
import tempfile
import time
import wave
from .task_runtime import TaskCancelled
from .runtime_diagnostics import require_executable
from .resource_runtime import cpu_budget
from .media_integrity import source_signature, source_unchanged
from .media_decode_diagnostics import inspect_log, reject_incomplete_source


def _latest_progress_us(path):
    """Read only the tail of FFmpeg progress; ignore incomplete records."""
    with path.open("rb") as stream:
        stream.seek(0, os.SEEK_END)
        size = stream.tell()
        stream.seek(max(0, size - 8192))
        data = stream.read(8192)
    lines = data.split(b"\n")
    if size > 8192:
        lines = lines[1:]
    for line in reversed(lines[:-1]):
        if line.startswith(b"out_time_us="):
            try: return int(line.split(b"=", 1)[1])
            except ValueError: continue
    return None



def mix_audio(original, narration, output, *, music=None, original_gain=0.35,
              narration_gain=1.0, music_gain=0.15, duck=True, normalize=True,
              fade_in=0.0, fade_out=0.0, cancel=None, progress=None,
              limit_duration=None):
    sources = [Path(original), Path(narration)] + ([Path(music)] if music else [])
    target = Path(output)
    if target.suffix.lower() != '.wav':
        raise ValueError('Mixer chỉ xuất WAV.')
    for source in sources:
        if not source.is_file():
            raise FileNotFoundError(str(source))
        if source.resolve() == target.resolve() or (target.exists() and source.samefile(target)):
            raise ValueError('Không ghi đè âm thanh nguồn.')
    stamps = [source_signature(source) for source in sources]
    def publish(staged):
        check_cancel()
        if not all(source_unchanged(source, stamp) for source, stamp in zip(sources, stamps)):
            raise RuntimeError("Nguồn âm thanh đã thay đổi; giữ nguyên file đích.")
        os.replace(staged, target)
    gains = [float(original_gain), float(narration_gain), float(music_gain)]
    if any(not math.isfinite(g) or not 0 <= g <= 2 for g in gains):
        raise ValueError('Âm lượng phải từ 0 đến 200%.')
    fades = [float(fade_in), float(fade_out)]
    if any(not math.isfinite(f) or not 0 <= f <= 30 for f in fades):
        raise ValueError('Fade phải từ 0 đến 30 giây.')
    def check_cancel():
        if cancel is not None and cancel.is_set():
            raise TaskCancelled('Đã hủy Audio Mixer.')
    check_cancel()
    threads = str(cpu_budget(2))
    durations = []
    duration_by_source = {}
    for source, stamp in zip(sources, stamps):
        check_cancel()
        if stamp in duration_by_source:
            durations.append(duration_by_source[stamp])
            continue
        try:
            with wave.open(str(source), 'rb') as w:
                frames = w.getnframes()
                duration = frames / w.getframerate()
                if frames > 0:
                    w.setpos(frames - 1)
                    if len(w.readframes(1)) != w.getsampwidth() * w.getnchannels():
                        raise RuntimeError('WAV nguồn bị cắt cụt.')
        except (wave.Error, EOFError):
            result = subprocess.run([require_executable('ffprobe'), '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=index:format=duration', '-of', 'json', str(source)], capture_output=True, text=True, timeout=15, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            try:
                data = json.loads(result.stdout)
                reject_incomplete_source(result.stderr or '')
                if result.returncode or not data.get('streams'):
                    raise ValueError('no audio stream')
                duration = float(data['format']['duration'])
            except (ValueError, KeyError, TypeError):
                raise RuntimeError('Không tìm thấy audio hoặc không đọc được thời lượng: ' + str(source)) from None
        if not math.isfinite(duration) or duration <= 0:
            raise RuntimeError('Thời lượng âm thanh không hợp lệ.')
        duration_by_source[stamp] = duration
        durations.append(duration)
    duration = max(durations) if limit_duration is None else float(limit_duration)
    if not math.isfinite(duration) or not 0 < duration < 12 * 3600:
        raise ValueError("Thời lượng trộn không hợp lệ.")
    check_cancel()
    filters = [f'[{i}:a:0]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={gains[i]:.6f},apad=whole_dur={duration:.6f},atrim=duration={duration:.6f}[a{i}]' for i in range(len(sources))]
    background = '[a0]'
    if music:
        filters.append('[a0][a2]amix=inputs=2:duration=longest:normalize=0[bg]')
        background = '[bg]'
    if duck:
        filters += ['[a1]asplit=2[voice][key]', f'{background}[key]sidechaincompress=threshold=0.025:ratio=6:attack=20:release=300[ducked]']
        voice = '[voice]'
    else:
        voice = '[a1]'
    # Pad the sidechain so shorter narration does not truncate the background.
    if duck:
        filters[-1] = filters[-1].replace('[key]sidechaincompress', '[side]sidechaincompress')
        filters.insert(-1, f'[key]apad=whole_dur={duration:.6f},atrim=duration={duration:.6f}[side]')
        filters.insert(-1, f'{background}apad=whole_dur={duration:.6f}[bgpad]')
        filters[-1] = filters[-1].replace(background, '[bgpad]', 1)
        background = '[ducked]'
    limiter = 'alimiter=limit=0.84:level=0:latency=1'
    post = ''
    fi, fo = (min(f, duration/2) for f in fades)
    fade = (f',afade=t=in:st=0:d={fi:.6f}' if fi else '') + (f',afade=t=out:st={duration-fo:.6f}:d={fo:.6f}' if fo else '')
    filters.append(f'{background}{voice}amix=inputs=2:duration=longest:normalize=0{post}{fade}[out]')
    if not normalize:
        filters[-1] = filters[-1].replace('[out]', ',' + limiter + '[out]')
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix='.mix-') as tmp:
        staged = Path(tmp) / 'mix.wav'
        cmd = [require_executable('ffmpeg'), '-nostdin', '-hide_banner', '-v', 'error', '-y', '-filter_complex_threads', threads]
        for source in sources:
            cmd += ['-i', str(source)]
        cmd += ['-filter_complex', ';'.join(filters), '-map', '[out]', '-ar', '48000', '-ac', '2', '-c:a', 'pcm_f32le' if normalize else 'pcm_s16le', str(staged)]
        progress_file = Path(tmp) / 'progress.txt'
        cmd[1:1] = ['-progress', str(progress_file), '-nostats']
        start = time.monotonic()
        last = -1
        with open(Path(tmp) / 'stderr.txt', 'w+b') as errors:
            check_cancel()
            process = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=errors, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            try:
                while process.poll() is None:
                    check_cancel()
                    if time.monotonic() - start > 3600:
                        raise TimeoutError('Audio Mixer quá thời gian xử lý.')
                    if progress and progress_file.exists():
                        elapsed_us = _latest_progress_us(progress_file)
                        if elapsed_us is not None:
                            pct = min(99, max(0, int(elapsed_us/10000/duration)))
                            if pct > last:
                                progress(pct*40//100 if normalize else pct, 100, 'Audio Mixer'); last = pct
                    time.sleep(.05)
                check_cancel()
            finally:
                if process.poll() is None:
                    process.terminate()
                    try: process.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        process.kill(); process.wait()
            detail = inspect_log(errors, check_cancel)
            reject_incomplete_source(detail)
        if process.returncode or not staged.is_file() or staged.stat().st_size <= 44:
            raise RuntimeError('Mixer FFmpeg: ' + detail[-2000:])
        check_cancel()
        if not normalize:
            # Single pass with the same final limiter; no intermediate float WAV.
            with wave.open(str(staged), 'rb') as result:
                if result.getnframes() <= 0 or abs(result.getnframes()/result.getframerate()-duration) > .05:
                    raise RuntimeError('Thời lượng bản trộn sai lệch quá 50 ms.')
            check_cancel()
            publish(staged)
            if progress: progress(100,100,'Audio Mixer')
            return str(target)
        final = Path(tmp) / 'final.wav'
        def run_pass(args, stage):
            check_cancel()
            if progress: progress(stage, 100, 'Audio Mixer')
            log = Path(tmp) / 'pass.log'
            with log.open('wb') as err:
                proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=err, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                try:
                    deadline = time.monotonic() + 3600
                    while proc.poll() is None:
                        check_cancel()
                        if time.monotonic() > deadline: raise TimeoutError('Mixer timeout')
                        time.sleep(.05)
                    check_cancel()
                finally:
                    if proc.poll() is None:
                        proc.terminate()
                        try: proc.wait(timeout=3)
                        except subprocess.TimeoutExpired: proc.kill(); proc.wait()
            with log.open('rb') as stream:
                detail = inspect_log(stream, check_cancel)
            reject_incomplete_source(detail)
            if proc.returncode: raise RuntimeError('Mixer FFmpeg: ' + detail[-2000:])
            return detail
        base = [require_executable('ffmpeg'), '-nostdin', '-hide_banner', '-y', '-threads', threads, '-filter_threads', threads, '-i', str(staged)]
        limiter = 'alimiter=limit=0.84:level=0:latency=1'
        af = limiter
        if normalize:
            stats = run_pass(base + ['-af', 'loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], 45)
            matches = re.findall(r'\{[^{}]+\}', stats, re.S)
            if not matches: raise RuntimeError('Không đọc được thống kê LUFS.')
            data = json.loads(matches[-1])
            keys = {'input_i':'measured_I','input_tp':'measured_TP','input_lra':'measured_LRA','input_thresh':'measured_thresh','target_offset':'offset'}
            if all(math.isfinite(float(data[k])) for k in keys):
                af = 'loudnorm=I=-16:TP=-1.5:LRA=11:linear=true:' + ':'.join(f'{v}={float(data[k])}' for k,v in keys.items()) + ',' + limiter
            elif progress: progress(65,100,'Âm thanh im lặng hoặc dưới ngưỡng đo LUFS; bỏ chuẩn hóa')
        run_pass(base + ['-af', af, '-ar','48000','-ac','2','-c:a','pcm_s16le',str(final)], 75)
        with wave.open(str(final), 'rb') as result:
            if result.getnframes() <= 0: raise RuntimeError('Mixer xuất âm thanh rỗng.')
            if abs(result.getnframes()/result.getframerate()-duration) > .05:
                raise RuntimeError('Thời lượng bản trộn sai lệch quá 50 ms.')
        check_cancel()
        publish(final)
    if progress: progress(100,100,'Audio Mixer')
    return str(target)
