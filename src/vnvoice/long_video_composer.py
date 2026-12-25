"""Offline narration video composer: encode one visual cycle, then repeat packets."""
import json
import hashlib
import math
import re
import os
import subprocess
import shutil
import tempfile
import time
import wave
import struct
from pathlib import Path
from dataclasses import dataclass, replace, asdict
from .runtime_diagnostics import require_executable
from .resource_runtime import cpu_budget
from .media_decode_diagnostics import inspect_log, reject_incomplete_source
from .export_names import available_path
from .output_frame import FRAME_FITS
from . import composer_cycle_cache as cycle_cache
from .composer_cache_manager import cache_lock
from . import composer_resources as resources
from .slideshow_engine import (
    KEN_BURNS_MODES,
    TRANSITION_STYLES,
    export_youtube_pack,
    is_image_source,
    is_slideshow_manifest,
    is_still_or_slideshow,
    load_slideshow_manifest,
    probe_image_dimensions,
    render_slideshow_video,
    render_still_image_video,
    rescale_slideshow_entries,
    suggest_smart_fit,
)
import logging
from .audio_waveform import (
    WAVEFORM_COLORS,
    WAVEFORM_ORIENTATIONS,
    WAVEFORM_POSITIONS,
    WAVEFORM_STYLES,
    build_waveform_filter_chain,
    normalize_hex_color,
)
from .hw_encoder import resolve_video_encoder_args
from .smart_runtime import ResumeLedger

_logger = logging.getLogger(__name__)
logger = _logger


@dataclass(frozen=True)
class ComposeOptions:
    width: int = 1280
    height: int = 720
    fps: int = 24
    codec: str = 'h264'
    crf: int = 25
    preset: str = 'medium'
    audio_kbps: int = 96
    mono: bool = True
    volume: float = 1.0
    fit: str = 'contain'
    loop: bool = True
    smart_compression: bool = False
    adaptive_fps: bool = False
    target_mb: int = 0
    music_path: str = ""
    music_volume: float = 0.15
    music_duck: bool = True
    music_fade: float = 1.0
    normalize_chapters: bool = False
    loudness_target: int = -19
    duck_ratio: int = 8
    music_crossfade: float = 0.0
    slideshow_transition: str = 'auto'
    ken_burns: str = 'off'
    progress_bar: bool = False
    export_youtube_pack: bool = False
    smart_fit_aspect: bool = False
    auto_fit_audio: bool = True
    waveform_style: str = 'off'
    waveform_color: str = 'emerald'
    waveform_position: str = 'bottom'
    waveform_orientation: str = 'horizontal'
    waveform_size: int = 100
    waveform_length: int = 84
    waveform_opacity: int = 95
    waveform_custom_hex: str = ''
    waveform_pos_x: int = -1
    waveform_pos_y: int = -1
    hw_accel: bool = False

    def validate(self):
        if (type(self.normalize_chapters) is not bool or type(self.loudness_target) is not int
                or not -24 <= self.loudness_target <= -16 or type(self.duck_ratio) is not int
                or not 1 <= self.duck_ratio <= 12):
            raise ValueError("Thiết lập cân bằng âm lượng không hợp lệ")
        if (not isinstance(self.music_path,str) or not isinstance(self.music_duck,bool)
                or not math.isfinite(self.music_volume) or not 0 <= self.music_volume <= 1
                or not math.isfinite(self.music_crossfade) or not 0 <= self.music_crossfade <= 5
                or not math.isfinite(self.music_fade) or not 0 <= self.music_fade <= 10):
            raise ValueError('Thiết lập nhạc nền không hợp lệ')
        if type(self.target_mb) is not int or not 0 <= self.target_mb <= 1000000:
            raise ValueError("Dung lượng mục tiêu không hợp lệ")
        if not isinstance(self.adaptive_fps, bool):
            raise ValueError('Tùy chọn FPS tự động không hợp lệ')
        if (self.width, self.height) not in ((854,480),(1280,720),(1920,1080),(720,1280),(1080,1920),(640,360)):
            raise ValueError('Kích thước video không hỗ trợ')
        if self.ken_burns not in KEN_BURNS_MODES:
            raise ValueError('Chế độ Ken Burns không hợp lệ')
        if type(self.progress_bar) is not bool or type(self.export_youtube_pack) is not bool or type(self.smart_fit_aspect) is not bool or type(self.auto_fit_audio) is not bool:
            raise ValueError('Tùy chọn smart composer không hợp lệ')
        if self.waveform_style not in WAVEFORM_STYLES or self.waveform_color not in WAVEFORM_COLORS or self.waveform_position not in WAVEFORM_POSITIONS:
            raise ValueError('Tùy chọn hiệu ứng sóng âm không hợp lệ')
        if (self.waveform_orientation not in WAVEFORM_ORIENTATIONS
                or type(self.waveform_size) is not int or not 40 <= self.waveform_size <= 200
                or type(self.waveform_length) is not int or not 25 <= self.waveform_length <= 100
                or type(self.waveform_opacity) is not int or not 30 <= self.waveform_opacity <= 100):
            raise ValueError('Thông số kích thước/hướng sóng âm không hợp lệ')
        if ((self.waveform_custom_hex and not normalize_hex_color(self.waveform_custom_hex))
                or type(self.waveform_pos_x) is not int or not -1 <= self.waveform_pos_x <= 100
                or type(self.waveform_pos_y) is not int or not -1 <= self.waveform_pos_y <= 100):
            raise ValueError('Màu hex hoặc tọa độ tự do sóng âm không hợp lệ')
        if type(self.hw_accel) is not bool:
            raise ValueError('Tùy chọn tăng tốc GPU không hợp lệ')
        if self.slideshow_transition not in TRANSITION_STYLES:
            raise ValueError('Kiểu chuyển cảnh slideshow không hợp lệ')
        if self.fps not in (10,15,24,25,30) or self.codec not in ('h264','hevc','auto') or self.preset not in ('fast','medium','slow') or not 18 <= self.crf <= 32:
            raise ValueError('Thiết lập mã hóa không hợp lệ')
        if self.audio_kbps not in (64,80,96,128,160,192) or not math.isfinite(self.volume) or not 0 <= self.volume <= 2 or self.fit not in FRAME_FITS:
            raise ValueError('Thiết lập âm thanh hoặc khung hình không hợp lệ')


def target_budget(target_mb, duration, audio_kbps):
    """Decimal MB, full narration duration; reserve 4% for mux/rate variance."""
    if not target_mb:
        return None
    total = target_mb * 8000 / duration
    video = math.floor(total * .96 - audio_kbps)
    return {'target_mb':target_mb, 'video_kbps':max(0,video),
            'audio_mb':duration*audio_kbps/8000, 'feasible':video>=32}


def _check(cancel):
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Đã hủy ghép video')


def _probe(path, cancel=None):
    _check(cancel)
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        p = subprocess.Popen([require_executable('ffprobe'),'-v','error','-show_streams','-show_format','-of','json',str(path)],stdout=out,stderr=err,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            deadline = time.monotonic()+45
            while p.poll() is None:
                _check(cancel)
                if time.monotonic() > deadline: raise RuntimeError('Đọc thông tin media quá thời gian')
                time.sleep(.05)
            _check(cancel)
            if p.returncode: raise ValueError('Không đọc được media: '+str(path))
            out.seek(0)
            return json.load(out)
        finally:
            if p.poll() is None: p.kill(); p.wait()


def _stream(info, kind):
    for s in info.get('streams', []):
        if s.get('codec_type') == kind and not s.get('disposition',{}).get('attached_pic'):
            return s
    raise ValueError('Thiếu luồng '+kind)


def _duration(info, kind):
    stream = _stream(info, kind)
    candidates = [stream.get('duration')]
    try:
        num,den = stream['time_base'].split('/')
        candidates.append(float(stream['duration_ts'])*float(num)/float(den))
    except (KeyError,ValueError,TypeError,ZeroDivisionError): logger.debug('Ignored non-fatal error')
    for key,value in stream.get('tags',{}).items():
        if key.upper()=='DURATION':
            try:
                h,m,s = value.split(':'); candidates.append(float(h)*3600+float(m)*60+float(s))
            except (ValueError,TypeError): logger.debug('Ignored non-fatal error')
    candidates.append(info.get('format',{}).get('duration'))
    for raw in candidates:
        try:
            n = float(raw)
            if math.isfinite(n) and n > 0: return n
        except (TypeError,ValueError): logger.debug('Ignored non-fatal error')
    raise ValueError('Không xác định được thời lượng '+kind)


def _snapshot(paths):
    result = {}
    for path in paths:
        st = path.stat()
        result[path] = (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
    return result


def _verify_snapshot(expected):
    try:
        if _snapshot(expected) == expected: return
    except OSError:
        pass
    raise RuntimeError('Nguồn media đã thay đổi trong khi xử lý; hãy kiểm tra và chạy lại')


def inspect_composition(videos, audio, options=ComposeOptions(), *, cancel=None):
    options.validate()
    if not videos: raise ValueError('Hãy chọn ít nhất một video, ảnh tĩnh hoặc slideshow JSON')
    if len(videos)>100: raise ValueError('Tối đa 100 nguồn hình mỗi tác vụ')
    paths = [Path(p).resolve() for p in videos]
    audio_paths = [Path(p).resolve() for p in ([audio] if isinstance(audio,(str,os.PathLike)) else audio)]
    if not audio_paths or len(audio_paths)>500: raise ValueError('Chọn 1–500 audio lời đọc')
    narration = audio_paths[0]
    if any(not p.is_file() for p in [*paths,*audio_paths]): raise ValueError('Thiếu tệp nguồn')
    music = Path(options.music_path).resolve() if options.music_path else None
    if music and not music.is_file(): raise ValueError('Thiếu tệp nhạc nền')
    probes = {}  # job-local only; final source snapshot remains authoritative
    def details(path, kind):
        _check(cancel)
        if path not in probes:
            probes[path] = _probe(path,cancel)
        info=probes[path]; stream=_stream(info,kind)
        fmt=(f"{stream.get('width','?')}×{stream.get('height','?')} · {stream.get('avg_frame_rate','?')} FPS" if kind=='video' else f"{stream.get('sample_rate','?')} Hz · {stream.get('channels','?')} kênh")
        return {'seconds':_duration(info,kind),'codec':stream.get('codec_name',''),'format':fmt,'size':f'{path.stat().st_size/1e6:.2f} MB'}
    audio_details=[details(p,'audio') for p in audio_paths]
    music_details=details(music,'audio') if music else None
    audio_lengths=[d['seconds'] for d in audio_details]
    duration = sum(audio_lengths)
    visual_kinds = []
    slideshow_assets = []
    slideshow_info = {}
    video_details = []
    single_visual = len(paths) == 1
    all_images = all(is_image_source(p) for p in paths)
    for idx, p in enumerate(paths):
        _check(cancel)
        if is_slideshow_manifest(p):
            visual_kinds.append('slideshow')
            entries, trans_s, trans_style = load_slideshow_manifest(
                p, duration if single_visual else None,
                require_match=(single_visual and not options.auto_fit_audio),
            )
            orig_total = sum(d for _, d in entries)
            rescaled = False
            if single_visual and options.auto_fit_audio and abs(orig_total - duration) > 0.05:
                entries, trans_s = rescale_slideshow_entries(entries, duration, trans_s)
                rescaled = True
            total_s = sum(d for _, d in entries)
            slideshow_assets.extend(img for img, _ in entries)
            slideshow_info[str(p)] = {
                'count': len(entries),
                'duration': total_s,
                'original_duration': orig_total,
                'rescaled': rescaled,
                'transition_seconds': trans_s,
                'transition_style': trans_style,
                'images': [str(img) for img, _ in entries],
            }
            effective_style = options.slideshow_transition if options.slideshow_transition != 'auto' else trans_style
            sync_tag = ' · tự căn theo audio' if rescaled else ''
            video_details.append({
                'seconds': total_s,
                'codec': 'slideshow',
                'format': f'{len(entries)} ảnh · {trans_s:.2f}s ({effective_style}){sync_tag}',
                'size': f'{(p.stat().st_size + sum(img.stat().st_size for img, _ in entries))/1e6:.2f} MB',
            })
        elif is_image_source(p):
            visual_kinds.append('image')
            if single_visual:
                img_seconds = duration
            elif all_images and options.auto_fit_audio:
                img_seconds = audio_lengths[idx] if len(paths) == len(audio_lengths) else (duration / len(paths))
            else:
                img_seconds = max(1.0, min(5.0, duration))
            sync_note = ' · tự khớp chương' if (all_images and options.auto_fit_audio and len(paths) == len(audio_lengths) and not single_visual) else (' · chia đều audio' if (all_images and options.auto_fit_audio and not single_visual) else '')
            video_details.append({
                'seconds': img_seconds,
                'codec': p.suffix.lstrip('.').lower(),
                'format': f'Ảnh tĩnh · {options.width}×{options.height} · {options.fps} FPS{sync_note}',
                'size': f'{p.stat().st_size/1e6:.2f} MB',
            })
        else:
            visual_kinds.append('video')
            video_details.append(details(p,'video'))
    identities = _snapshot(list(dict.fromkeys([*paths,*slideshow_assets,*audio_paths,*([music] if music else [])])))
    lengths=[d['seconds'] for d in video_details]
    _verify_snapshot(identities)
    cycle = sum(lengths)
    return {'video_seconds': lengths, 'cycle_seconds': cycle, 'audio_seconds': duration,
            'cycles': math.ceil(duration/cycle) if cycle > 0 else 1, 'size_audio_mb':duration*options.audio_kbps/8000,
            'pcm_temp_mb':(duration*48000*(2 if options.mono else 4)+len(audio_paths)*128)/1e6 if len(audio_paths)>1 or options.normalize_chapters else 0,
            'target_budget':target_budget(options.target_mb,duration,options.audio_kbps),
            'video_details':video_details, 'audio_details':audio_details, 'video_paths': paths,
            'visual_kinds': visual_kinds, 'slideshow_info': slideshow_info,
            'audio_path': narration, 'audio_paths':audio_paths, 'audio_lengths':audio_lengths,
            'identities':identities,'music_path':music,'music_details':music_details}

def _run(args, work, cancel, update=None):
    _check(cancel)
    progress_path = work/'progress.txt'
    progress_path.unlink(missing_ok=True)
    with tempfile.TemporaryFile() as err:
        # Omit -xerror so recoverable metadata/EXIF warnings do not abort valid exports;
        # inspect_log + reject_incomplete_source + returncode still catch genuine failures.
        p = subprocess.Popen([require_executable('ffmpeg'),'-hide_banner','-nostdin','-v','warning','-y','-progress',str(progress_path),'-nostats',*args],stdout=subprocess.DEVNULL,stderr=err,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        last_space_check = time.monotonic()
        try:
            while p.poll() is None:
                _check(cancel)
                now = time.monotonic()
                if now - last_space_check >= 2.0:
                    resources.require_space(work)
                    last_space_check = now
                if update and progress_path.exists():
                    try:
                        with progress_path.open('rb') as f:
                            f.seek(max(0,progress_path.stat().st_size-8192)); data=f.read().decode('ascii','ignore')
                        values=[x.split('=',1)[1].strip() for x in data.splitlines() if x.startswith('out_time_us=')]
                        for _raw in reversed(values):
                            if _raw and _raw != 'N/A' and _raw.lstrip('-').isdigit():
                                update(max(0,int(_raw))/1e6); break
                    except (OSError,ValueError): logger.debug('Ignored non-fatal error')
                time.sleep(.1)
            _check(cancel)
            log=inspect_log(err,lambda:_check(cancel))
            reject_incomplete_source(log)
            if p.returncode: raise RuntimeError('FFmpeg: '+log[-2500:])
            return log
        finally:
            if p.poll() is None: p.kill(); p.wait()


def _video_args(o, video_kbps=None):
    from .output_frame import frame_filter
    vf=frame_filter(o.width,o.height,o.fit)
    threads=cpu_budget(4)
    enc_args, _chosen = resolve_video_encoder_args(
        o.codec, preset=o.preset, crf=o.crf, fps=o.fps, threads=threads,
        video_kbps=video_kbps, hw_accel=getattr(o, 'hw_accel', False),
        ffmpeg_bin=require_executable('ffmpeg'),
    )
    return ['-vf',f'{vf},fps={o.fps},format=yuv420p',*enc_args]


def _quality_gate(baseline, candidate):
    """Only accept measured savings with a conservative sampled quality floor."""
    bsize, bscore = baseline
    csize, cscore = candidate
    return (bsize > 0 and 0 < csize <= bsize * .95 and
            all(math.isfinite(v) and 0 <= v <= 1 for v in (bscore,cscore)) and
            cscore >= max(.97, bscore-.005))

def _select_compression(base, baseline, candidate):
    return min(32,base+4) if _quality_gate(baseline,candidate) else base


def _ssim(reference, encoded, work, cancel):
    log = _run(['-loglevel','info','-threads','1','-i',str(reference),'-threads','1','-i',str(encoded),
                '-filter_complex_threads','1','-filter_complex','[0:v][1:v]ssim=shortest=1',
                '-an','-f','null','-'],work,cancel)
    match = re.findall(r'All:([0-9.]+)',log)
    return float(match[-1]) if match else float('nan')


def _shared_reference(src,start,span,o,work,cancel,local):
    """Job-local, bounded cache; exact normalization and source identity only."""
    _check(cancel)
    cache=work/'reference-cache'
    key=None
    if cache.is_dir():
        st=Path(src).stat()
        identity=(str(Path(src).resolve()),st.st_size,st.st_mtime_ns,
                  start,span,tuple(_video_args(o)[:2]))
        key=hashlib.sha256(repr(identity).encode()).hexdigest()
        ref=cache/(key+'.mkv')
        meta=cache/(key+'.json')
        if ref.is_file() and meta.is_file():
            try:
                frames=int(meta.read_text())
                if frames>=2 and ref.stat().st_size>0:
                    os.utime(ref,ns=(time.time_ns(),ref.stat().st_mtime_ns))
                    return ref,frames
            except (OSError,ValueError): logger.debug('Ignored non-fatal error')
    _run(['-filter_threads',str(cpu_budget(4)),'-threads',str(cpu_budget(4)),
          '-ss',f'{start:.9f}','-i',str(src),'-map','0:V:0','-an','-sn','-dn',
          '-t',f'{span:.9f}',*_video_args(o)[:2],'-c:v','ffv1','-threads','2',str(local)],work,cancel)
    counts=re.findall(r'^frame=(\d+)\s*$',(work/'progress.txt').read_text(),re.M)
    frames=int(counts[-1]) if counts else 0
    if key is not None and frames>=2 and abs(frames-span*o.fps)<=2:
        cap=256*1024*1024
        size=local.stat().st_size
        if size<=cap:
            entries=sorted(cache.glob('*.mkv'),key=lambda p:p.stat().st_atime_ns)
            used=sum(p.stat().st_size for p in entries)
            for old in entries:
                if used+size<=cap: break
                used-=old.stat().st_size
                old.unlink(); old.with_suffix('.json').unlink(missing_ok=True)
            if shutil.disk_usage(work).free>=64*1024*1024:
                os.replace(local,ref); meta.write_text(str(frames))
                return ref,frames
    return local,frames


def _measure_sample(ref, path, opt, work, cancel, *, cadence=None, frames=None, kbps=None, size_limit=None):
    """Reuse finite measurements or size-only budget checks on an immutable reference.

    Keep the two measurement protocols separate: their filters and SSIM semantics
    differ. Never reuse a duration failure or an interrupted measurement.
    """
    _check(cancel)
    if cadence is not None and size_limit is not None:
        raise ValueError("Size-only shortcut requires ordinary measurement")
    args = (['-filter_threads','2','-threads','2'] if cadence is not None else ['-threads','2'])
    args += ['-i',str(ref),'-map','0:v:0','-an']
    if cadence is not None: args += ['-vf',f'fps={opt.fps}']
    args += _video_args(opt,kbps)[2:]
    cache=work/'reference-cache'
    entry=None
    if ref.parent==cache and ref.is_file():
        st=ref.stat()
        identity=(ref.name,st.st_size,st.st_mtime_ns,tuple(args),cadence,frames)
        entry=cache/('measure-'+hashlib.sha256(repr(identity).encode()).hexdigest()+'.json')
        try:
            data=json.loads(entry.read_text())
            size,score=data['size'],data['score']
            if type(size) is int and size>0 and ((score is None and size_limit is not None and size<=size_limit) or (score is not None and math.isfinite(score) and 0<=score<=1)):
                _check(cancel)
                return size,score
        except (OSError,ValueError,TypeError,KeyError): logger.debug('Ignored non-fatal error')
    _run([*args,str(path)],work,cancel)
    size=path.stat().st_size
    if size_limit is not None and cadence is None and 0<size<=size_limit:
        score=None  # no quality comparison is needed for an unchanged baseline
    elif cadence is not None:
        if abs(_duration(_probe(path,cancel),'video')-frames/cadence)>1/opt.fps+1/cadence:
            return None
        score=_fps_quality(ref,path,cadence,frames,work,cancel)
    else:
        score=_ssim(ref,path,work,cancel)
    size=path.stat().st_size
    _check(cancel)
    if entry is not None and size>0 and (score is None or (math.isfinite(score) and 0<=score<=1)):
        try:
            entries=sorted(cache.glob('measure-*.json'),key=lambda p:p.stat().st_mtime_ns)
            for old in entries[:max(0,len(entries)-511)]: old.unlink(missing_ok=True)
            entry.write_text(json.dumps({'size':size,'score':score},allow_nan=False))
        except OSError: logger.debug('Ignored non-fatal error')  # cache is optional
    return size,score


def _sample_compression_window(src,start,span,o,work,cancel, *, alternate=None):
    """Compare two encodes on a normalized sample."""
    result={'crf':o.crf,'baseline_ssim':None,'candidate_ssim':None,'sample_savings':0.,'sample_seconds':0.}
    ref=work/'compression-reference.mkv'; base=work/'compression-base.mp4'; candidate=work/'compression-candidate.mp4'
    try:
        local=ref
        ref,frames=_shared_reference(src,start,span,o,work,cancel,local)
        bsize,bscore=_measure_sample(ref,base,o,work,cancel)
        csize,cscore=_measure_sample(ref,candidate,alternate or replace(o,crf=min(32,o.crf+4)),work,cancel)
        crf=_select_compression(o.crf,(bsize,bscore),(csize,cscore))
        result.update(crf=crf,baseline_ssim=bscore if math.isfinite(bscore) else None,candidate_ssim=cscore if math.isfinite(cscore) else None,sample_savings=1-csize/bsize if bsize else 0.,sample_seconds=span)
        chosen = (alternate if _quality_gate((bsize,bscore),(csize,cscore)) else o) if alternate is not None else replace(o,crf=crf)
        result.update(crf=chosen.crf, codec=chosen.codec)
        return chosen,result
    finally:
        for p in (local,base,candidate): p.unlink(missing_ok=True)


def _target_window(src,start,span,o,kbps,work,cancel):
    """One normalized reference; preserve CRF if already within budget or quality fails."""
    ref=work/'target-ref.mkv'; base=work/'target-base.mp4'; trial=work/'target-trial.mp4'
    try:
        local=ref
        ref,frames=_shared_reference(src,start,span,o,work,cancel,local)
        bsize,bscore=_measure_sample(ref,base,o,work,cancel,size_limit=kbps*1000*span/8)
        if bsize*8/1000/span <= kbps:
            return False,{'reason':'baseline_within_budget'}
        csize,cscore=_measure_sample(ref,trial,o,work,cancel,kbps=kbps)
        ok=_quality_gate((bsize,bscore),(csize,cscore)) and csize*8/1000/span<=kbps
        crf=None
        # Short ABR samples can undershoot and lose detail. Try the existing
        # conservative CRF step on the same reference, without repeating decode.
        if not ok and o.crf<32:
            alternative=min(32,o.crf+4)
            alt_size,alt_score=_measure_sample(ref,trial,replace(o,crf=alternative),work,cancel)
            if _quality_gate((bsize,bscore),(alt_size,alt_score)) and alt_size*8/1000/span<=kbps:
                ok=True; crf=alternative; cscore=alt_score; csize=alt_size
        return ok,{'reason':'accepted' if ok else 'quality_or_savings','crf':crf,'baseline_ssim':bscore if math.isfinite(bscore) else None,'candidate_ssim':cscore if math.isfinite(cscore) else None,'sample_savings':1-csize/bsize if bsize else 0.}
    finally:
        for p in (local,base,trial): p.unlink(missing_ok=True)


def _choose_target_rate(src,take,o,budget,work,cancel):
    report={'video_kbps':None,'windows':[],'reason':'insufficient_sample'}
    if not budget['feasible']:
        report['reason']='budget_too_low'; return None,report
    for start,span in _compression_windows(take):
        _check(cancel)
        ok,decision=_target_window(src,start,span,o,budget['video_kbps'],work,cancel)
        report['windows'].append(dict(decision,start=start,span=span))
        if not ok:
            report['reason']=decision['reason']; return None,report
    if report['windows']:
        modes={w.get('crf') for w in report['windows']}
        if len(modes)!=1:
            report['reason']='mixed_candidate_modes'; return None,report
        crf=modes.pop()
        report.update(video_kbps=budget['video_kbps'] if crf is None else None,crf=crf,reason='accepted')
    return report['video_kbps'],report


def _compression_windows(take):
    # At most six seconds of normalized footage; no overlapping samples.
    if take < .5: return []
    span = min(2., take)
    if take < 6.: return [((take-span)/2, span)]
    return [(0., span), ((take-span)/2, span), (take-span, span)]


def _sample_compression(src,take,o,work,cancel):
    """All sampled windows must pass; stop at the first rejected candidate."""
    result = {'crf':o.crf,'baseline_ssim':None,'candidate_ssim':None,
              'sample_savings':0.,'sample_seconds':0.,'windows':[]}
    if o.crf>=32: return o,result
    chosen = o
    for start, span in _compression_windows(take):
        _check(cancel)
        candidate, decision = _sample_compression_window(src,start,span,o,work,cancel)
        result['windows'].append(dict(decision,start=start))
        result['sample_seconds'] += span
        for key in ('baseline_ssim','candidate_ssim','sample_savings'):
            values = [w[key] for w in result['windows']]
            result[key] = min(values) if all(v is not None for v in values) else None
        if candidate.crf == o.crf: return o,result
        chosen = candidate
    result['crf'] = chosen.crf
    return chosen,result


def _choose_cycle_codec(paths, lengths, duration, options, work, cancel):
    """Use one codec for the entire cycle; never concatenate mixed codecs."""
    baseline=replace(options,codec='h264')
    alternate=replace(options,codec='hevc')
    report={'codec':'h264','windows':[], 'reason':'quality_or_savings'}
    remaining=duration
    for index,(src,length) in enumerate(zip(paths,lengths)):
        take=min(length,remaining)
        if take<=0: break
        windows=_compression_windows(take)
        if not windows:
            report['reason']='insufficient_sample'
            return baseline,report
        for start,span in windows:
            _check(cancel)
            try:
                chosen,decision=_sample_compression_window(src,start,span,baseline,work,cancel,alternate=alternate)
            except RuntimeError:
                _check(cancel)
                report['reason']='comparison_unavailable'
                return baseline,report
            report['windows'].append(dict(decision,clip=index,start=start))
            if chosen.codec!='hevc': return baseline,report
        remaining-=take
    if report['windows']:
        report.update(codec='hevc',reason='all_samples_passed')
        return alternate,report
    return baseline,report


def _fps_quality(reference, encoded, fps, frames, work, cancel):
    """Compare at original frame cadence, including dropped-frame intervals."""
    log = _run(['-loglevel','info','-threads','1','-i',str(reference),'-threads','1','-i',str(encoded),
                '-filter_complex_threads','1','-filter_complex',
                f'[0:v]setpts=PTS-STARTPTS[r];[1:v]setpts=PTS-STARTPTS,fps={fps}:round=up,tpad=stop_mode=clone:stop_duration=1,trim=end_frame={frames}[c];[r][c]ssim=shortest=1:repeatlast=0',
                '-an','-f','null','-'],work,cancel)
    match=re.findall(r'All:([0-9.]+)',log)
    counts=re.findall(r'^frame=(\d+)\s*$', (work/'progress.txt').read_text(),re.M)
    return float(match[-1]) if match and counts and int(counts[-1])==frames else float('nan')


def _sample_fps_window(src,start,span,o,alternate,work,cancel, *, candidate_kbps=None):
    ref=work/'fps-reference.mkv'; base=work/'fps-base.mp4'; trial=work/'fps-trial.mp4'
    try:
        local=ref
        ref,frames=_shared_reference(src,start,span,o,work,cancel,local)
        if frames<2 or abs(frames-span*o.fps)>2:
            return False,{'reason':'incomplete_reference'}
        baseline=_measure_sample(ref,base,o,work,cancel,cadence=o.fps,frames=frames)
        if baseline is None: return False,{'reason':'incomplete_encode'}
        candidate=_measure_sample(ref,trial,alternate,work,cancel,cadence=o.fps,frames=frames,kbps=candidate_kbps)
        if candidate is None: return False,{'reason':'incomplete_encode'}
        bsize,bscore=baseline; csize,cscore=candidate
        accepted=_quality_gate((bsize,bscore),(csize,cscore))
        return accepted,{'baseline_ssim':bscore if math.isfinite(bscore) else None,
                         'candidate_ssim':cscore if math.isfinite(cscore) else None,
                         'sample_savings':1-csize/bsize if bsize else 0.,'frames':frames}
    finally:
        for p in (local,base,trial): p.unlink(missing_ok=True)


def _choose_cycle_fps(paths,lengths,duration,options,work,cancel):
    """One lower cadence candidate; every sampled clip must agree."""
    report={'fps':options.fps,'windows':[],'reason':'quality_or_savings'}
    lower=15 if options.fps>=24 else 10 if options.fps==15 else options.fps
    if lower==options.fps:
        report['reason']='minimum_fps'; return options,report
    alternate=replace(options,fps=lower)
    remaining=duration
    for index,(src,length) in enumerate(zip(paths,lengths)):
        take=min(length,remaining)
        if take<=0: break
        windows=_compression_windows(take)
        if not windows:
            report['reason']='insufficient_sample'; return options,report
        for start,span in windows:
            _check(cancel)
            accepted,decision=_sample_fps_window(src,start,span,options,alternate,work,cancel)
            report['windows'].append(dict(decision,clip=index,start=start,accepted=accepted))
            if not accepted: return options,report
        remaining-=take
    if report['windows']:
        report.update(fps=lower,reason='all_samples_passed'); return alternate,report
    return options,report


def _combined_guard(paths, lengths, duration, baseline, candidate, work, cancel):
    """Verify cumulative quality at original cadence, with one reference per window."""
    report={'reason':'insufficient_sample','windows':[]}
    remaining=duration
    for index,(src,length) in enumerate(zip(paths,lengths)):
        take=min(length,remaining)
        if take<=0: break
        windows=_compression_windows(take)
        if not windows:
            report['reason']='insufficient_sample'; return False,report
        for start,span in windows:
            _check(cancel)
            try:
                ok,detail=_sample_fps_window(src,start,span,baseline,candidate,work,cancel)
            except RuntimeError:
                _check(cancel)
                report['reason']='comparison_unavailable'; return False,report
            report['windows'].append(dict(detail,clip=index,start=start,accepted=ok))
            if not ok:
                report['reason']='cumulative_quality_or_savings'; return False,report
        remaining-=take
    if report['windows']: report['reason']='accepted'
    return bool(report['windows']),report


def _chapter_wav_frames(path, channels):
    """Read PCM WAV or RF64 without loading audio into memory."""
    try:
        size=path.stat().st_size
        with path.open('rb') as f:
            header=f.read(12)
            if header[:4]==b'RF64':
                if header[8:]!=b'WAVE' or f.read(4)!=b'ds64': return 0
                n=struct.unpack('<I',f.read(4))[0]
                if n<28 or n>size-20: return 0
                riff,data,frames=struct.unpack('<QQQ',f.read(24))
                if riff+8!=size or data!=frames*channels*2 or not frames: return 0
                f.seek(20+n+(n&1))
                fmt_ok=False
                while f.tell()+8<=size:
                    tag,length=struct.unpack('<4sI',f.read(8))
                    if tag==b'data':
                        return frames if fmt_ok and length==0xffffffff and f.tell()+data<=size else 0
                    if f.tell()+length>size: return 0
                    if tag==b'fmt ' and length>=16:
                        fmt=struct.unpack('<HHIIHH',f.read(16))
                        fmt_ok=fmt==(1,channels,48000,48000*channels*2,channels*2,16)
                        f.seek(length-16+(length&1),1)
                    else: f.seek(length+(length&1),1)
                return 0
        with wave.open(str(path),'rb') as reader:
            frames=reader.getnframes()
            if (reader.getnchannels(),reader.getsampwidth(),reader.getframerate())!=(channels,2,48000): return 0
            return frames if frames*channels*2<=size else 0
    except (OSError,EOFError,wave.Error,struct.error,OverflowError): return 0


def _direct_chapter_frames(path, channels, expected, remaining=None):
    """Strict RIFF PCM fast path; anything ambiguous uses the original converter."""
    if path.suffix.lower() != '.wav' or any(ord(c)<32 or ord(c)==127 for c in str(path)):
        return 0
    try:
        size=path.stat().st_size
        with path.open('rb') as f:
            header=f.read(12)
            if len(header)!=12 or header[:4]!=b'RIFF' or header[8:]!=b'WAVE' or struct.unpack('<I',header[4:8])[0]+8!=size:
                return 0
            fmt=False
            for _ in range(64):
                tag,n=struct.unpack('<4sI',f.read(8))
                end=f.tell()+n+(n&1)
                if end>size: return 0
                if tag==b'fmt ':
                    if fmt or n!=16: return 0
                    fmt=struct.unpack('<HHIIHH',f.read(16))==(1,channels,48000,48000*channels*2,channels*2,16)
                    if not fmt: return 0
                elif tag==b'data':
                    if not fmt or not n or n%(channels*2) or end!=size: return 0
                    frames=n//(channels*2)
                    if abs(frames-expected*48000)>1 or (remaining is not None and frames>round(remaining*48000)):
                        return 0
                    return frames
                elif tag not in (b'LIST',b'JUNK',b'PAD '): return 0
                f.seek(end)
    except (OSError,struct.error,OverflowError): logger.debug('Ignored non-fatal error')
    return 0


def _chapter_manifest_line(path):
    # Explicit local file protocol; FFconcat single-quote escaping is not shell execution.
    value='file:'+path.resolve().as_posix()
    if any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError('Đường dẫn audio chứa ký tự điều khiển')
    return "file '"+value.replace("'", "'\\''")+"'\n"


def _loudness_gain(src, options, work, cancel, limit=None, cache_root=None):
    """Cache full-source measurements, not target-dependent gain."""
    layout='mono' if options.mono else 'stereo'
    args=['-loglevel','info','-i',str(src),'-map','0:a:0','-vn','-sn','-dn',
          '-af',f'aformat=sample_rates=48000:channel_layouts={layout}'+(f',atrim=duration={limit:.9f}' if limit is not None else '')+',loudnorm=I=-19:TP=-1.5:LRA=11:print_format=json','-f','null','-']
    _check(cancel)
    identity=_snapshot([src]); key=None; data=None; hit=False
    if cache_root is not None and limit is None:
        try:
            key=cycle_cache.key_for(src,identity[src],args,require_executable('ffmpeg'))
            path=cache_root/(key+'.json')
            with cache_lock(cache_root):
                if path.stat().st_size<=1024:
                    raw=json.loads(path.read_text())
                    if raw['key']==key and all(x is None or (type(x) in (int,float) and math.isfinite(x) and -200<=x<=100) for x in (raw['lufs'],raw['true_peak'])):
                        data=raw; hit=True
        except (OSError,ValueError,KeyError,TypeError): logger.debug('Ignored non-fatal error')
    if data is None:
        log=_run(args,work,cancel)
        matches=re.findall(r'\{[^{}]*"input_i"[^{}]*\}',log,re.S)
        if not matches: raise RuntimeError('Không đo được LUFS chương')
        raw=json.loads(matches[-1]); measured=float(raw['input_i']); peak=float(raw['input_tp'])
        data={'key':key,'lufs':measured if math.isfinite(measured) else None,'true_peak':peak if math.isfinite(peak) else None}
        _verify_snapshot(identity); _check(cancel)
        if key:
            tmp=None
            try:
                with cache_lock(cache_root):
                    with tempfile.NamedTemporaryFile(mode='w',dir=cache_root,delete=False,encoding='utf8') as f:
                        tmp=Path(f.name); json.dump(data,f,allow_nan=False)
                    os.replace(tmp,cache_root/(key+'.json'))
                    entries=sorted((p for p in cache_root.glob('*.json') if len(p.stem)==64 and all(c in '0123456789abcdef' for c in p.stem)),key=lambda p:p.stat().st_mtime_ns)
                    for entry in entries[:-512]: entry.unlink(missing_ok=True)
            except OSError: logger.debug('Ignored non-fatal error')
            finally:
                if tmp: tmp.unlink(missing_ok=True)
    _verify_snapshot(identity); _check(cancel)
    measured=data['lufs']; peak=data['true_peak']
    if measured is None or peak is None:
        return {'lufs':None,'true_peak':None,'gain_db':0.,'reason':'silence_or_short','cache_hit':hit}
    gain=max(-12.,min(12.,options.loudness_target-measured,-1.5-peak))
    return {'lufs':measured,'true_peak':peak,'gain_db':gain,'reason':'linear_gain','cache_hit':hit}


def _music_cycle(src, seconds, options, full_duration, work, cancel):
    """Rotate a loop to the end of its head, blending tail into head."""
    fade=min(options.music_crossfade,seconds/4)
    if not fade or full_duration<=seconds: return src, 'not_needed'
    channels=1 if options.mono else 2
    needed=math.ceil(seconds*48000*channels*2)
    if needed>128*1024*1024 or shutil.disk_usage(work).free<needed+16*1024*1024:
        return src,'size_limit'
    n=round(seconds*48000); f=round(fade*48000)
    if f<480 or n<=3*f: return src,'too_short'
    layout='mono' if options.mono else 'stereo'
    fmt=f'aformat=sample_rates=48000:channel_layouts={layout}'
    graph=(f'[0:a:0]{fmt},atrim=end_sample={f},asetpts=PTS-STARTPTS[head];'
           f'[1:a:0]{fmt},atrim=start_sample={f}:end_sample={n-f},asetpts=PTS-STARTPTS[mid];'
           f'[2:a:0]{fmt},atrim=start_sample={n-f}:end_sample={n},asetpts=PTS-STARTPTS[tail];'
           f'[tail][head]acrossfade=ns={f}:c1=tri:c2=tri[blend];[mid][blend]concat=n=2:v=0:a=1[out]')
    out=work/'music-cycle.wav'
    _run(['-i',str(src),'-i',str(src),'-i',str(src),'-filter_complex_threads','1','-filter_complex',graph,'-map','[out]','-c:a','pcm_s16le','-ar','48000','-ac',str(channels),str(out)],work,cancel)
    if abs(_chapter_wav_frames(out,channels)-(n-f))>480: raise RuntimeError('Chu kỳ nhạc Crossfade không khớp thời lượng')
    return out,'crossfade'


def _waveform_video_encode_args(o, video_kbps=None):
    threads=cpu_budget(4)
    enc_args, _chosen = resolve_video_encoder_args(
        o.codec, preset=o.preset, crf=o.crf, fps=o.fps, threads=threads,
        video_kbps=video_kbps, hw_accel=getattr(o, 'hw_accel', False),
        ffmpeg_bin=require_executable('ffmpeg'),
    )
    return enc_args


def _waveform_mux_args(options, music, duration, full_duration=None, video_kbps=None):
    layout='mono' if options.mono else 'stereo'
    fmt=f'aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts={layout}'
    voice=f'volume={options.volume:.4f}'+(',alimiter=limit=0.98:level=false' if options.volume>1 else '')
    if not music:
        music_input=[]
        audio_graph=f'[1:a:0]{fmt},asetpts=PTS-STARTPTS,{voice}[mixed]'
    else:
        full_duration=duration if full_duration is None else full_duration
        fade=min(options.music_fade,full_duration/2)
        bed=f'[2:a:0]{fmt},volume={options.music_volume:.4f},atrim=duration={duration:.9f},asetpts=PTS-STARTPTS'
        if fade>0:
            bed+=f',afade=t=in:st=0:d={fade:.9f},afade=t=out:st={full_duration-fade:.9f}:d={fade:.9f}'
        audio_graph=f'[1:a:0]{fmt},asetpts=PTS-STARTPTS,{voice}[voice];{bed}[bed];'
        if options.music_duck:
            audio_graph+=f'[voice]asplit=2[narr][side];[bed][side]sidechaincompress=threshold=0.025:ratio={options.duck_ratio}:attack=15:release=350:makeup=1[ducked];[narr][ducked]'
        else:
            audio_graph+='[voice][bed]'
        audio_graph+='amix=inputs=2:duration=first:normalize=0:dropout_transition=0,alimiter=limit=0.98:level=false[mixed]'
        music_input=['-stream_loop','-1','-i',str(music)]
    wave_graph=build_waveform_filter_chain(
        'awave','0:v:0','vout',
        style=options.waveform_style,
        color=options.waveform_color,
        orientation=options.waveform_orientation,
        position=options.waveform_position,
        size=options.waveform_size,
        length=options.waveform_length,
        opacity=options.waveform_opacity,
        custom_hex=options.waveform_custom_hex,
        pos_x=options.waveform_pos_x,
        pos_y=options.waveform_pos_y,
        width=options.width,
        height=options.height,
        fps=options.fps,
        progress_bar=options.progress_bar,
    )
    full_graph=f'{audio_graph};[mixed]asplit=2[aout][awave];{wave_graph}'
    return music_input, ['-filter_complex',full_graph,'-map','[vout]','-map','[aout]',*_waveform_video_encode_args(options, video_kbps)]


def _mix_args(options, music, duration, full_duration=None):
    voice=f'volume={options.volume:.4f}'+(',alimiter=limit=0.98:level=false' if options.volume>1 else '')
    if not music:
        return [], ['-map','1:a:0','-af',voice]
    layout='mono' if options.mono else 'stereo'
    fmt=f'aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts={layout}'
    full_duration=duration if full_duration is None else full_duration
    fade=min(options.music_fade,full_duration/2)
    bed=f'[2:a:0]{fmt},volume={options.music_volume:.4f},atrim=duration={duration:.9f},asetpts=PTS-STARTPTS'
    if fade>0:
        bed+=f',afade=t=in:st=0:d={fade:.9f},afade=t=out:st={full_duration-fade:.9f}:d={fade:.9f}'
    graph=f'[1:a:0]{fmt},asetpts=PTS-STARTPTS,{voice}[voice];{bed}[bed];'
    if options.music_duck:
        graph+=f'[voice]asplit=2[narr][side];[bed][side]sidechaincompress=threshold=0.025:ratio={options.duck_ratio}:attack=15:release=350:makeup=1[ducked];[narr][ducked]'
    else:
        graph+='[voice][bed]'
    graph+='amix=inputs=2:duration=first:normalize=0:dropout_transition=0,alimiter=limit=0.98:level=false[mixed]'
    return ['-stream_loop','-1','-i',str(music)], ['-filter_complex',graph,'-map','[mixed]']


def _inspect_output(path, options, duration, work, cancel, *, preview=False):
    """Validate actual stream metadata before publishing; audit final AAC when mastering is enabled."""
    info=_probe(path,cancel)
    v,a=(_stream(info,k) for k in ('video','audio'))
    def strict_duration(stream):
        try:
            value=float(stream['duration'])
            if math.isfinite(value) and value>0: return value
        except (KeyError,ValueError,TypeError): logger.debug('Ignored non-fatal error')
        try:
            n,d=stream['time_base'].split('/')
            value=float(stream['duration_ts'])*int(n)/int(d)
            if math.isfinite(value) and value>0: return value
        except (KeyError,ValueError,TypeError,ZeroDivisionError): logger.debug('Ignored non-fatal error')
        raise RuntimeError('Thiếu thời lượng riêng của luồng đầu ra')
    vd,ad=strict_duration(v),strict_duration(a)
    tolerance=max(.12,2/options.fps)
    if abs(vd-duration)>tolerance or abs(ad-duration)>.12 or abs(vd-ad)>tolerance:
        raise RuntimeError(f'Đầu ra lệch thời lượng: video {vd:.3f}s, audio {ad:.3f}s, mục tiêu {duration:.3f}s')
    if (v.get('width'),v.get('height'))!=(options.width,options.height) or v.get('codec_name')!=options.codec:
        raise RuntimeError('Kích thước hoặc codec video đầu ra không khớp')
    if a.get('codec_name')!='aac' or str(a.get('sample_rate'))!='48000' or a.get('channels')!=(1 if options.mono else 2):
        raise RuntimeError('Codec, sample rate hoặc số kênh audio đầu ra không khớp')
    if path.stat().st_size<=0: raise RuntimeError('Đầu ra rỗng')
    report={'status':'metadata_pass','av_delta_seconds':abs(vd-ad),'video_seconds':vd,'audio_seconds':ad,
            'audio_codec':'aac','sample_rate':48000,'channels':a['channels'],'loudness':None,'warnings':[]}
    if options.normalize_chapters and not preview:
        try:
            measured=_loudness_gain(path,options,work,cancel)
            report['loudness']={k:measured[k] for k in ('lufs','true_peak')}
            if measured['true_peak'] is not None and measured['true_peak']> -1.0:
                report['warnings'].append('True Peak đầu ra vượt -1 dBTP')
            if measured['lufs'] is not None and abs(measured['lufs']-options.loudness_target)>2:
                report['warnings'].append('LUFS hỗn hợp lệch mục tiêu lời đọc trên 2 LU')
        except (RuntimeError,ValueError,OSError):
            _check(cancel)
            report['warnings'].append('Không đo được LUFS đầu ra')
    return report


def _retry_cycle_budget(src, take, cycle, args, original, chosen, budget, duration, work, cancel):
    """One bounded pre-mux retry for a short single-clip cycle. Never replace on failure."""
    report={'reason':'within_budget','accepted':False,'windows':[]}
    seconds=_duration(_probe(cycle,cancel),'video')
    rate=cycle.stat().st_size*8/1000/seconds
    report['initial_kbps']=rate
    if rate<=budget['video_kbps']: return cycle,args,report
    if not budget['feasible'] or take>60 or duration<take*2 or chosen.crf>=32 or '-b:v' in args:
        report['reason']='retry_not_eligible'; return cycle,args,report
    candidate=replace(chosen,crf=min(32,chosen.crf+4))
    windows=_compression_windows(take)
    if not windows:
        report['reason']='insufficient_sample'; return cycle,args,report
    retry=work/'budget-retry.mp4'
    try:
        for start,span in windows:
            _check(cancel)
            ok,detail=_sample_fps_window(src,start,span,original,candidate,work,cancel)
            if ok and original.fps==candidate.fps:
                verified,ordinary=_sample_compression_window(src,start,span,original,work,cancel,alternate=candidate)
                ok=verified==candidate
                detail=dict(detail,ordinary=ordinary)
            report['windows'].append(dict(detail,accepted=ok,start=start))
            if not ok:
                report['reason']='quality_rejected'; return cycle,args,report
        new_args=list(args); new_args[new_args.index('-crf')+1]=str(candidate.crf)
        _run([*new_args,str(retry)],work,cancel)
        new_seconds=_duration(_probe(retry,cancel),'video')
        new_rate=retry.stat().st_size*8/1000/new_seconds
        report.update(candidate_kbps=new_rate,crf=candidate.crf)
        if abs(new_seconds-seconds)>1e-3 or new_rate>rate*.95:
            report['reason']='actual_savings_rejected'; return cycle,args,report
        report.update(reason='accepted',accepted=True)
        return retry,new_args,report
    except (RuntimeError,ValueError,OSError):
        _check(cancel)
        report['reason']='retry_failed'; return cycle,args,report


def compose_long_video(videos, audio, output, options=ComposeOptions(), *, preview_seconds=None, cancel=None, progress=None):
    info=inspect_composition(videos,audio,options,cancel=cancel)
    target=Path(output).resolve()
    if target.suffix.lower()!='.mp4' or target in info['identities']: raise ValueError('Đầu ra phải là MP4 mới, khác nguồn')
    duration=info['audio_seconds']
    if preview_seconds is not None:
        if not math.isfinite(preview_seconds) or preview_seconds<=0: raise ValueError('Thời lượng xem thử không hợp lệ')
        duration=min(duration,preview_seconds)
    if not options.loop and info['cycle_seconds']+1/options.fps<duration: raise ValueError('Video ngắn hơn audio; hãy bật vòng lặp')
    target.parent.mkdir(parents=True,exist_ok=True)
    last=(-1, None)
    def notify(p,stage):
        nonlocal last
        current=(min(99,max(last[0],int(p),0)),stage)
        if progress and current!=last: progress(current[0],100,stage)
        last=current
    notify(0,'Chuẩn bị nguồn')
    with resources.workspace(target.parent) as work:
        resources.require_space(work)
        parts=[]; done=0.; compression=[]
        if sum((options.codec=='auto', options.adaptive_fps, options.smart_compression or options.target_mb>0))>=2:
            (work/'reference-cache').mkdir()
        audio_input=['-i',str(info['audio_path'])]
        audio_weight=0
        audio_cache_hits=0
        direct_chapters=0
        direct_pcm_bytes=0
        audio_cache_root=target.parent/'.vnvoice-chapter-cache'
        mastering=[]
        if len(info['audio_paths'])>1 or options.normalize_chapters:
            audio_weight=20
            # Keep individual normalized WAV chapters and feed the concat demuxer
            # directly to a single AAC encoder. No second full-length PCM copy.
            channels=1 if options.mono else 2
            frame_bytes=channels*2
            # Full-export disk admission can discount verified direct PCM payloads.
            # Preview keeps its conservative estimate since the last chapter may be cut.
            direct_allowed=not options.normalize_chapters and not any(ord(c)<32 or ord(c)==127 for c in str(work))
            direct_plan=[_direct_chapter_frames(src,channels,expected) if direct_allowed else 0
                         for src,expected in zip(info['audio_paths'],info['audio_lengths'])]
            _verify_snapshot(info['identities'])
            discount=sum(direct_plan)*frame_bytes if preview_seconds is None else 0
            needed=max(0,math.ceil(duration*48000*frame_bytes+len(info['audio_paths'])*128)-discount)
            resources.require_space(work, needed)
            total_frames=0
            chapter_parts=[]
            limit=round(duration*48000) if preview_seconds is not None else None
            for i,(src,expected) in enumerate(zip(info['audio_paths'],info['audio_lengths'])):
                _check(cancel)
                if limit is not None and total_frames>=limit: break
                remaining=None if limit is None else (limit-total_frames)/48000
                expected_take=min(expected,remaining) if remaining is not None else expected
                direct_frames=direct_plan[i]
                if remaining is not None and direct_frames>round(remaining*48000):
                    direct_frames=0
                if direct_frames:
                    _verify_snapshot(info['identities'])
                    chapter_parts.append(src)
                    total_frames+=direct_frames
                    direct_chapters+=1
                    direct_pcm_bytes+=direct_frames*frame_bytes
                    notify(20*min(total_frames/48000,duration)/duration,f'Dùng trực tiếp audio {i+1}/{len(info["audio_paths"])}')
                    continue
                part=work/f'chapter-{i:04d}.wav'
                base=total_frames/48000
                args=['-i',str(src),'-map','0:a:0','-vn','-sn','-dn','-ac',str(channels),'-ar','48000','-c:a','pcm_s16le',*(['-t',f'{remaining:.9f}'] if remaining is not None else []),'-rf64','auto','-f','wav']
                if options.normalize_chapters:
                    notify(20*min(base,duration)/duration,f'Đo LUFS chương {i+1}/{len(info["audio_paths"])}')
                    detail=_loudness_gain(src,options,work,cancel,cache_root=target.parent/'.vnvoice-loudness-cache')
                    mastering.append(dict(detail,chapter=i+1))
                    args[args.index('-c:a'):args.index('-c:a')]=['-af',f'aformat=sample_rates=48000:channel_layouts={"mono" if options.mono else "stereo"},volume={detail["gain_db"]:.6f}dB,alimiter=limit=0.841395:level=false']
                    _verify_snapshot(info['identities'])
                key=None
                if preview_seconds is None:
                    try: key=cycle_cache.key_for(src,info['identities'][src],args,require_executable('ffmpeg'))
                    except OSError: logger.debug('Ignored non-fatal error')
                def chapter_frames():
                    frames=_chapter_wav_frames(part,channels)
                    return frames if frames and abs(frames/48000-expected_take)<=max(.15,min(.5,expected_take*.01)) else 0
                hit=bool(key and cycle_cache.restore(audio_cache_root,key,part,lambda:_check(cancel),suffix='.wav'))
                if hit and not chapter_frames():
                    hit=False
                    part.unlink(missing_ok=True)
                if not hit:
                    _run([*args,str(part)],work,cancel,
                         lambda sec,b=base:notify(20*min(b+sec,duration)/duration,f'Chuẩn hóa audio {i+1}/{len(info["audio_paths"])}'))
                frames=chapter_frames()
                if not frames:
                    raise RuntimeError('Thời lượng audio chương không khớp hoặc rỗng: '+str(src))
                _verify_snapshot(info['identities'])
                if hit:
                    audio_cache_hits+=1
                    notify(20*min(base+frames/48000,duration)/duration,f'Tái sử dụng audio {i+1}/{len(info["audio_paths"])}')
                elif key:
                    cycle_cache.store(audio_cache_root,key,part,lambda:_check(cancel),suffix='.wav')
                chapter_parts.append(part)
                total_frames+=frames
            duration=total_frames/48000
            if duration<=0: raise RuntimeError('Không có lời đọc sau chuẩn hóa')
            if not options.loop and info['cycle_seconds']+1/options.fps<duration: raise ValueError('Video ngắn hơn audio; hãy bật vòng lặp')
            manifest=work/'narration.ffconcat'
            if direct_chapters:
                manifest.write_text('ffconcat version 1.0\n'+''.join(_chapter_manifest_line(p) for p in chapter_parts),encoding='utf-8')
                audio_input=['-f','concat','-safe','0','-protocol_whitelist','file','-i',str(manifest)]
            else:
                manifest.write_text('ffconcat version 1.0\n'+''.join(f'file {p.name}\n' for p in chapter_parts),encoding='ascii')
                audio_input=['-f','concat','-safe','1','-i',str(manifest)]
            _verify_snapshot(info['identities'])
        original=replace(options,codec='h264') if options.codec=='auto' else options
        unified={'cycle':None,'clips':[]}
        codec_decision=None
        has_non_video = any(k != 'video' for k in (info.get('visual_kinds') or ()))
        if options.codec=='auto' and has_non_video:
            options = replace(options, codec='h264')
        elif options.codec=='auto':
            notify(audio_weight,'Đối chứng codec H.264 / H.265')
            options,codec_decision=_choose_cycle_codec(info['video_paths'],info['video_seconds'],duration,options,work,cancel)
            _verify_snapshot(info['identities'])
        fps_decision=None
        if options.adaptive_fps and not has_non_video:
            notify(audio_weight,'Đối chứng FPS theo chuyển động')
            options,fps_decision=_choose_cycle_fps(info['video_paths'],info['video_seconds'],duration,options,work,cancel)
            _verify_snapshot(info['identities'])
        if options.codec!=original.codec and options.fps!=original.fps:
            notify(audio_weight,'Kiểm chứng tổng hợp codec và FPS')
            ok,unified['cycle']=_combined_guard(info['video_paths'],info['video_seconds'],duration,original,options,work,cancel)
            if not ok:
                options=replace(options,fps=original.fps)
                fps_decision.update(fps=options.fps,reason='combined_guard_rejected')
            _verify_snapshot(info['identities'])
        budget=info.get('target_budget'); target_decisions=[]
        planned=min(duration,info['cycle_seconds'])
        cache_root=target.parent/'.vnvoice-cycle-cache'
        cache_hits=0
        encoding_plan=[]
        visual_kinds = info.get('visual_kinds') or ['video'] * len(info['video_paths'])
        slideshow_modes = {}
        prepared_sources = []
        for i, (src, length, kind) in enumerate(zip(info['video_paths'], info['video_seconds'], visual_kinds)):
            if kind == 'slideshow':
                notify(audio_weight, f'Tạo slideshow {i+1}/{len(info["video_paths"])}')
                rendered = work / f'visual-slideshow-{i:03d}.mp4'
                eff_fit = options.fit
                if options.smart_fit_aspect:
                    entries_chk, _, _ = load_slideshow_manifest(src, require_match=False)
                    if entries_chk:
                        dims_chk = probe_image_dimensions(entries_chk[0][0])
                        if dims_chk:
                            eff_fit, _ = suggest_smart_fit(dims_chk[0], dims_chk[1], options.width, options.height, current_fit=eff_fit)
                full_target = info['audio_seconds'] if len(info['video_paths']) == 1 else length
                remaining_cap = duration - sum(l for _, l, _ in prepared_sources)
                if preview_seconds is not None and remaining_cap <= 0.05:
                    break
                take_cap = max(0.25, remaining_cap)
                _, used_mode = render_slideshow_video(
                    src, rendered,
                    full_target,
                    width=options.width, height=options.height, fps=options.fps,
                    fit=eff_fit, transition_style=options.slideshow_transition,
                    ken_burns=options.ken_burns, progress_bar=options.progress_bar,
                    require_match=(len(info['video_paths']) == 1 and not options.auto_fit_audio and preview_seconds is None),
                    auto_fit=(len(info['video_paths']) == 1 and options.auto_fit_audio),
                    max_seconds=(take_cap if preview_seconds is not None else None),
                    codec=options.codec, preset=options.preset, crf=options.crf,
                    threads=cpu_budget(4), cancel=cancel,
                )
                actual_len = _duration(_probe(rendered, cancel), 'video')
                slideshow_modes[str(src)] = used_mode
                prepared_sources.append((rendered, actual_len, True))
                _verify_snapshot(info['identities'])
            elif kind == 'image':
                notify(audio_weight, f'Tạo khung từ ảnh tĩnh {i+1}/{len(info["video_paths"])}')
                rendered = work / f'visual-image-{i:03d}.mp4'
                eff_fit = options.fit
                if options.smart_fit_aspect:
                    dims_chk = probe_image_dimensions(src)
                    if dims_chk:
                        eff_fit, _ = suggest_smart_fit(dims_chk[0], dims_chk[1], options.width, options.height, current_fit=eff_fit)
                remaining_cap = max(0.0, duration - sum(l for _, l, _ in prepared_sources))
                if remaining_cap <= 0.01:
                    break
                target_len = min(duration, remaining_cap) if len(info['video_paths']) == 1 else min(length, remaining_cap)
                render_still_image_video(
                    src, rendered,
                    target_len,
                    width=options.width, height=options.height, fps=options.fps,
                    fit=eff_fit, ken_burns=options.ken_burns, progress_bar=options.progress_bar,
                    codec=options.codec, preset=options.preset, crf=options.crf,
                    threads=cpu_budget(4), cancel=cancel,
                )
                prepared_sources.append((rendered, target_len, True))
                _verify_snapshot(info['identities'])
            else:
                prepared_sources.append((src, length, False))
        effective_paths = [p for p, _, _ in prepared_sources]
        for i,(src,length,is_synthetic) in enumerate(prepared_sources):
            take=min(length,duration-done)
            if take<=0: break
            part=work/f'clip{i:03d}.mp4'
            clip_options=options
            video_kbps=None
            if budget is not None and not is_synthetic:
                notify(audio_weight+(70-audio_weight)*done/planned,f'Đối chứng bitrate clip {i+1}/{len(videos)}')
                video_kbps,decision=_choose_target_rate(src,take,options,budget,work,cancel)
                target_decisions.append(decision)
                if decision.get('crf') is not None:
                    clip_options=replace(options,crf=decision['crf'])
                _verify_snapshot(info['identities'])
            elif options.smart_compression and not is_synthetic:
                notify(audio_weight+(70-audio_weight)*done/planned,f'Đối chứng nén clip {i+1}/{len(videos)}')
                clip_options,decision=_sample_compression(src,take,options,work,cancel)
                compression.append(decision)
                _verify_snapshot(info['identities'])
            if (options.codec!=original.codec or options.fps!=original.fps) and (clip_options.crf!=options.crf or video_kbps is not None):
                notify(audio_weight+(70-audio_weight)*done/planned,f'Kiểm chứng chất lượng tổng hợp clip {i+1}')
                checks=[]
                for start,span in _compression_windows(take):
                    try:
                        ok,detail=_sample_fps_window(src,start,span,original,clip_options,work,cancel,candidate_kbps=video_kbps)
                    except RuntimeError:
                        _check(cancel); ok,detail=False,{'reason':'comparison_unavailable'}
                    checks.append(dict(detail,accepted=ok,start=start))
                    if not ok: break
                accepted=bool(checks) and all(w['accepted'] for w in checks)
                unified['clips'].append({'clip':i,'accepted':accepted,'windows':checks})
                if not accepted:
                    clip_options=options; video_kbps=None
                    decision.update(reason='combined_guard_rejected',crf=options.crf,video_kbps=None)
                _verify_snapshot(info['identities'])
            if is_synthetic and video_kbps is None and clip_options == options:
                encoding_plan.append(['synthetic-passthrough', src.name])
                part = src
                hit = True
            else:
                encode_args=['-filter_threads',str(cpu_budget(4)),'-threads',str(cpu_budget(4)),'-i',str(src),'-map','0:V:0','-an','-sn','-dn','-t',f'{take:.9f}',*_video_args(clip_options,video_kbps)]
                encoding_plan.append(encode_args)
                key=None
                if preview_seconds is None and not is_synthetic:
                    try: key=cycle_cache.key_for(src,info['identities'][src],encode_args,require_executable('ffmpeg'))
                    except OSError: logger.debug('Ignored non-fatal error')
                hit=bool(key and cycle_cache.restore(cache_root,key,part,lambda:_check(cancel)))
                if hit:
                    try:
                        cached=_probe(part,cancel)
                        stream=_stream(cached,'video')
                        hit=(abs(_duration(cached,'video')-take)<=max(.15,2/options.fps) and
                             stream.get('codec_name')==options.codec and
                             (stream.get('width'),stream.get('height'))==(options.width,options.height))
                    except (RuntimeError,ValueError,OSError): hit=False
                if not hit:
                    _run([*encode_args,str(part)],work,cancel,
                         lambda sec,d=done,t=take:notify(audio_weight+(70-audio_weight)*(d+min(sec,t))/planned,f'Mã hóa clip {i+1}/{len(videos)}'))
            encoded_duration=_duration(_probe(part,cancel),'video')
            if abs(encoded_duration-take)>max(.15,2/options.fps): raise RuntimeError('Clip không đủ thời lượng đã khai báo: '+str(src))
            _verify_snapshot(info['identities'])
            if hit and not is_synthetic:
                cache_hits+=1
                notify(audio_weight+(70-audio_weight)*(done+take)/planned,f'Tái sử dụng clip {i+1}/{len(videos)}')
            elif (not hit) and (not is_synthetic) and key:
                cycle_cache.store(cache_root,key,part,lambda:_check(cancel))
            parts.append(part); done+=take
        if not parts: raise ValueError('Không tạo được chu kỳ hình ảnh')
        cycle=parts[0]
        if len(parts)>1:
            manifest=work/'cycle.ffconcat'
            manifest.write_text('ffconcat version 1.0\n'+''.join(f'file {p.name}\n' for p in parts),encoding='ascii')
            cycle=work/'cycle.mp4'
            _run(['-f','concat','-safe','1','-i',str(manifest),'-map','0:v:0','-c:v','copy','-an',str(cycle)],work,cancel)
        budget_retry=None
        if budget is not None and preview_seconds is None and len(parts)==1 and not has_non_video:
            notify(69,'Kiểm tra ngân sách chu kỳ thực tế')
            cycle,encoding_plan[0],budget_retry=_retry_cycle_budget(info['video_paths'][0],done,cycle,encoding_plan[0],original,clip_options,budget,duration,work,cancel)
            if budget_retry['accepted']:
                target_decisions[0].update(crf=budget_retry['crf'],video_kbps=None,reason='actual_cycle_retry')
        actual_cycle=_duration(_probe(cycle,cancel),'video')
        if not options.loop and actual_cycle+1/options.fps<duration: raise ValueError('Chu kỳ hình thực tế ngắn hơn audio')
        _verify_snapshot(info['identities'])
        estimated_full_bytes=round(info['audio_seconds']*(cycle.stat().st_size/actual_cycle+options.audio_kbps*125))
        notify(70,'Ghép audio và lặp video · ước tính %.1f MB'%(estimated_full_bytes/1e6))
        staged=work/'result.mp4'
        # Recover only a completed mux; never trust a partially written MP4.
        recovery_root=target.parent/'.vnvoice-mux-cache'
        ledger = ResumeLedger(recovery_root / 'resume_ledger.json', job_id=target.stem) if preview_seconds is None else None
        recovery_key=None
        music=info['music_path']; music_cycle='not_needed'
        if preview_seconds is None:
            try:
                payload=['rc802-mux-v2',[(str(p),info['identities'][p]) for p in sorted(info['identities'], key=str)],asdict(options),encoding_plan,duration,actual_cycle]
                recovery_key=cycle_cache.key_for(info['audio_path'],info['identities'][info['audio_path']],payload,require_executable('ffmpeg'))
            except OSError: logger.debug('Ignored non-fatal error')
        mux_recovered=bool(recovery_key and cycle_cache.restore(recovery_root,recovery_key,staged,lambda:_check(cancel)))
        if mux_recovered:
            try:
                _inspect_output(staged,options,duration,work,cancel,preview=True)
            except (RuntimeError,ValueError,OSError):
                _check(cancel); mux_recovered=False; staged.unlink(missing_ok=True)
        if not mux_recovered:
            resources.require_space(work, resources.mux_budget(duration,cycle.stat().st_size,actual_cycle,options.audio_kbps))
            # No B frames in the prepared cycle, so packet copy can stop at a frame boundary.
            if music and options.music_crossfade:
                music,music_cycle=_music_cycle(music,info['music_details']['seconds'],options,info['audio_seconds'],work,cancel)
                resources.require_space(work, resources.mux_budget(duration,cycle.stat().st_size,actual_cycle,options.audio_kbps))
            full_d = info['audio_seconds'] if preview_seconds is not None else duration
            if options.waveform_style != 'off':
                wf_kbps = budget['video_kbps'] if (budget is not None and budget.get('feasible') and preview_seconds is None) else None
                music_input,mix_args=_waveform_mux_args(options,music,duration,full_d,wf_kbps)
                _run([*(['-stream_loop','-1'] if options.loop else []),'-i',str(cycle),*audio_input,*music_input,*mix_args,'-c:a','aac','-b:a',f'{options.audio_kbps}k','-ac','1' if options.mono else '2','-ar','48000','-t',f'{duration:.9f}','-map_metadata','-1','-map_chapters','-1','-movflags','+faststart',str(staged)],work,cancel,
                     lambda sec:notify(70+28*min(sec,duration)/duration,'Ghép audio & phủ hiệu ứng sóng âm'))
            else:
                music_input,mix_args=_mix_args(options,music,duration,full_d)
                _run([*(['-stream_loop','-1'] if options.loop else []),'-i',str(cycle),*audio_input,*music_input,'-map','0:v:0',*mix_args,'-c:v','copy','-c:a','aac','-b:a',f'{options.audio_kbps}k','-ac','1' if options.mono else '2','-ar','48000','-t',f'{duration:.9f}','-map_metadata','-1','-map_chapters','-1','-movflags','+faststart',str(staged)],work,cancel,
                     lambda sec:notify(70+28*min(sec,duration)/duration,'Ghép audio và lặp video'))
        else:
            music_cycle='recovered' if music else 'not_needed'
        checkpoint_ready=mux_recovered
        try:
            if recovery_key and not mux_recovered:
                _verify_snapshot(info['identities'])
                checkpoint_ready=cycle_cache.checkpoint_mux(recovery_root,recovery_key,staged,lambda:_check(cancel))
            if checkpoint_ready: resources.mark_completed(work)
            notify(98,'Kiểm chứng đầu ra')
            quality=_inspect_output(staged,options,duration,work,cancel,preview=preview_seconds is not None)
            _check(cancel)
        except InterruptedError:
            if recovery_key and not checkpoint_ready:
                _verify_snapshot(info['identities'])
                cycle_cache.store(recovery_root,recovery_key,staged,lambda:None)
            raise
        vd,ad=quality['video_seconds'],quality['audio_seconds']
        _check(cancel)
        _verify_snapshot(info['identities'])
        for _ in range(100):
            final=available_path(target)
            try:
                if os.name=='nt': os.rename(staged,final)  # Windows rename refuses existing destination
                else: os.link(staged,final)
                break
            except FileExistsError: continue
        else: raise RuntimeError('Không thể tạo tên đầu ra mới')
        if recovery_key:
            try:
                if recovery_root.is_dir():
                    with cache_lock(recovery_root):
                        for suffix in ('.mp4','.sha256'):
                            (recovery_root/(recovery_key+suffix)).unlink(missing_ok=True)
            except OSError: logger.debug('Ignored non-fatal error')
    yt_pack = None
    if options.export_youtube_pack and preview_seconds is None:
        try:
            yt_pack = export_youtube_pack(
                final, info['audio_paths'], info['audio_lengths'],
                visual_source=info['video_paths'][0] if info['video_paths'] else final,
            )
        except (OSError, ValueError, RuntimeError):
            yt_pack = None
    if ledger is not None:
        try:
            ledger.mark_done(str(final.name), str(final), {'duration': ad, 'size_bytes': final.stat().st_size, 'waveform': options.waveform_style})
        except OSError as exc:
            _logger.debug('ResumeLedger mark_done skipped: %s', exc)
    if progress: progress(100,100,'Hoàn thành')
    size_report=None if budget is None else dict(budget, retry=budget_retry, clips=target_decisions, measured_mb=final.stat().st_size/1e6, estimated_full_mb=estimated_full_bytes/1e6, met=None if preview_seconds is not None else final.stat().st_size<=budget['target_mb']*1000000)
    return {'hw_accel': options.hw_accel, 'resume_ledger': str(recovery_root / 'resume_ledger.json') if preview_seconds is None else None, 'waveform_style': options.waveform_style, 'waveform_color': options.waveform_color, 'waveform_position': options.waveform_position, 'youtube_pack': yt_pack, 'slideshow_modes': slideshow_modes, 'sample_identity': {**info['identities'], **_snapshot([final])} if preview_seconds is not None else None, 'mux_recovered':mux_recovered,'output_quality':quality,'music_cycle':music_cycle,'mastering':mastering,'music_mixed':bool(info['music_path']),'audio_cache_hits':audio_cache_hits,'direct_chapters':direct_chapters,'direct_pcm_bytes':direct_pcm_bytes,'cycle_cache_hits':cache_hits,'unified_compression':unified,'target_size':size_report,'path':str(final),'duration':ad,'video_duration':vd,'cycle_seconds':actual_cycle,'size_bytes':final.stat().st_size,'preview':preview_seconds is not None,'audio_count':len(info['audio_paths']),'estimated_full_bytes':estimated_full_bytes,'estimate_full_cycle':done+1/options.fps>=info['cycle_seconds'],'compression':compression,'codec':options.codec,'codec_decision':codec_decision,'fps':options.fps,'fps_decision':fps_decision}
