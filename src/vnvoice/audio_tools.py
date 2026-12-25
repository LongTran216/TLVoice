from .runtime_diagnostics import find_executable, require_executable
from pathlib import Path
import subprocess, shutil, wave, contextlib, os, tempfile, math, json

_CODECS={'.mp3':['-c:a','libmp3lame','-q:a','3'],'.wav':['-c:a','pcm_s16le'],'.flac':['-c:a','flac'],'.ogg':['-c:a','libvorbis','-q:a','5']}

@contextlib.contextmanager
def _staged_audio(output, sources, *, cancel=None):
    from .media_integrity import source_signature, source_unchanged
    sources = list(sources)
    _check_cancel(cancel)
    target = Path(output)
    if any(Path(src).resolve() == target.resolve() or
           (target.exists() and Path(src).samefile(target)) for src in sources):
        raise ValueError("File đầu vào và đầu ra phải khác nhau.")
    stamps = [source_signature(src) for src in sources]
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".vnvoice-audio-", dir=target.parent) as td:
        staged = Path(td) / ("output" + target.suffix)
        yield staged
        if not staged.is_file() or staged.stat().st_size == 0:
            raise RuntimeError("Âm thanh đầu ra không hợp lệ.")
        duration = audio_duration(staged)
        if not math.isfinite(duration) or duration <= 0:
            raise RuntimeError("Âm thanh đầu ra không hợp lệ.")
        _check_cancel(cancel)
        if not all(source_unchanged(src, stamp) for src, stamp in zip(sources, stamps)):
            raise RuntimeError("Nguồn âm thanh đã thay đổi; giữ nguyên file đích.")
        os.replace(staged, target)

def ffmpeg_available():
    return find_executable('ffmpeg') is not None

def _check_cancel(cancel):
    if cancel is not None and cancel.is_set():
        raise InterruptedError("Đã hủy xử lý âm thanh")

def _run_ffmpeg(args, *, cancel=None):
    if not ffmpeg_available():
        raise RuntimeError('Tác vụ này cần FFmpeg. Cài FFmpeg và thêm vào PATH.')
    _check_cancel(cancel)
    cmd=[require_executable('ffmpeg'),'-nostdin','-hide_banner','-loglevel','error','-y',*map(str,args)]
    with tempfile.TemporaryFile() as log:
        with subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=log, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as proc:
            try:
                while proc.poll() is None:
                    if cancel is None:
                        proc.wait(); break
                    if cancel.wait(.15): _check_cancel(cancel)
                _check_cancel(cancel)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try: proc.wait(timeout=3)
                    except subprocess.TimeoutExpired: proc.kill(); proc.wait()
            from .media_decode_diagnostics import inspect_log, reject_incomplete_source
            detail = inspect_log(log, lambda: _check_cancel(cancel))
            reject_incomplete_source(detail)
            if proc.returncode:
                raise RuntimeError('FFmpeg: '+detail[-1800:])

def _audio_info(path):
    """Return duration, sample rate, channels; FFprobe fallback for AAC/MP4."""
    p=Path(path)
    if p.suffix.lower()=='.wav':
        try:
            with wave.open(str(p),'rb') as f:
                frames=f.getnframes()
                if frames <= 0: return 0., f.getframerate(), f.getnchannels()
                f.setpos(frames-1)
                if len(f.readframes(1)) != f.getsampwidth()*f.getnchannels():
                    raise ValueError('WAV bị cắt cụt: '+str(p))
                return frames/f.getframerate(), f.getframerate(), f.getnchannels()
        except wave.Error:
            pass  # float and extensible WAV: libsndfile below
    try:
        import soundfile as sf
        info=sf.info(str(p))
        if p.suffix.lower()=='.wav' and info.frames>0:
            with sf.SoundFile(str(p)) as f:
                f.seek(info.frames-1)
                if len(f.read(1))!=1: raise ValueError('WAV bị cắt cụt: '+str(p))
        return info.duration, info.samplerate, info.channels
    except ValueError:
        raise
    except Exception:
        result=subprocess.run([require_executable('ffprobe'),'-v','error','-select_streams','a:0','-show_entries','stream=duration,sample_rate,channels:format=duration','-of','json',str(p)],capture_output=True,text=True,check=True,timeout=30,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        data=json.loads(result.stdout)
        streams=data.get('streams',[])
        if not streams: raise ValueError('Không tìm thấy track âm thanh')
        stream=streams[0]
        duration=stream.get('duration')
        if duration in (None,'N/A'): duration=data.get('format',{}).get('duration',0)
        return float(duration),int(stream['sample_rate']),int(stream['channels'])


def audio_duration(path):
    return _audio_info(path)[0]


def _concat_wave(inputs,output, *, cancel=None):
    params=None
    with wave.open(str(output),'wb') as dst:
        for src in inputs:
            with wave.open(str(src),'rb') as wav:
                signature=(wav.getnchannels(),wav.getsampwidth(),wav.getframerate(),wav.getcomptype())
                if params is None:
                    params=signature
                    dst.setnchannels(signature[0]);dst.setsampwidth(signature[1]);dst.setframerate(signature[2]);dst.setcomptype(signature[3],wav.getcompname())
                elif signature!=params:
                    raise ValueError('Các WAV không cùng sample rate/kênh/bit depth. Cài FFmpeg để ghép tự động.')
                remaining = wav.getnframes()
                frame_bytes = signature[0]*signature[1]
                while remaining:
                    _check_cancel(cancel)
                    count = min(65536, remaining)
                    data=wav.readframes(count)
                    if len(data) != count*frame_bytes:
                        raise ValueError("WAV bị cắt cụt: "+str(src))
                    dst.writeframesraw(data)
                    remaining -= count

def concat_audio(inputs, output, *, speed=1.0, cancel=None):
    _check_cancel(cancel)
    inputs = list(inputs)
    if not inputs:raise ValueError('Danh sách âm thanh trống.')
    for path in inputs:
        if not Path(path).is_file():raise FileNotFoundError(str(path))
    if not 0.5<=float(speed)<=2.0:raise ValueError('Tốc độ phải từ 0.5 đến 2.0.')
    target=Path(output);target.parent.mkdir(parents=True,exist_ok=True)
    from .media_integrity import source_signature, source_unchanged
    initial_stamps = [source_signature(x) for x in inputs]
    # Scope reuse to this export only; preserve every occurrence in the output.
    probed = {}
    infos = []
    for source, stamp in zip(inputs, initial_stamps):
        _check_cancel(cancel)
        key = (str(source), stamp)
        if key not in probed:
            probed[key] = _audio_info(source)
        infos.append(probed[key])
    durations = [info[0] for info in infos]
    def check_sources():
        if not all(source_unchanged(x, stamp) for x, stamp in zip(inputs, initial_stamps)):
            raise RuntimeError("Nguồn âm thanh đã thay đổi; giữ nguyên file đích.")
    check_sources()
    if any(not math.isfinite(d) or d<=0 for d in durations): raise ValueError('Thời lượng âm thanh nguồn không hợp lệ')
    if not ffmpeg_available():
        if target.suffix.lower()!='.wav': raise RuntimeError('Xuất định dạng khác WAV cần FFmpeg.')
        if float(speed)!=1.0:raise RuntimeError('Thay đổi tốc độ cần FFmpeg.')
        if not all(Path(x).suffix.lower()=='.wav' for x in inputs):raise RuntimeError('Ghép định dạng khác WAV cần FFmpeg.')
        with _staged_audio(target, inputs, cancel=cancel) as staged:
            _concat_wave(inputs,staged, cancel=cancel)
            check_sources()
        return str(target)
    # Decode heterogeneous codecs/rates to common PCM first. FFmpeg concat demuxer
    # alone requires identical stream parameters and can distort mixed-rate inputs.
    if target.suffix.lower() not in _CODECS: raise ValueError('Chỉ hỗ trợ WAV, MP3, FLAC, OGG.')
    def signature(path):
        try:
            if Path(path).suffix.lower() != '.wav': return None
            with wave.open(str(path),'rb') as f:
                return (f.getframerate(),f.getnchannels(),f.getsampwidth(),f.getcomptype())
        except (OSError, wave.Error, EOFError): return None
    signature_cache = {}
    signatures = []
    for source, stamp in zip(inputs, initial_stamps):
        _check_cancel(cancel)
        key = (str(source), stamp)
        if key not in signature_cache:
            signature_cache[key] = signature(source)
        signatures.append(signature_cache[key])
    homogeneous=bool(signatures[0] and all(x==signatures[0] for x in signatures))
    expected=sum(durations)/float(speed)
    if not math.isfinite(expected) or expected<=0: raise ValueError('Thời lượng âm thanh nguồn không hợp lệ')
    with _staged_audio(target, inputs, cancel=cancel) as staged:
        if homogeneous and float(speed)==1.0 and signatures[0][2]==2 and target.suffix.lower()=='.wav':
            _concat_wave(inputs, staged, cancel=cancel)
            if abs(audio_duration(staged)-expected)>0.001: raise RuntimeError('Ghép PCM không đủ mẫu')
            check_sources()
            return str(target)
        with tempfile.TemporaryDirectory(prefix='vnvoice-concat-', dir=target.parent) as td:
            if homogeneous:
                compatible=inputs
            else:
                _, rate, channels=infos[0]
                if not 8000<=rate<=192000 or not 1<=channels<=8: raise ValueError('Thông số audio nguồn không phù hợp')
                compatible=[]
                converted = {}
                for i,source in enumerate(inputs):
                    _check_cancel(cancel)
                    # Reuse exact PCM16 mono/stereo WAV only.
                    if channels <= 2 and signatures[i] == (rate,channels,2,"NONE"):
                        compatible.append(source)
                        continue
                    key = (str(source), initial_stamps[i])
                    if key not in converted:
                        pcm=Path(td)/f'pcm_{i:06d}.wav'
                        _run_ffmpeg(['-i',source,'-map','0:a:0','-vn','-ar',rate,'-ac',channels,'-c:a','pcm_s16le',pcm], cancel=cancel)
                        converted[key] = pcm
                    compatible.append(converted[key])
                # All mixed inputs now have identical PCM16 parameters. For
                # unity-speed WAV, stream them directly without a final FFmpeg
                # process. Keep multichannel on the existing FFmpeg path to
                # preserve channel-layout metadata.
                if channels <= 2 and float(speed)==1.0 and target.suffix.lower()=='.wav':
                    _concat_wave(compatible, staged, cancel=cancel)
                    if abs(audio_duration(staged)-expected)>max(.15,.002*expected):
                        raise RuntimeError('Thời lượng ghép audio sai lệch; giữ nguyên file đích')
                    check_sources()
                    return str(target)
            manifest=Path(td)/'inputs.txt'
            manifest.write_text(''.join('file '+chr(39)+str(Path(x).resolve()).replace(chr(39),chr(39)+chr(92)+chr(39)+chr(39))+chr(39)+'\n' for x in compatible),encoding='utf-8')
            args=['-f','concat','-safe','0','-i',manifest,'-vn']
            if speed!=1.0: args+=['-af',f'atempo={float(speed):.4f}']
            _run_ffmpeg([*args,*_CODECS[target.suffix.lower()],staged], cancel=cancel)
            # Lossy codecs and atempo may introduce small padding/rounding errors.
            tolerance=max(.15, .05*expected if speed!=1.0 else .002*expected)
            if abs(audio_duration(staged)-expected)>tolerance:
                raise RuntimeError('Thời lượng ghép audio sai lệch; giữ nguyên file đích')
            check_sources()
    return str(target)

def transcode_audio(source,output, *, cancel=None):
    target=Path(output);target.parent.mkdir(parents=True,exist_ok=True)
    codecs=_CODECS
    if target.suffix.lower() not in codecs:raise ValueError('Chỉ hỗ trợ WAV, MP3, FLAC, OGG.')
    with _staged_audio(target, [source], cancel=cancel) as staged:
        _run_ffmpeg(['-i',source,'-vn',*codecs[target.suffix.lower()],staged], cancel=cancel)
    return str(target)

def normalize_audio(input_path,output_path, *, cancel=None):
    target=Path(output_path);target.parent.mkdir(parents=True,exist_ok=True)
    if Path(input_path).resolve()==target.resolve():raise ValueError('File đầu vào và đầu ra phải khác nhau.')
    if target.suffix.lower() not in _CODECS: raise ValueError('Chỉ hỗ trợ WAV, MP3, FLAC, OGG.')
    with _staged_audio(target, [input_path], cancel=cancel) as staged:
        _run_ffmpeg(['-i',input_path,'-af','loudnorm',*_CODECS[target.suffix.lower()],staged], cancel=cancel)
    return str(target)
