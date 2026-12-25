"""Bounded, punctuation-only alternate synthesis for content recovery."""
import re
from pathlib import Path
from tempfile import TemporaryDirectory


def repair_parts(text, row):
    # Only explicit sentence/semicolon boundaries with whitespace. No splitting
    # numbers, abbreviations (require long clauses), or rewriting the input.
    if not 120 <= len(text) <= 900 or not set(row.get('review_reasons', ())) & {'unexpected_repetition', 'net_deficit', 'net_excess'}:
        return (text,)
    cuts = [m.start() for m in re.finditer(r'(?<=[!?;。！？；])\s+', text)
            if 45 <= m.start() <= len(text)-45]
    if not cuts:
        return (text,)
    cut = min(cuts, key=lambda n: abs(2*n-len(text)))
    return text[:cut], text[cut:]


def repair_plan(texts, rows, selected, limit=20):
    """Reserve one native call per selected row; spend only spare capacity."""
    plan = {i: (texts[i],) for i in selected}
    spare = max(0, limit-len(selected))
    from .speech_verification import recovery_priority
    for i in sorted(selected, key=lambda i: recovery_priority(rows[i], i)):
        if not spare:
            break
        parts = repair_parts(texts[i], rows[i])
        if len(parts)==2:
            plan[i] = parts
            spare -= 1
    return plan


def _boundary_pcm(path, *, trailing):
    """Inspect at most two seconds of PCM16 digital silence at one edge."""
    import wave
    try:
        with wave.open(str(path), 'rb') as f:
            rate, channels = f.getframerate(), f.getnchannels()
            if f.getsampwidth()!=2 or channels not in (1, 2) or not 8000<=rate<=192000:
                return None
            count = min(f.getnframes(), 2*rate)
            if trailing:
                f.setpos(f.getnframes()-count)
            data = f.readframes(count)
            if len(data)!=count*channels*2:
                return None
            stripped = data.rstrip(b'\0') if trailing else data.lstrip(b'\0')
            return rate, channels, (len(data)-len(stripped))//(channels*2), f.getnframes()
    except (OSError, EOFError, wave.Error):
        return None


def _trim_pcm_edge(source, target, *, leading=0, trailing=0, cancel=None):
    import wave
    with wave.open(str(source), 'rb') as src, wave.open(str(target), 'wb') as dst:
        dst.setparams(src.getparams())
        src.setpos(leading)
        remaining = src.getnframes()-leading-trailing
        if remaining<=0:
            raise ValueError('Không còn mẫu audio sau xử lý điểm ghép')
        while remaining:
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Đã hủy phục hồi TTS')
            n=min(remaining, 65536)
            data=src.readframes(n)
            if len(data)!=n*src.getnchannels()*src.getsampwidth():
                raise ValueError('Audio phục hồi thiếu mẫu PCM')
            dst.writeframesraw(data)
            remaining-=n


def prepare_repair_join(paths, directory, *, cancel=None):
    """Trim only digital-zero padding at a compatible two-clause join.

    Preserve outer edges, nonzero samples and at least 350 ms of join padding.
    Avoid modifying natural low-level speech or noise; unsupported formats pass through.
    """
    if len(paths)!=2:
        return paths
    a=_boundary_pcm(paths[0], trailing=True)
    b=_boundary_pcm(paths[1], trailing=False)
    if a is None or b is None or a[:2]!=b[:2]:
        return paths
    rate=a[0]
    total=a[2]+b[2]
    if total<=int(.6*rate):
        return paths
    excess=total-int(.35*rate)
    # Never remove an entire clause, even with malformed or silent input.
    left=min(a[2], a[3]-1, excess*a[2]//total)
    right=min(b[2], b[3]-1, excess-left)
    result=list(paths)
    for i, trim in enumerate((left,right)):
        if trim>0:
            target=Path(directory)/f'join-{i}.wav'
            _trim_pcm_edge(paths[i], target, trailing=trim if i==0 else 0,
                           leading=trim if i==1 else 0, cancel=cancel)
            result[i]=target
    return result


def synthesize_repair(parts, destination, synthesize, *, cancel=None):
    if len(parts)==1:
        synthesize(parts[0], destination)
        return
    from .narration_content_cache import acceptable_raw_audio
    from .audio_tools import concat_audio
    with TemporaryDirectory(prefix='tts-clause-repair-', dir=Path(destination).parent) as td:
        paths=[]
        for i, part in enumerate(parts):
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Đã hủy phục hồi TTS')
            p=Path(td)/f'{i}.wav'
            synthesize(part, p)
            if not acceptable_raw_audio(p, cancel=cancel):
                raise ValueError('Đoạn phục hồi không có tín hiệu hợp lệ')
            paths.append(p)
        concat_audio(prepare_repair_join(paths, td, cancel=cancel), str(destination), cancel=cancel)
