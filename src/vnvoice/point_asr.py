"""Bounded, seek-first recognition for an explicit original-language dialogue window."""
import json
import math
import subprocess
import tempfile
import wave
from pathlib import Path
from time import perf_counter

from .resource_runtime import coordinated_model
from .speech_first import RATE, check, transcribe, union


class PointReview(list):
    pass


def _command(args, cancel, timeout=30):
    """Small subprocess output, cancellable even during probe/seek."""
    from .media_decode_diagnostics import inspect_log, reject_incomplete_source
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        proc = subprocess.Popen(args, stdout=out, stderr=err,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        started = perf_counter()
        try:
            while True:
                check(cancel)
                if perf_counter()-started > timeout:
                    raise TimeoutError('Trích âm thanh tại điểm vượt thời gian')
                try:
                    code = proc.wait(timeout=.1)
                    break
                except subprocess.TimeoutExpired:
                    pass
            diagnostic = inspect_log(err, lambda: check(cancel))
            reject_incomplete_source(diagnostic)
            if code or diagnostic.strip():
                raise ValueError('Không thể trích vùng chính xác: '+diagnostic[-500:])
            out.seek(0)
            data = out.read(65537)
            if len(data)>65536: raise ValueError('Metadata vượt giới hạn')
            return data
        finally:
            if proc.poll() is None:
                proc.kill(); proc.wait()


def _seek_eligible(meta, end_ms):
    """Only regular, zero-origin audio timelines; uncertain formats use legacy PCM."""
    try:
        fmt=meta['format']; stream=meta['streams'][0]
        formats=set(fmt['format_name'].split(','))
        if not formats.intersection({'mov','mp4','wav','flac','matroska','webm'}): return False
        if stream['codec_name'] not in {'aac','pcm_s16le','pcm_s24le','pcm_f32le','flac'}: return False
        starts=[float(fmt['start_time']),float(stream['start_time'])] if 'wav' not in formats else [float(fmt.get('start_time',0)),float(stream.get('start_time',0))]
        duration=float(stream.get('duration',fmt['duration']))
        return all(math.isfinite(x) and abs(x)<=.001 for x in starts) and math.isfinite(duration) and duration*1000>=end_ms+20
    except (KeyError, IndexError, TypeError, ValueError, OverflowError):
        return False


def _read_pcm(path):
    with wave.open(str(path),'rb') as f:
        if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(RATE,1,2): raise ValueError('PCM không hợp lệ')
        n=f.getnframes(); data=f.readframes(n)
        if len(data)!=2*n: raise ValueError('PCM bị cắt cụt')
        return data


def prepare_point_audio(source, target, a, b, *, checkpoint_dir=None, cancel=None):
    from .runtime_diagnostics import require_executable
    from .decoded_audio_cache import prepare_audio, source_signature, source_unchanged
    from .media_integrity import ensure_distinct_audio_target
    from .resource_runtime import cpu_budget
    check(cancel); stamp=source_signature(source)
    target=Path(target); ensure_distinct_audio_target(source,target)
    expected=(b-a)*16
    route='seek'; reason=''
    # Decode with one second of real preroll, then trim by sample count after
    # resampling. Never pad a short read or silently stretch timestamps.
    with tempfile.TemporaryDirectory(prefix='vnvoice_point_pcm_',dir=target.parent) as tmp:
        local=Path(tmp)/'local.wav'
        try:
            meta=json.loads(_command([require_executable('ffprobe'),'-v','error','-select_streams','a:0','-show_entries','format=format_name,start_time,duration:stream=codec_name,start_time,duration','-of','json',str(source)],cancel))
            if not _seek_eligible(meta,b): raise ValueError('Mốc hoặc định dạng âm thanh cần đường giải mã đầy đủ')
            lo=max(0,a-1000); skip=(a-lo)*16
            filters=f'aresample=16000:async=1:first_pts=0,atrim=start_sample={skip}:end_sample={skip+expected},asetpts=PTS-STARTPTS'
            _command([require_executable('ffmpeg'),'-nostdin','-hide_banner','-loglevel','error','-xerror','-y','-threads',str(cpu_budget(2)),'-filter_threads','1','-ss',f'{lo/1000:.3f}','-t',f'{(b-lo+100)/1000:.3f}','-i',str(source),'-map','0:a:0','-vn','-sn','-dn','-af',filters,'-ac','1','-ar','16000','-c:a','pcm_s16le',str(local)],cancel)
            data=_read_pcm(local)
            if len(data)!=expected*2: raise ValueError('Số mẫu vùng không khớp')
        except InterruptedError: raise
        except (OSError, ValueError, TimeoutError, wave.Error, EOFError) as exc:
            route='full_fallback'; reason=str(exc)[:250]
            check(cancel)
            if not source_unchanged(source,stamp): raise RuntimeError('Nguồn đã thay đổi.')
            full=Path(tmp)/'full.wav'
            decode=prepare_audio(source,full,checkpoint_dir=checkpoint_dir,cancel=cancel)
            if isinstance(decode,dict) and decode.get('recovered'): raise RuntimeError('Âm thanh AAC lỗi; hãy dùng công cụ Tương thích âm thanh trước khi nhận dạng.')
            with wave.open(str(full),'rb') as f:
                if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(RATE,1,2): raise ValueError('PCM không hợp lệ')
                start=min(a*16,f.getnframes()); count=min(expected,f.getnframes()-start)
                f.setpos(start); data=f.readframes(count)
                if len(data)!=count*2: raise ValueError('PCM bị cắt cụt')
        check(cancel)
        if not source_unchanged(source,stamp): raise RuntimeError('Nguồn đã thay đổi.')
        with wave.open(str(target),'wb') as f:
            f.setparams((1,2,RATE,0,'NONE','')); f.writeframes(data)
    return {'decode':route,'fallback_reason':reason,'pcm_seconds':len(data)/2/RATE}


def residual_window(audio, rows, cancel=None, detector=None):
    """One uncovered VAD island, no VAD gating of original user-requested audio."""
    if detector is None:
        from faster_whisper.vad import VadOptions,get_speech_timestamps
        from .speech_evidence import detect_spans
        def detector(x):
            return detect_spans(get_speech_timestamps,x,VadOptions(threshold=.35,min_speech_duration_ms=180,min_silence_duration_ms=180,speech_pad_ms=0),RATE,cancel=cancel)
    check(cancel)
    spans=union((max(0,a),min(len(audio),b)) for a,b in detector(audio) if 0<=a<b<=len(audio))
    # Exclude primary cue coverage plus a 120 ms guard against word repeats.
    covered=union((max(0,c.start_ms*16-1920),min(len(audio),c.end_ms*16+1920)) for c in rows)
    from .speech_first import subtract_coverage
    candidates=subtract_coverage(spans,covered,5600)
    if not candidates: return None
    lo,hi=max(candidates,key=lambda p:(p[1]-p[0],-p[0]))
    # Round inward to whole milliseconds; no context outside the free island.
    return ((lo+15)//16, min(hi//16,(lo+15)//16+6000))


@coordinated_model
def recognize_point(source,a,b,language,model_size,beam=5,checkpoint_dir=None,*,progress=None,cancel=None):
    from .decoded_audio_cache import source_signature,source_unchanged
    from .model_manager import inspect_model
    from .adaptive_asr import policy
    from .region_asr import _LazyRegionModel
    from .dialogue_recovery import timed_rows,retry_empty_region
    from .video_tools import Cue
    import numpy as np
    if not isinstance(a,int) or not isinstance(b,int) or not 0<=a<b or not 200<=b-a<=25000: raise ValueError('Vùng tại điểm phải từ 0,2 đến 25 giây.')
    check(cancel); identity=source_signature(source); started=perf_counter()
    result=PointReview(); report={'calls':0,'residual_calls':0,'recovered':0}
    result.point_report=report
    def notify(n,msg):
        if progress: progress(n,100,msg)
    notify(0,'Chuẩn bị âm thanh tại điểm')
    with tempfile.TemporaryDirectory(prefix='vnvoice_point_asr_') as tmp:
        wav=Path(tmp)/'point.wav'; report.update(prepare_point_audio(source,wav,a,b,checkpoint_dir=checkpoint_dir,cancel=cancel))
        report['decode_seconds']=perf_counter()-started
        audio=np.frombuffer(_read_pcm(wav),dtype='<i2').astype(np.float32)/32768
        end=min(b-a,len(audio)//16)
        if end>=200 and np.any(audio):
            info=inspect_model(model_size)
            if not info['ready']: raise RuntimeError('Model Whisper chưa sẵn sàng.')
            opts=policy('manual',model_size,beam)
            from .asr_checkpoint import prune_cache
            from .regional_acoustic_evidence import folder_for, retry_region
            folder = folder_for(checkpoint_dir, wav, info['path'], language, opts, cancel)
            report['cache_hits']=0
            lazy=_LazyRegionModel(info['path'],opts['cpu_threads']); success=False
            def retry(lo,hi,detected):
                return retry_region(folder,lazy,audio[lo*16:hi*16],lo,hi,detected,opts,end/1000,cancel,report,retry=retry_empty_region)
            try:
                notify(25,'Nhận dạng lời thoại gốc tại điểm')
                acoustic={}
                rows,detected=transcribe(lazy,wav,[(0,end*16)],language,opts,{},cancel,checkpoint_folder=folder,acoustic_report=acoustic,prepared_chunk=audio[:end*16],cache_empty=False)
                report['prepared_chunk_hits']=acoustic.get('prepared_chunk_hits',0)
                hits=acoustic.get('cached_chunks',0)
                report['cache_hits']+=hits
                report['calls']+=1-hits
                cues=timed_rows(rows,0,end)
                if not cues:
                    notify(70,'Chưa ra chữ · thử một lượt âm học')
                    cues=timed_rows(retry(0,end,detected),0,end)
                    report['recovered']=len(cues)
                    report['review_keys']=[(c.start_ms+a,c.end_ms+a,c.text) for c in cues]
                else:
                    notify(70,'Kiểm tra lời nói có thể bị bỏ sót')
                    try: gap=residual_window(audio[:end*16],cues,cancel)
                    except (ImportError,RuntimeError,ValueError) as exc:
                        gap=None; report['vad_warning']=str(exc)[:180]
                    if gap and gap[1]-gap[0]>=350:
                        lo,hi=gap; before=report['calls']
                        extra=timed_rows(retry(lo,hi,detected),lo,hi)
                        report['residual_calls']=report['calls']-before
                        extra=[c for c in extra if not any(c.start_ms<x.end_ms and x.start_ms<c.end_ms for x in cues)]
                        report['recovered']=len(extra)
                        report['review_keys']=[(c.start_ms+a,c.end_ms+a,c.text) for c in extra]
                        cues=sorted(cues+extra,key=lambda c:c.start_ms)
                result.extend(Cue(c.start_ms+a,c.end_ms+a,c.text) for c in cues)
                check(cancel)
                if not source_unchanged(source,identity): raise RuntimeError('Nguồn đã thay đổi.')
                success=True
                if folder is not None: prune_cache(checkpoint_dir,folder)
            finally: lazy.close(retain=success)
        else: report['silent']=not np.any(audio)
    check(cancel)
    if not source_unchanged(source,identity): raise RuntimeError('Nguồn đã thay đổi.')
    report['elapsed_seconds']=perf_counter()-started
    notify(100,'Hoàn tất nhận dạng tại điểm · cần duyệt')
    return result
