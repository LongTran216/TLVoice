"""Local single-track editing and opt-in cloud lyric drafting."""
import math
from pathlib import Path
from .audio_tools import audio_duration, _CODECS, _staged_audio, _run_ffmpeg


def waveform(source, bins=240):
    import soundfile as sf
    import numpy as np
    if not 16 <= bins <= 2048: raise ValueError('Số cột waveform không hợp lệ')
    with sf.SoundFile(str(source)) as f:
        total=len(f); rate=f.samplerate
        if total<=0: raise ValueError('Audio trống')
        peaks=[]
        for i in range(min(bins,total)):
            end=(i+1)*total//min(bins,total)
            peak=0.
            while f.tell()<end:
                a=f.read(min(65536,end-f.tell()),dtype='float32',always_2d=True)
                if not len(a): raise ValueError('Audio bị cắt cụt')
                peak=max(peak,float(np.max(np.abs(a))))
            peaks.append(min(1.,peak))
    return {'seconds':total/rate,'peaks':peaks,'source':str(Path(source).resolve())}


def edit_music(source, output, start=0., end=None, gain_db=0., fade_in=0., fade_out=0., normalize=False, *, cancel=None):
    source=Path(source); target=Path(output)
    duration=audio_duration(source); end=duration if end is None else float(end)
    start,gain_db,fade_in,fade_out=map(float,(start,gain_db,fade_in,fade_out))
    if not all(map(math.isfinite,(duration,start,end,gain_db,fade_in,fade_out))) or not 0<=start<end<=duration+.01 or not -30<=gain_db<=12 or min(fade_in,fade_out)<0 or fade_in+fade_out>end-start:
        raise ValueError('Khoảng cắt, gain hoặc fade không hợp lệ')
    if target.suffix.lower() not in ('.wav','.mp3','.flac'):raise ValueError('Chỉ xuất WAV, MP3, FLAC')
    length=end-start
    filters=[f'volume={gain_db:.3f}dB']
    if normalize: filters.append('loudnorm=I=-16:TP=-1.5:LRA=11')
    if fade_in:filters.append(f'afade=t=in:st=0:d={fade_in:.6f}')
    if fade_out:filters.append(f'afade=t=out:st={length-fade_out:.6f}:d={fade_out:.6f}')
    filters.append('alimiter=limit=0.841395:level=false:latency=true')
    with _staged_audio(target,[source],cancel=cancel) as staged:
        _run_ffmpeg(['-ss',f'{start:.6f}','-i',source,'-t',f'{length:.6f}','-map','0:a:0','-vn','-af',','.join(filters),'-ar','48000',*_CODECS[target.suffix.lower()],staged],cancel=cancel)
        if abs(audio_duration(staged)-length)>.15:raise RuntimeError('Sai thời lượng đầu ra')
    return str(target)


def draft_lyrics(brief, language, seconds, api_key, model):
    from .subtitle_ai import _gemini_generate
    from .gemini_adaptive import generation_options
    if not brief.strip() or not 15<=seconds:raise ValueError('Nhập chủ đề và thời lượng hợp lệ')
    prompt=f'Sáng tác lời bài hát mới, ngôn ngữ {language}, thời lượng khoảng {seconds} giây. Chủ đề: {brief[:2000]}. Chỉ trả lời bài hát, chia [Verse], [Chorus], [Bridge] nếu phù hợp, không giải thích. Giữ mật độ lời tự nhiên.'
    result=_gemini_generate({'contents':[{'parts':[{'text':prompt}]}],'generationConfig':generation_options(model,4096)},api_key,model)
    return result.strip()
