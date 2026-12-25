"""Opt-in offline audio mix and atomic video publication."""
import os
import subprocess
import wave
from .runtime_diagnostics import require_executable
import tempfile
from pathlib import Path
from .audio_mixer import mix_audio
from .media_integrity import source_signature, source_unchanged
from .video_tools import render_video, probe_media_duration_ms
from .task_runtime import TaskCancelled


def mix_video_audio(video, output, *, narration, music=None, music_gain=.15,
                    original_volume=1., narration_volume=1., duck=True,
                    normalize=True, fade_in=0., fade_out=0., stop_event=None,
                    progress=None, preview_seconds=None):
    """Shared mastering path for audition and export, limited before loudness analysis."""
    if not narration: raise ValueError('Cần track thuyết minh.')
    if any(Path(p).resolve() == Path(output).resolve() for p in (video,narration,music) if p):
        raise ValueError('Không ghi đè nguồn.')
    def check():
        if stop_event is not None and stop_event.is_set():
            raise TaskCancelled('Đã hủy bản trộn.')
    check()
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix='.video-audio-') as folder:
        probe = subprocess.run([require_executable('ffprobe'), '-v','error','-select_streams','a:0','-show_entries','stream=index','-of','csv=p=0',str(video)],capture_output=True,text=True,timeout=15,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),check=True)
        duration_ms = probe_media_duration_ms(str(video))
        if preview_seconds is not None: duration_ms=min(duration_ms,round(preview_seconds*1000))
        original = video
        if not probe.stdout.strip():
            original = Path(folder)/'silence.wav'
            frames = round(duration_ms*16)
            if frames <= 0: raise ValueError('Video không có thời lượng hợp lệ.')
            with wave.open(str(original),'wb') as w:
                w.setparams((1,2,16000,0,'NONE','not compressed'))
                while frames:
                    check()
                    n = min(frames,16000)
                    w.writeframesraw(bytes(n*2)); frames -= n
        mix_audio(original, narration, target, music=music, music_gain=music_gain,
                  original_gain=original_volume, narration_gain=narration_volume,
                  duck=duck, normalize=normalize, fade_in=fade_in, fade_out=fade_out,
                  cancel=stop_event, progress=progress, limit_duration=duration_ms/1000)
    return str(target)


def verify_mixed_tracks(path, tolerance_ms=250):
    """Check individual audio and video streams before publishing a staged MP4."""
    import json
    import math
    raw=subprocess.run([require_executable('ffprobe'),'-v','error','-show_entries',
        'stream=codec_type,start_time,duration','-of','json',str(path)],
        capture_output=True, timeout=30, check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    streams=json.loads(raw.stdout)['streams']
    bounds=[]
    for kind in ('video','audio'):
        tracks=[s for s in streams if s.get('codec_type')==kind]
        if len(tracks)!=1:
            raise RuntimeError('Cần đúng một track hình và một track âm thanh sau phối.')
        start=float(tracks[0]['start_time'])
        duration=float(tracks[0]['duration'])
        if not math.isfinite(start) or not math.isfinite(duration) or duration<=0:
            raise RuntimeError('Thời gian track không hợp lệ.')
        bounds.append((start,start+duration))
    drift=max(abs(x-y) for x,y in zip(*bounds))*1000
    if drift>tolerance_ms+1e-6:
        raise RuntimeError(f'Biên track âm thanh lệch hình {drift:.0f} ms. Giữ tệp xuất cũ.')
    return drift


def _make_still_video(image, output, duration, *, stop_event=None):
    """Create a bounded-memory 720p H.264 visual track from one still image."""
    if duration <= 0 or duration > 24 * 60 * 60:
        raise ValueError('Thời lượng ảnh tĩnh không hợp lệ (tối đa 24 giờ).')
    image = Path(image)
    if not image.is_file():
        raise FileNotFoundError(str(image))
    check = lambda: (_ for _ in ()).throw(TaskCancelled('Đã hủy tạo video từ ảnh tĩnh.')) if stop_event is not None and stop_event.is_set() else None
    check()
    import time
    cmd = [require_executable('ffmpeg'), '-hide_banner', '-nostdin', '-nostats', '-y',
           '-loop', '1', '-framerate', '25', '-i', str(image), '-t', f'{duration:.3f}',
           '-vf', 'scale=1280:720:force_original_aspect_ratio=decrease:flags=bilinear,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p',
           '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22',
           '-threads', '2', '-movflags', '+faststart', str(output)]
    with tempfile.TemporaryFile() as err_file:
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=err_file,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        try:
            while proc.poll() is None:
                check()
                time.sleep(.15)
        except BaseException:
            if proc.poll() is None:
                proc.terminate()
                try: proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill(); proc.wait()
            raise
        if proc.returncode:
            err_file.seek(0, 2)
            size = err_file.tell()
            err_file.seek(max(0, size - 4096))
            stderr = err_file.read().decode('utf-8', errors='replace')
            raise RuntimeError('Không thể tạo video từ ảnh tĩnh: ' + stderr[-1200:])
    check()
    return str(output)


def _media_duration(path):
    raw = subprocess.run([require_executable('ffprobe'), '-v', 'error', '-show_entries',
        'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', str(path)],
        capture_output=True, text=True, timeout=20, check=True,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    value = float(raw.stdout.strip())
    if not 0 < value <= 24 * 60 * 60:
        raise ValueError('Không xác định được thời lượng track âm thanh.')
    return value


def _load_slideshow_manifest(manifest_path, narration_duration):
    """Backward-compatible wrapper around slideshow_engine.load_slideshow_manifest."""
    from .slideshow_engine import load_slideshow_manifest
    entries, transition, _style = load_slideshow_manifest(manifest_path, narration_duration)
    return entries, transition


def _make_slideshow_video(manifest, output, narration_duration, *, stop_event=None):
    """Render a low-memory 720p slideshow using the shared slideshow engine."""
    from .slideshow_engine import render_slideshow_video
    path, _mode = render_slideshow_video(
        manifest, output, narration_duration,
        width=1280, height=720, fps=25, fit='contain',
        transition_style='auto', preset='veryfast', crf=22, threads=2,
        stop_event=stop_event,
    )
    return path


def render_mixed_video(video, output, *, narration, music=None, music_gain=.15, still_image=None,
                       original_volume=1., narration_volume=1., duck=True,
                       normalize=True, fade_in=0., fade_out=0., stop_event=None,
                       progress=None, **options):
    target = Path(output)
    if not narration:
        raise ValueError('Cần track thuyết minh.')
    if still_image is None and not video:
        raise ValueError('Cần video gốc hoặc ảnh tĩnh.')
    if still_image is not None and not Path(still_image).is_file():
        raise FileNotFoundError(still_image)
    slideshow_entries = None
    slideshow_transition = 0.0
    if still_image is not None and Path(still_image).suffix.lower() == '.json':
        slideshow_entries, slideshow_transition = _load_slideshow_manifest(still_image, _media_duration(narration))
    if any(Path(p).resolve() == target.resolve() for p in (video, narration, music, still_image, options.get('subtitle_ass')) if p):
        raise ValueError('Không ghi đè nguồn.')
    def check():
        if stop_event is not None and stop_event.is_set():
            raise TaskCancelled('Đã hủy xuất video.')
    def report(base, weight):
        def update(done, total, stage):
            if progress and total > 0:
                progress(base + min(weight-1, max(0, int(weight*done/total))), 100, stage)
        return update
    check()
    source_paths = [path for path in (video, narration, music, still_image, options.get('subtitle_ass')) if path]
    if slideshow_entries:
        source_paths.extend(str(image) for image, _duration in slideshow_entries)
    source_files = tuple((path, source_signature(path)) for path in dict.fromkeys(source_paths))
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix='.video-mix-') as folder:
        mix = Path(folder)/'mix.wav'
        staged = Path(folder)/'video.mp4'
        visual_source = video
        if slideshow_entries:
            visual_source = _make_slideshow_video(still_image, Path(folder)/'slideshow.mp4',
                                                  _media_duration(narration), stop_event=stop_event)
        elif still_image is not None:
            visual_source = _make_still_video(still_image, Path(folder)/'still.mp4',
                                              _media_duration(narration), stop_event=stop_event)
        mix_video_audio(visual_source, mix, narration=narration, music=music, music_gain=music_gain,
                        original_volume=original_volume, narration_volume=narration_volume,
                        duck=duck, normalize=normalize, fade_in=fade_in, fade_out=fade_out,
                        stop_event=stop_event, progress=report(0,40), **({"preview_seconds":options["preview_seconds"]} if options.get("preview_seconds") is not None else {}))
        check()
        render_video(visual_source, str(staged), narration=str(mix), audio_mode='replace',
                     original_volume=1., narration_volume=1., stop_event=stop_event,
                     progress=report(40,60), limit_to_video=True, **options)
        check()
        # Fail on stale input before spending work probing a staged render.
        # Retain the later recheck to catch edits during verification.
        if any(not source_unchanged(path, signature) for path, signature in source_files):
            raise RuntimeError('Nguồn đã thay đổi trong lúc phối âm hoặc xuất video; giữ file đầu ra cũ.')
        expected_duration = (probe_media_duration_ms(visual_source) if still_image is not None else probe_media_duration_ms(video))
        if abs(probe_media_duration_ms(str(staged))-min(expected_duration, round(options["preview_seconds"]*1000) if options.get("preview_seconds") is not None else float("inf"))) > 250:
            raise RuntimeError('Thời lượng video đầu ra sai lệch quá 250 ms.')
        verify_mixed_tracks(staged)
        check()
        if any(not source_unchanged(path, signature) for path, signature in source_files):
            raise RuntimeError('Nguồn đã thay đổi trong lúc phối âm hoặc xuất video; giữ file đầu ra cũ.')
        os.replace(staged, target)
    if progress: progress(100,100,str(target))
    return str(target)


def render_mixed_preview(video, output, *, cues=(), subtitle_style=None, **options):
    """Render a snapshot of the edited subtitles and mix without publishing sidecars."""
    from .video_tools import write_ass
    if not cues:
        return render_mixed_video(video, output, **options)
    with tempfile.TemporaryDirectory(prefix='vnvoice-preview-ass-') as folder:
        ass = write_ass(list(cues), Path(folder)/'preview.ass', **(dict(subtitle_style or {}) | ({'portrait': True} if options.get('output_frame') else {})))
        return render_mixed_video(video, output, subtitle_ass=str(ass),
                                  burn_subtitles=True, **options)
