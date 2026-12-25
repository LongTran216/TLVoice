"""Timestamp-locked subtitle dubbing. Never extend narration beyond video timeline."""
from __future__ import annotations
from pathlib import Path
import math
import os
import subprocess
import tempfile
from time import perf_counter
from .runtime_diagnostics import require_executable


def check_cancel(cancel):
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Đã dừng lồng tiếng')


def occupied_mix_peak(track, spans, block_frames, cancel=None):
    """Scan the union of written ranges; untouched samples are exactly zero."""
    import numpy as np
    peak = 0.0
    scanned = 0
    end = 0
    for a, b in sorted(spans):
        check_cancel(cancel)
        a = max(a, end)
        if b <= a:
            continue
        for pos in range(a, b, block_frames):
            check_cancel(cancel)
            block = track[pos:min(b, pos + block_frames)]
            peak = max(peak, float(np.max(np.abs(block))))
            scanned += len(block)
        end = b
    return peak, scanned


def sparse_output_blocks(track, spans, frames, block_frames, gain, cancel=None):
    """Emit written spans and explicit silence; never read unwritten mapped bytes."""
    import numpy as np
    silence = np.zeros(min(frames, block_frames), dtype=np.float32)
    cursor = 0
    for a, b in (*spans, (frames, frames)):
        if not cursor <= a <= b <= frames:
            raise ValueError('Invalid disjoint PCM spans')
        while cursor < a:
            check_cancel(cancel)
            n = min(a-cursor, block_frames)
            yield silence[:n]
            cursor += n
        while cursor < b:
            check_cancel(cancel)
            end = min(b, cursor+block_frames)
            block = track[cursor:end]
            yield block if gain == 1.0 else block * gain
            cursor = end


class CompactPCMSpool:
    """Sequential float32 storage for non-overlapping, ordered audio spans."""
    def __init__(self, path):
        self.file = open(path, 'w+b')
        self.frames = 0

    def append(self, data):
        import numpy as np
        raw = np.asarray(data, dtype='<f4').tobytes()
        if self.file.write(raw) != len(raw):
            raise OSError('Incomplete PCM spool write')
        self.frames += len(data)

    def blocks(self, spans, frames, block_frames, gain, cancel=None):
        import numpy as np
        self.file.seek(0)
        cursor = consumed = 0
        silence = np.zeros(min(frames, block_frames), dtype=np.float32)
        from itertools import chain
        for a, b in chain(spans, ((frames, frames),)):
            if not cursor <= a <= b <= frames:
                raise ValueError('Invalid disjoint PCM spans')
            while cursor < a:
                check_cancel(cancel)
                n = min(a-cursor, block_frames)
                yield silence[:n]
                cursor += n
            while cursor < b:
                check_cancel(cancel)
                n = min(b-cursor, block_frames)
                raw = self.file.read(n*4)
                if len(raw) != n*4:
                    raise OSError('Incomplete PCM spool read')
                block = np.frombuffer(raw, dtype='<f4')
                yield block if gain == 1.0 else block * gain
                cursor += n
                consumed += n
        if consumed != self.frames or self.file.read(1):
            raise ValueError('PCM spool length does not match spans')

    def close(self):
        self.file.close()


def run_audio_filter(source, target, tempo, rate, cancel=None):
    """Normalize atomically; bypass tempo DSP for already compatible PCM.

    Exact unity speed must not pass through atempo, which may change the
    number of samples even at 1.0. Preserve existing output on failure.
    """
    import soundfile as sf
    from .media_integrity import source_signature, source_unchanged
    check_cancel(cancel)
    chain = atempo_chain(tempo)
    source, target = Path(source), Path(target)
    stamp = source_signature(source)
    fd, name = tempfile.mkstemp(suffix='.partial.wav', dir=target.parent)
    os.close(fd)
    pending = Path(name)
    try:
        direct = False
        if tempo == 1.0:
            try:
                info = sf.info(str(source))
                direct = (info.format == 'WAV' and info.subtype == 'PCM_16'
                          and info.channels == 1 and info.samplerate == rate and info.frames > 0)
            except (OSError, RuntimeError):
                pass
        if direct:
            with source.open('rb') as inp, pending.open('wb') as out:
                while True:
                    check_cancel(cancel)
                    block = inp.read(1024*1024)
                    if not block: break
                    out.write(block)
            if pending.stat().st_size != stamp[3]:
                raise RuntimeError('Audio thay đổi khi sao chép')
        else:
            args = [require_executable('ffmpeg'), '-hide_banner', '-loglevel', 'error', '-nostdin', '-y',
                    '-i', str(source)]
            if tempo != 1.0:
                args += ['-af', chain]
            args += ['-ar', str(rate), '-ac', '1', '-c:a', 'pcm_s16le', str(pending)]
            flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            with tempfile.TemporaryFile() as log:
                proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=log, creationflags=flags)
                try:
                    while True:
                        check_cancel(cancel)
                        try:
                            code = proc.wait(timeout=.15)
                            break
                        except subprocess.TimeoutExpired:
                            pass
                    check_cancel(cancel)
                    if code:
                        log.seek(max(0, log.tell()-2400))
                        raise RuntimeError('FFmpeg: '+log.read().decode('utf-8', 'replace'))
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait()
        check_cancel(cancel)
        if not source_unchanged(source, stamp):
            raise RuntimeError('Audio nguồn đã thay đổi khi chuẩn hóa')
        os.replace(pending, target)
    finally:
        pending.unlink(missing_ok=True)


def normalize_owned_voice(source, target, tempo, rate, cancel=None):
    """Consume only a freshly synthesized private temporary WAV.

    Compatible PCM can be renamed without copying; validate decoded samples
    before publishing. Public normalization retains its non-destructive API.
    """
    import soundfile as sf
    from .media_integrity import source_signature, source_unchanged
    source, target = Path(source), Path(target)
    check_cancel(cancel)
    if tempo == 1.0 and source.parent == target.parent and source != target and not source.is_symlink():
        stamp = source_signature(source)
        try:
            info = sf.info(str(source))
            direct = (info.format == 'WAV' and info.subtype == 'PCM_16'
                      and info.channels == 1 and info.samplerate == rate and info.frames > 0)
        except (OSError, RuntimeError):
            direct = False
        if direct:
            frames = validate_voice_audio(source, rate, cancel)
            check_cancel(cancel)
            if not source_unchanged(source, stamp):
                raise RuntimeError('Audio nguồn đã thay đổi khi chuẩn hóa')
            os.replace(source, target)
            return frames, stamp[3]
    # Check the raw extent before a filter can turn truncated input into a
    # structurally valid but incomplete output.
    try:
        info = sf.info(str(source))
    except (OSError, RuntimeError):
        info = None
    if info is not None and info.format in ("WAV", "WAVEX") and info.subtype in WAV_LINEAR_SAMPLE_BYTES:
        validate_pcm_extent(source, info.frames, channels=info.channels, subtype=info.subtype)
    check_cancel(cancel)
    run_audio_filter(source, target, tempo, rate, cancel)
    return validate_voice_audio(target, rate, cancel), 0


def atempo_chain(factor: float) -> str:
    """Build FFmpeg tempo chain without exceeding each filter's 0.5..2 range."""
    if factor <= 0 or not math.isfinite(factor):
        raise ValueError('Tốc độ không hợp lệ')
    parts = []
    while factor > 2.0:
        parts.append('atempo=2.0'); factor /= 2.0
    while factor < 0.5:
        parts.append('atempo=0.5'); factor /= 0.5
    parts.append(f'atempo={factor:.6f}')
    return ','.join(parts)


def dubbing_speed_limit(mode, custom_limit):
    # Adaptive allows bounded per-cue acceleration only after silence recovery.
    # Fixed safe mode remains exactly 1.30x.
    return {'safe': 1.3, 'adaptive': 3.0, 'off': 1.0, 'natural_no_overlap': 1.0, 'strict': float('inf')}.get(mode, custom_limit)


def plan_cue_timing(cues, lengths_ms, target_duration_ms=None, max_fit_speed=3.0,
                    alignment_mode='custom'):
    """Plan timeline without silently truncating speech.

    safe: cap at 1.3x; adaptive: per-cue cap at 3x after recovery; custom: user cap; off: no fitting, allow overlap,
    but reject audio that would extend past the target video.
    """
    if alignment_mode not in ('safe', 'custom', 'off', 'strict', 'adaptive', 'natural_no_overlap'):
        raise ValueError('Chế độ căn khớp không hợp lệ')
    if len(cues) != len(lengths_ms):
        raise ValueError('Số lượng câu và audio không khớp')
    if not cues:
        raise ValueError('Không có câu thoại')
    if not math.isfinite(max_fit_speed) or max_fit_speed < 1:
        raise ValueError('Giới hạn căn khớp không hợp lệ')
    for i, cue in enumerate(cues):
        if not math.isfinite(cue.start_ms) or not math.isfinite(cue.end_ms) or cue.start_ms < 0 or cue.end_ms <= cue.start_ms:
            raise ValueError(f'Timecode câu {i+1} không hợp lệ')
    ordered = sorted(zip(cues, lengths_ms), key=lambda x: x[0].start_ms)
    end = target_duration_ms if target_duration_ms is not None else max(c.end_ms for c in cues)
    if not math.isfinite(end) or end <= 0: raise ValueError('Thời lượng đích không hợp lệ')
    limit = dubbing_speed_limit(alignment_mode, max_fit_speed)
    plan = []
    cursor = 0
    for i, (cue, length) in enumerate(ordered):
        if not math.isfinite(length) or length <= 0: raise ValueError(f'Audio câu {i+1} trống')
        if not math.isfinite(cue.start_ms) or cue.start_ms < 0 or cue.start_ms >= end:
            raise ValueError(f'Câu {i+1} bắt đầu ngoài thời lượng video')
        next_start = ordered[i+1][0].start_ms if i+1 < len(ordered) else end
        slot_end = min(end, next_start)
        available = slot_end - cue.start_ms
        if alignment_mode == 'natural_no_overlap':
            start = max(cursor, cue.start_ms)
            cursor = start + length
            if cursor > end:
                raise ValueError(f'Câu {i+1} vượt cuối video {(cursor-end)/1000:.2f}s khi giữ giọng tự nhiên; không xuất track thiếu lời.')
            plan.append((start, length, 1.0))
            continue
        if alignment_mode == 'off':
            if cue.start_ms + length > end:
                raise ValueError(f'Câu {i+1} vượt cuối video {(cue.start_ms+length-end)/1000:.2f}s khi tắt căn khớp. '
                                 'Hãy sửa câu/timecode hoặc bật căn khớp.')
            plan.append((cue.start_ms, length, 1.0))
            continue
        if available <= 0:
            raise ValueError(f'Câu {i+1} chồng timecode hoặc không còn khoảng trống')
        tempo = max(1.0, length / available)
        if tempo > limit + 1e-8:
            raise ValueError(f'Câu {i+1} dài {length/1000:.2f}s, khoảng trống {available/1000:.2f}s; '
                             f'cần {tempo:.2f}× nhưng chế độ {alignment_mode} chỉ cho phép {limit:.2f}×. '
                             'Hãy rút gọn câu dịch, sửa timecode hoặc chọn chế độ khác.')
        plan.append((cue.start_ms, min(available, math.ceil(length / tempo)), tempo))
    return plan, end


def audit_timeline_conflicts(cues, plan, target_duration_ms):
    """Return overlap/out-of-range diagnostics before writing any output."""
    warnings = []
    if len(cues) != len(plan):
        raise ValueError('Số câu và kế hoạch thời gian không khớp')
    ordered = sorted(enumerate(zip(cues, plan)), key=lambda pair: pair[1][1][0])
    furthest_end = -1
    furthest_index = 0
    for position, (i, (_, (start, duration, tempo))) in enumerate(ordered):
        if start < 0 or start + duration > target_duration_ms:
            warnings.append(f'Câu {i+1} vượt thời lượng video')
        if position and duration > 0 and start < furthest_end:
            warnings.append(f'Câu {furthest_index+1} và {i+1} có nguy cơ chồng giọng')
        if start + duration > furthest_end:
            furthest_end, furthest_index = start + duration, i
    return warnings

def flag_unaligned_overlaps(cues, rows, cancel=None):
    """Mark measured/estimated simultaneous speech in unaligned review only."""
    if len(cues) != len(rows):
        raise ValueError('Số câu và báo cáo không khớp')
    from bisect import bisect_left, bisect_right
    intervals = []
    for i, (cue, row) in enumerate(zip(cues, rows)):
        check_cancel(cancel)
        row.pop('overlap_ms', None)
        row.pop('overlap_count', None)
        span = row.get('timing_authority', {}).get('sample_span')
        if span and span.get('sample_rate', 0) > 0:
            start = span['start_frame'] * 1000 / span['sample_rate']
            end = span['end_frame'] * 1000 / span['sample_rate']
        else:
            start = cue.start_ms
            end = start + row.get('fitted_ms', row['audio_ms'])
        if end > start:
            intervals.append((start, end, i))
    starts = sorted(a for a, _, _ in intervals)
    ends = sorted(b for _, b, _ in intervals)
    maximum = [0] * len(rows)
    # Two sweeps cover intervals crossing either boundary (including ties).
    for reverse in (False, True):
        ordered = sorted(((-b, -a, i) if reverse else (a,b,i) for a,b,i in intervals),
                         key=lambda x: (x[0], x[1], -x[2] if reverse else x[2]))
        furthest = -math.inf
        for a,b,i in ordered:
            check_cancel(cancel)
            maximum[i] = max(maximum[i], min(b,furthest)-a)
            furthest = max(furthest,b)
    # Strictly contained intervals require a separate suffix-maximum query.
    # Fenwick tree indexed by descending start, populated by ascending end.
    coordinates = sorted(set(starts))
    tree = [0] * (len(coordinates)+1)
    by_end = sorted(intervals, key=lambda x:x[1])
    cursor = 0
    for a,b,i in by_end:
        check_cancel(cancel)
        while cursor < len(by_end) and by_end[cursor][1] < b:
            check_cancel(cancel)
            x,y,_ = by_end[cursor]
            k = len(coordinates)-bisect_left(coordinates,x)
            while k < len(tree):
                tree[k] = max(tree[k],y-x)
                k += k & -k
            cursor += 1
        k = len(coordinates)-bisect_right(coordinates,a)
        while k:
            maximum[i] = max(maximum[i],tree[k])
            k -= k & -k
    for a,b,i in intervals:
        check_cancel(cancel)
        count = bisect_left(starts,b)-bisect_right(ends,a)-1
        if count > 0:
            rows[i].update(overlap_count=count, overlap_ms=math.ceil(maximum[i]), status='review')


class InvalidCueAudio(ValueError):
    """Decoded cue failed signal validation (not an infrastructure error)."""


WAV_LINEAR_SAMPLE_BYTES = {"PCM_U8": 1, "PCM_16": 2, "PCM_24": 3,
                           "PCM_32": 4, "FLOAT": 4, "DOUBLE": 8}


def validate_pcm_extent(path, expected, *, channels=1, subtype="PCM_16"):
    """Verify declared linear WAV payload before a decoder can clamp it.

    Read chunk headers only, including noncanonical metadata and float WAV.
    """
    import struct
    width = channels * WAV_LINEAR_SAMPLE_BYTES[subtype]
    with open(path, "rb") as f:
        size = os.fstat(f.fileno()).st_size
        header = f.read(12)
        if len(header) != 12 or header[:4] not in (b"RIFF", b"RIFX") or header[8:] != b"WAVE":
            raise InvalidCueAudio("Audio giọng có header WAV không hợp lệ")
        endian = "<" if header[:4] == b"RIFF" else ">"
        limit = min(size, 8 + struct.unpack(endian + "I", header[4:8])[0])
        while f.tell() + 8 <= limit:
            tag, length = struct.unpack(endian + "4sI", f.read(8))
            end = f.tell() + length
            if tag == b"data":
                if end > limit or length % width or length // width != expected:
                    raise InvalidCueAudio("Audio giọng bị thiếu dữ liệu PCM")
                return
            f.seek(end + (length & 1))
    raise InvalidCueAudio("Audio giọng có header WAV không hợp lệ")


def validate_voice_audio(path, rate=24000, cancel=None):
    """Validate decoded samples, not merely the WAV header; bounded memory."""
    import numpy as np
    import soundfile as sf
    check_cancel(cancel)
    peak = 0.0
    count = 0
    with sf.SoundFile(str(path)) as f:
        if f.samplerate != rate or f.channels != 1 or f.frames <= 0:
            raise InvalidCueAudio('Audio giọng không đúng định dạng hoặc trống')
        expected = f.frames
        pcm16 = f.subtype == 'PCM_16'
        # libsndfile can silently clamp a truncated WAV to its available
        # samples. Compare against the declared PCM extent before accepting it.
        if f.format in ('WAV', 'WAVEX') and f.subtype in WAV_LINEAR_SAMPLE_BYTES:
            validate_pcm_extent(path, expected, channels=f.channels, subtype=f.subtype)
        for block in f.blocks(blocksize=rate * 5, dtype='int16' if pcm16 else 'float32'):
            check_cancel(cancel)
            if not len(block): continue
            count += len(block)
            if pcm16:
                # PCM16 is finite by construction. Widen before negating -32768.
                peak = max(peak, max(-int(block.min()), int(block.max())) / 32768.0)
            else:
                if not np.isfinite(block).all():
                    raise InvalidCueAudio('Audio chứa mẫu không hợp lệ')
                peak = max(peak, float(np.max(np.abs(block))))
    check_cancel(cancel)
    if count != expected or peak < 0.0001:
        raise InvalidCueAudio('Audio giọng bị thiếu dữ liệu hoặc mất tiếng')
    return count



def _nonzero_edge(block, *, last=False):
    """Return one nonzero index, without allocating an int64 index per sample."""
    if not len(block):
        return None
    mask = (block[::-1] if last else block) != 0
    offset = int(mask.argmax())
    if not mask[offset]:
        return None
    return len(block) - 1 - offset if last else offset

def digital_padding_bounds(f, rate, keep_ms=40, cancel=None):
    """Return the exact retained sample range; keep all nonzero samples."""
    check_cancel(cancel)
    n = f.frames
    if f.channels != 1 or f.samplerate != rate or f.subtype != 'PCM_16':
        return 0, n
    f.seek(0)
    # Search only from the edges. Interior samples are copied unchanged.
    first, last = None, None
    size = rate * 5
    for offset in range(0, n, size):
        check_cancel(cancel)
        requested = min(size, n-offset)
        block = f.read(requested, dtype='int16')
        if len(block) != requested: raise ValueError('Audio thiếu dữ liệu')
        edge = _nonzero_edge(block)
        if edge is not None:
            first = offset + edge
            break
    if first is None: return 0, n
    for end in range(n, 0, -size):
        check_cancel(cancel)
        offset = max(0, end-size)
        f.seek(offset)
        block = f.read(end-offset, dtype='int16')
        if len(block) != end-offset: raise ValueError('Audio thiếu dữ liệu')
        edge = _nonzero_edge(block, last=True)
        if edge is not None:
            last = offset + edge + 1
            break
    if last is None or last <= first: raise ValueError('Audio thiếu dữ liệu')
    guard = round(rate*keep_ms/1000)
    a, b = max(0, first-guard), min(n, last+guard)
    return a, b


def trim_digital_padding(source, target, rate=24000, keep_ms=40, cancel=None):
    """Remove only exact PCM zero padding, never low-volume speech or inner pauses."""
    import soundfile as sf
    check_cancel(cancel)
    with sf.SoundFile(str(source)) as f:
        n = f.frames
        a, b = digital_padding_bounds(f, rate, keep_ms, cancel)
        if a == 0 and b == n: return n
        f.seek(a)
        with sf.SoundFile(str(target), 'w', samplerate=rate, channels=1, subtype='PCM_16') as out:
            remaining = b-a
            while remaining:
                check_cancel(cancel)
                block = f.read(min(remaining,rate*5), dtype='int16')
                if len(block) != min(remaining,rate*5): raise ValueError('Audio thiếu dữ liệu')
                out.write(block); remaining -= len(block)
        return b-a


def trim_conflicting_tail(source, target, max_remove_frames, rate=24000, keep_ms=40, cancel=None):
    """Trim only surplus exact-zero suffix samples; preserve onset and inner pauses."""
    import soundfile as sf
    check_cancel(cancel)
    with sf.SoundFile(str(source)) as f:
        n = f.frames
        if (max_remove_frames <= 0 or f.channels != 1 or f.samplerate != rate
                or f.subtype != 'PCM_16'):
            return n
        # Scan only the removable suffix plus its safety guard, not the entire clip.
        guard = round(rate * keep_ms / 1000)
        lower = max(0, n - int(max_remove_frames) - guard)
        last = None
        for end in range(n, lower, -rate*5):
            check_cancel(cancel)
            start = max(lower, end-rate*5)
            f.seek(start)
            block = f.read(end-start, dtype='int16')
            if len(block) != end-start:
                raise ValueError('Audio thiếu dữ liệu')
            edge = _nonzero_edge(block, last=True)
            if edge is not None:
                last = start + edge + 1
                break
        # A fully silent scanned suffix is safe to remove up to the budget.
        retained = max(n-int(max_remove_frames), (last if last is not None else lower)+guard, 1)
        if retained >= n:
            return n
        f.seek(0)
        with sf.SoundFile(str(target), 'w', samplerate=rate, channels=1, subtype='PCM_16') as out:
            remaining = retained
            while remaining:
                check_cancel(cancel)
                requested = min(remaining, rate*5)
                block = f.read(requested, dtype='int16')
                if len(block) != requested:
                    raise ValueError('Audio thiếu dữ liệu')
                out.write(block)
                remaining -= len(block)
        return retained


def compress_digital_pauses(source, target, max_remove_frames, rate=24000, keep_ms=180, cancel=None):
    """Shorten long exact-zero internal pauses, retaining every nonzero PCM sample.

    Bounded to 30 seconds per cue; retain at least 180ms of each pause.
    Never modify the original or compress near-silence that may contain speech.
    """
    import numpy as np
    import soundfile as sf
    check_cancel(cancel)
    info=sf.info(str(source))
    if (max_remove_frames<=0 or info.frames>rate*30 or info.channels!=1
            or info.samplerate!=rate or info.subtype!='PCM_16'):
        return info.frames
    x,_=sf.read(str(source),dtype='int16')
    check_cancel(cancel)
    if len(x) != info.frames: raise ValueError('Audio thiếu dữ liệu')
    # Detect zero-run boundaries instead of allocating an index for every
    # voiced sample. Only internal runs have both boundary transitions.
    zero = x == 0
    starts = np.flatnonzero(~zero[:-1] & zero[1:]) + 1
    ends = np.flatnonzero(zero[:-1] & ~zero[1:]) + 1
    if not len(starts) or not len(ends): return len(x)
    if zero[0]: ends = ends[1:]
    if zero[-1]: starts = starts[:-1]
    keep=round(rate*keep_ms/1000)
    lengths = ends - starts
    eligible = np.flatnonzero((lengths >= round(rate*.35)) & (lengths > keep))
    remaining=int(max_remove_frames)
    cuts=[]
    # Stable ordering preserves the original earliest-first tie break.
    for j in eligible[np.argsort(-lengths[eligible], kind='stable')]:
        check_cancel(cancel)
        a,b=int(starts[j]),int(ends[j])
        remove=min(remaining,b-a-keep)
        if remove<=0: break
        start=a+(b-a-remove)//2
        cuts.append((start,start+remove)); remaining-=remove
        if remaining<=0: break
    if not cuts: return len(x)
    parts=[]; cursor=0
    for a,b in sorted(cuts):
        parts.append(x[cursor:a]); cursor=b
    parts.append(x[cursor:])
    y=np.concatenate(parts)
    check_cancel(cancel)
    sf.write(str(target),y,rate,subtype='PCM_16')
    return len(y)


def recovery_fragments(text):
    """Split at explicit clause punctuation only; never drop or rewrite text."""
    import re
    # Avoid splitting comma/colon inside numeric expressions.
    if re.search(r'\d[,，:]\d', text): return []
    parts = re.split(r'(?<=[,;:!?。！？；，])(?=\s*\S)', text)
    parts = [p for p in parts if p.strip()]
    if not 2 <= len(parts) <= 4 or any(len(p.strip()) < 4 for p in parts):
        return []
    return parts if ''.join(parts) == text and len(text) <= 500 else []


def retry_fragmented_speech(text, voice, source, temp, index, speed, rate, cancel=None):
    """Try complete clauses separately; adopt only a measurable shorter candidate.

    Keep the original on an ordinary synthesis failure. Cancellation propagates.
    No semantic rewriting, no truncation of speech; content fidelity still needs ASR.
    """
    import soundfile as sf
    import numpy as np
    from .service import synthesize
    parts = recovery_fragments(text)
    if not parts: return source, 'not_eligible'
    from .media_integrity import source_signature, source_unchanged
    source_stamp = source_signature(source)
    source_frames = sf.info(str(source)).frames
    if source_frames > rate*60: return source, 'not_eligible'
    candidate = temp/f'{index:05d}_clauses.wav'
    try:
        with sf.SoundFile(str(candidate), 'w', samplerate=rate, channels=1, subtype='PCM_16') as dst:
            for j, part in enumerate(parts):
                check_cancel(cancel)
                raw = temp/f'{index:05d}_clause{j}_raw.wav'
                norm = temp/f'{index:05d}_clause{j}_norm.wav'
                from .service import shared_audio_policy
                with shared_audio_policy(False):
                    synthesize(part, str(raw), voice=voice)
                normalize_owned_voice(raw, norm, speed, rate, cancel)
                if j: dst.write(np.zeros(round(rate*.08), dtype='int16'))
                with sf.SoundFile(str(norm)) as f:
                    a, b = digital_padding_bounds(f, rate, 40, cancel)
                    f.seek(a)
                    remaining = b-a
                    while remaining:
                        check_cancel(cancel)
                        requested = min(rate, remaining)
                        block = f.read(requested, dtype='int16')
                        if len(block) != requested: raise ValueError('Audio thiếu dữ liệu')
                        dst.write(block)
                        remaining -= requested
                if dst.tell() >= source_frames:
                    return source, 'not_shorter'
        frames = validate_voice_audio(candidate, rate, cancel)
        if not source_unchanged(source, source_stamp):
            raise RuntimeError('Audio nguồn đã thay đổi trong lúc phục hồi')
        if frames + round(rate*.04) < source_frames:
            return candidate, 'shorter'
        return source, 'not_shorter'
    except InterruptedError:
        raise
    except (ValueError, RuntimeError, OSError):
        check_cancel(cancel)
        return source, 'failed'


def timing_conflicts(cues, lengths, end, limit):
    """Collect all overlong slots instead of reporting only the first."""
    result=[]
    for i,(cue,length) in enumerate(zip(cues,lengths)):
        available=min(end,cues[i+1].start_ms if i+1<len(cues) else end)-cue.start_ms
        if available<=0 or length>available*limit+1e-8:
            result.append((i, length, available, length/available if available>0 else float('inf')))
    return result


def preferred_tempo(length, available, original_end, start, tempo, limit):
    """One policy for preview and export; display end stays immutable."""
    desired = min(available, max(1, original_end-start))
    candidate = length/desired
    return candidate if .85 <= candidate <= min(limit,1.3) and candidate >= tempo*.85 else tempo


def measured_span(row, cue, frames, capacity, rate, start_frame, *, verified, base_speed, exact_clock=False):
    """Record occupied samples, excluding only an accepted digital-zero tail."""
    from .timing_authority import dubbing_timing
    occupied = min(frames, max(0, capacity))
    row['base_speed'] = base_speed
    row['combined_filter_speed'] = round(base_speed*row['actual_speed'],4)
    row['high_combined_speed'] = row['combined_filter_speed'] > 1.3
    occupied_ms = (round((start_frame+occupied)*1000/rate)-round(start_frame*1000/rate)
                   if exact_clock else math.ceil(occupied*1000/rate))
    row['timing_authority'] = dubbing_timing(row, cue, verified=verified, occupied_ms=occupied_ms)
    if verified:
        row['timing_authority']['sample_span'] = dict(start_frame=start_frame,
            end_frame=start_frame+occupied, sample_rate=rate)
    return row


def fit_measured_audio(source, temp, index, tempo, capacity, limit, rate, cancel=None):
    """Shared FFmpeg fitting for exact review and export, without cutting speech."""
    import soundfile as sf
    adjusted = source
    if abs(tempo-1.) >= 1e-8:
        adjusted = temp/f'{index:05d}_fit.wav'
        run_audio_filter(source, adjusted, tempo, rate, cancel)
        validate_voice_audio(adjusted, rate, cancel)
    frames = sf.info(str(adjusted)).frames
    for attempt in range(2):
        if frames <= capacity or capacity <= 0: break
        candidate = min(limit, tempo * frames / capacity * 1.025)
        if candidate <= tempo + 1e-8: break
        retry = temp/f'{index:05d}_retry{attempt}.wav'
        check_cancel(cancel)
        run_audio_filter(source, retry, candidate, rate, cancel)
        retry_frames = validate_voice_audio(retry, rate, cancel)
        if retry_frames >= frames: break
        adjusted, tempo, frames = retry, candidate, retry_frames
    return adjusted, tempo


def measured_overflow_open(f, capacity, rate):
    """Permit only a tiny exact-zero tail, identically in review and export."""
    import numpy as np
    excess = max(0, f.frames-capacity)
    if not excess: return 0
    if excess > int(rate*.02) or capacity < 0: return excess
    pos = f.tell()
    try:
        f.seek(capacity)
        tail = f.read(excess,dtype='int16' if f.subtype == 'PCM_16' else 'float64')
        return excess if len(tail) != excess or np.any(tail != 0) else 0
    finally:
        f.seek(pos)


def measured_overflow(path, capacity, rate):
    import soundfile as sf
    with sf.SoundFile(str(path)) as f:
        return measured_overflow_open(f, capacity, rate)


def prune_fitted_cache(root, active, max_bytes=512*1024**2, max_entries=2048):
    """Best-effort bounded fitted cache; never remove user/base WAV files."""
    import re
    entries = []
    for p in root.glob('*.wav'):
        if p.is_symlink() or not re.fullmatch(r'[0-9a-f]{64}-0x[0-9a-f.]+p[+-][0-9]+-[0-9a-f]{64}\.wav', p.name):
            continue
        try:
            st=p.stat(); entries.append((st.st_mtime_ns,st.st_size,p))
        except OSError: pass
    total=sum(e[1] for e in entries); count=len(entries)
    for _, size, p in sorted(entries):
        if total <= max_bytes and count <= max_entries: break
        if p == active: continue
        try: p.unlink(); total-=size; count-=1
        except OSError: pass


def copy_fitted_digest(source, target, cancel=None):
    """Copy a private WAV snapshot and hash exactly the bytes transferred."""
    import hashlib
    from .decoded_audio_cache import source_signature, source_unchanged
    check_cancel(cancel)
    stamp = source_signature(source)
    h = hashlib.sha256()
    with open(source, 'rb') as inp, open(target, 'wb') as out:
        while True:
            check_cancel(cancel)
            block = inp.read(1024*1024)
            if not block:
                break
            out.write(block)
            h.update(block)
    check_cancel(cancel)
    if not source_unchanged(source, stamp):
        raise RuntimeError('Audio đã thay đổi khi sao chép cache')
    return h.hexdigest()


def publish_fitted_entry(cache, temporary, entry, checksum, cancel=None):
    """Share identical immutable cache payloads, retaining independent key names.

    Never link a working WAV or user file. Cache readers still copy and verify
    each private snapshot. Unsupported filesystems fall back to atomic replace.
    """
    import hashlib
    import re
    temporary, entry = Path(temporary), Path(entry)
    for candidate in cache.glob('*-' + checksum + '.wav'):
        check_cancel(cancel)
        if candidate == entry or candidate.is_symlink() or not re.fullmatch(
                r'[0-9a-f]{64}-0x[0-9a-f.]+p[+-][0-9]+-[0-9a-f]{64}\.wav', candidate.name):
            continue
        fd, name = tempfile.mkstemp(suffix='.link.partial', dir=cache)
        os.close(fd)
        link = Path(name)
        try:
            link.unlink()
            os.link(candidate, link, follow_symlinks=False)
            if link.is_symlink() or link.stat().st_size != temporary.stat().st_size:
                continue
            from .decoded_audio_cache import source_signature, source_unchanged
            stamp = source_signature(link)
            h = hashlib.sha256()
            with link.open('rb') as stream:
                for block in iter(lambda: stream.read(1024*1024), b''):
                    check_cancel(cancel)
                    h.update(block)
            if h.hexdigest() != checksum or not source_unchanged(link, stamp):
                continue
            check_cancel(cancel)
            os.replace(link, entry)
            return True
        except InterruptedError:
            raise
        except (OSError, NotImplementedError, TypeError):
            continue
        finally:
            link.unlink(missing_ok=True)
    check_cancel(cancel)
    os.replace(temporary, entry)
    return False


def fit_cached_audio(source, temp, index, tempo, capacity, limit, rate, cancel=None,
                     checkpoint_dir=None, stats=None, *, first_pass=None):
    """Reuse measured fitting only for identical input bytes and fitting parameters."""
    import hashlib
    check_cancel(cancel)
    if checkpoint_dir is None:
        return fit_measured_audio(source, temp, index, tempo, capacity, limit, rate, cancel)
    if abs(tempo-1.) < 1e-8:
        # A fully fitting clip needs neither cache hashing nor a second header read.
        # Keep the measured retry path for even a tiny digital overflow.
        import soundfile as sf
        with sf.SoundFile(str(source)) as f:
            if f.frames <= capacity:
                if stats is not None:
                    stats['unity_fit_bypasses'] = stats.get('unity_fit_bypasses', 0) + 1
                return source, tempo
            overflow = measured_overflow_open(f, capacity, rate)
        if not overflow:
            return fit_measured_audio(source, temp, index, tempo, capacity, limit, rate, cancel)
    from .media_integrity import source_signature, source_unchanged
    stamp = source_signature(source)
    exe = source_signature(require_executable('ffmpeg'))
    digest = hashlib.sha256(repr(('fit-v2', tempo, capacity, limit, rate, exe)).encode())
    with open(source, 'rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            check_cancel(cancel)
            digest.update(block)
    if not source_unchanged(source, stamp):
        raise RuntimeError('Audio câu đã thay đổi khi kiểm tra cache')
    key = digest.hexdigest()
    cache = Path(checkpoint_dir)/'fitted'
    cache.mkdir(parents=True, exist_ok=True)
    for candidate in sorted(cache.glob(key+'-*.wav')):
        check_cancel(cancel)
        try:
            if candidate.is_symlink(): continue
            tempo_hex, checksum = candidate.stem[len(key)+1:].rsplit('-', 1)
            actual = float.fromhex(tempo_hex)
            if not math.isfinite(actual) or actual <= 0 or actual < tempo-1e-8 or actual > limit+1e-8:
                continue
            # Validate only the private snapshot actually used, avoiding duplicate decoding.
            # Private snapshot: concurrent regeneration cannot change the audio in use.
            snapshot = temp/f'{index:05d}_cached_fit.wav'
            if copy_fitted_digest(candidate, snapshot, cancel) != checksum:
                continue
            validate_voice_audio(snapshot, rate, cancel)
            if measured_overflow(snapshot, capacity, rate):
                continue
        except InterruptedError: raise
        except (OSError, ValueError, RuntimeError):
            continue
        check_cancel(cancel)
        if not source_unchanged(source, stamp) or not source_unchanged(exe[0], exe):
            raise RuntimeError('Nguồn hoặc FFmpeg đã thay đổi khi đọc cache')
        if stats is not None: stats['fit_cache_hits'] += 1
        return snapshot, actual
    if stats is not None: stats['fit_cache_misses'] += 1
    reused_first_pass = False
    if first_pass is not None:
        clip, frames, output_stamp, original_exe = first_pass
        if (original_exe != exe or not source_unchanged(clip, output_stamp)):
            raise RuntimeError('Audio hoặc FFmpeg đã thay đổi khi tái sử dụng căn chỉnh')
        if frames <= capacity and tempo <= limit:
            adjusted, actual = clip, tempo
            reused_first_pass = True
            if stats is not None:
                stats['fit_cross_capacity_reuses'] = stats.get('fit_cross_capacity_reuses', 0) + 1
        else:
            adjusted, actual = fit_measured_audio(source, temp, index, tempo, capacity, limit, rate, cancel)
    else:
        adjusted, actual = fit_measured_audio(source, temp, index, tempo, capacity, limit, rate, cancel)
    check_cancel(cancel)
    if not source_unchanged(source, stamp) or not source_unchanged(exe[0], exe):
        raise RuntimeError('Nguồn hoặc FFmpeg đã thay đổi khi căn chỉnh')
    if adjusted != source and Path(adjusted).stat().st_size <= 512*1024**2 and not measured_overflow(adjusted, capacity, rate):
        validate_voice_audio(adjusted, rate, cancel)
        fd, name = tempfile.mkstemp(suffix='.partial.wav', dir=cache)
        os.close(fd)
        try:
            checksum = copy_fitted_digest(adjusted, name, cancel)
            check_cancel(cancel)
            if not source_unchanged(source, stamp) or not source_unchanged(exe[0], exe):
                raise RuntimeError('Nguồn hoặc FFmpeg đã thay đổi khi lưu cache')
            entry = cache/(key+'-'+float(actual).hex()+'-'+checksum+'.wav')
            shared = False
            if reused_first_pass:
                shared = publish_fitted_entry(cache, name, entry, checksum, cancel)
            else:
                os.replace(name, entry)
            if shared and stats is not None:
                stats['fit_storage_reuses'] = stats.get('fit_storage_reuses', 0) + 1
            prune_fitted_cache(cache, entry)
        finally:
            Path(name).unlink(missing_ok=True)
    return adjusted, actual


def render_subtitle_dubbing(cues, output: str, voice: str = '', speed: float = 1.0,
                            voice_map: dict | None = None, target_duration_ms: int | None = None,
                            max_fit_speed: float = 3.0, alignment_mode: str = 'custom', checkpoint_dir=None, cancel=None, progress=None, prosody_source=None, review_only=False, verify_fit=False, emotion_bank=None, emotion_language="auto", transfer_dynamics=True, emotion_report=None, quality_check=False, quality_retry=False, cue_ids=None, regenerate_rows=(), pcm_checkpoint_dir=None, timing_out=None, pronunciation=False) -> str | dict:
    started = perf_counter()
    stage_seconds = {}
    check_cancel(cancel)
    if timing_out is not None:
        if not isinstance(timing_out, dict): raise ValueError("Báo cáo thời lượng không hợp lệ")
        timing_out.clear()
    if quality_retry and quality_check and not review_only:
        raise ValueError("Tạo lại theo đối chứng chỉ hỗ trợ duyệt TTS; xuất dùng kiểm chứng audio cuối trước căn tốc độ.")
    from .service import synthesize
    import numpy as np
    import soundfile as sf
    if not 0.6 <= speed <= 1.6: raise ValueError('Tốc độ phải trong khoảng 0.6–1.6')
    if not cues or len(cues)>10000: raise ValueError('Số lượng phụ đề không hợp lệ')
    from .dialogue_model import valid_id
    from copy import copy
    # Freeze the editable cue metadata for the duration of this render.
    cues = tuple(copy(cue) for cue in cues)
    voice_map = dict(voice_map or {})
    cue_ids = tuple(cue_ids) if cue_ids is not None else None
    regenerate_rows = set(regenerate_rows)
    if cue_ids is not None:
        if len(cue_ids) != len(cues) or not all(map(valid_id, cue_ids)) or len(set(cue_ids)) != len(cues):
            raise ValueError('ID câu lồng tiếng không hợp lệ.')
    if regenerate_rows and (cue_ids is None or checkpoint_dir is None or review_only or
                            any(type(row) is not int or not 0 <= row < len(cues) for row in regenerate_rows)):
        raise ValueError('Tạo lại câu cần ID, cache, và chế độ xuất lồng tiếng hợp lệ.')

    if any(not math.isfinite(c.start_ms) or not math.isfinite(c.end_ms) or c.start_ms<0 or c.end_ms<=c.start_ms for c in cues):
        raise ValueError('Timecode phụ đề không hợp lệ')
    unique = []
    original_rows = []
    seen = set()
    for row, c in sorted(enumerate(cues), key=lambda pair: pair[1].start_ms):
        if not c.text.strip(): continue
        key = (c.start_ms,c.end_ms,c.text.strip(),getattr(c,'speaker',''))
        if key not in seen: unique.append(c); original_rows.append(row+1); seen.add(key)
    if not unique: raise ValueError('Không có câu thoại hợp lệ')
    if not regenerate_rows.issubset({row-1 for row in original_rows}):
        raise ValueError('Câu được chọn trùng nội dung/timecode/nhân vật hoặc trống; cần kiểm tra trước khi tạo lại.')
    if pronunciation:
        from dataclasses import replace
        from .narration_intelligence import prepare_narration
        # Preserve row identity and deduplication of the original subtitle.
        # All subsequent synthesis, cache and ASR checks use the spoken text.
        unique = [replace(c, text=prepare_narration(c.text, True)) for c in unique]
    # Validate even without a video target, before expensive synthesis.
    # Audio-only output is sequential, so coincident starts are valid.
    if target_duration_ms is not None:
        plan_cue_timing(unique, [1] * len(unique), target_duration_ms, max_fit_speed, alignment_mode)
    elif alignment_mode not in ('safe', 'custom', 'off', 'strict', 'adaptive', 'natural_no_overlap') or not math.isfinite(max_fit_speed) or max_fit_speed < 1:
        raise ValueError('Chế độ hoặc giới hạn căn khớp không hợp lệ')
    if review_only and target_duration_ms is None:
        raise ValueError('Kiểm tra thời lượng TTS cần video nguồn.')
    total_work = (3 if quality_check else 2)*len(unique)+1
    fit_offset = (2 if quality_check else 1)*len(unique)
    rate = 24000
    target = None if review_only else Path(output)
    if target is not None: target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='vnvoice_dub_') as folder:
        temp=Path(folder); files=[]; durations=[]
        fit_stats = dict(fit_cache_hits=0, fit_cache_misses=0, base_cache_hits=0, base_task_reuses=0, shared_audio_hits=0, unity_speed_reuses=0, unity_speed_seeds=0, synthesized_cues=0, trimmed_cues=0, pause_compressed_cues=0)
        from .media_integrity import source_signature, source_unchanged
        from .voice_reference_quality import reference_signature as clip_signature, reference_unchanged as clip_unchanged
        def snapshot_clips(paths):
            stamps = {}
            for path in paths:
                check_cancel(cancel)
                if path not in stamps:
                    stamps[path] = clip_signature(path)
            return stamps

        def verify_clips(stamps):
            for path, stamp in stamps.items():
                check_cancel(cancel)
                if not clip_unchanged(path, stamp):
                    raise RuntimeError('Audio câu đã thay đổi sau khi lập lịch hoặc kiểm chứng; hãy chạy lại.')

        from .narration_content_cache import local_model_profile, reference_fingerprint
        fit_stats.update(direct_pcm_moves=0, direct_pcm_bytes_avoided=0, model_profile_checks=0, model_profile_seconds=0.0, reference_recheck_seconds=0.0)
        def inspect_profile():
            check_cancel(cancel)
            start = perf_counter()
            try:
                return local_model_profile()
            finally:
                fit_stats['model_profile_checks'] += 1
                fit_stats['model_profile_seconds'] += perf_counter() - start
        model_profile = inspect_profile() if checkpoint_dir is not None else None
        from .engine import require_tts_inventory
        native_synthesize = synthesize
        voice_work = {}
        def synthesize(*args, shared_raw=False, **kwargs):
            from .service import shared_audio_policy
            selected = kwargs.get("voice", "")
            metrics = voice_work.setdefault(selected, {"requests": 0, "shared_hits": 0, "seconds": 0.0})
            started = perf_counter()
            with require_tts_inventory(model_profile), shared_audio_policy(shared_raw, cancel=cancel) as status:
                result = native_synthesize(*args, **kwargs)
            metrics["requests"] += 1
            metrics["seconds"] += perf_counter() - started
            if status["hit"]:
                fit_stats["shared_audio_hits"] += 1
                metrics["shared_hits"] += 1
            return result
        fit_stats['model_profile_verified_inventory'] = model_profile is not None
        def verify_model_profile():
            if model_profile is not None and inspect_profile() != model_profile:
                raise RuntimeError('Danh tính model TTS đã thay đổi; hãy chạy lại.')
        padding_reuse = {}
        pause_reuse = {}
        tail_reuse = {}
        fit_stats.update(natural_tail_trimmed_cues=0, natural_tail_removed_frames=0, natural_tail_reuses=0)
        fit_stats.update(padding_reuses=0, pause_reuses=0, cue_audio_retries=0, cue_audio_recovered=0)

        def reuse_transform(memo, source, target, operation, parameters, counter):
            # Scope to this render only; never reuse across different PCM or budgets.
            check_cancel(cancel)
            stamp = source_signature(source)
            key = (stamp, parameters)
            if key in memo:
                clip, frames, output_stamp = memo[key]
                if source_unchanged(clip, output_stamp) and source_unchanged(source, stamp):
                    fit_stats[counter] += 1
                    return clip, frames
                raise RuntimeError("Audio đã thay đổi trong lúc tái sử dụng xử lý")
            frames = operation()
            check_cancel(cancel)
            if not source_unchanged(source, stamp):
                raise RuntimeError("Audio đã thay đổi trong lúc xử lý")
            clip = target if target.exists() else source
            if clip != source:
                validate_voice_audio(clip, rate, cancel)
            memo[key] = (clip, frames, source_signature(clip))
            return clip, frames

        fit_reuse = {}
        first_pass_reuse = {}
        fit_stats['fit_task_reuses'] = 0
        fit_stats['fit_cross_capacity_reuses'] = 0

        def fit_for_render(source, index, tempo, capacity, limit):
            # Reuse only within this render, before per-cue prosody/mixing.
            check_cancel(cancel)
            stamp = source_signature(source)
            key = (stamp, tempo, capacity, limit, rate)
            if key in fit_reuse:
                adjusted, actual, output_stamp, exe_stamp = fit_reuse[key]
                if (not source_unchanged(source, stamp) or
                        not source_unchanged(adjusted, output_stamp) or
                        not source_unchanged(exe_stamp[0], exe_stamp)):
                    raise RuntimeError('Audio hoặc FFmpeg đã thay đổi khi tái sử dụng căn chỉnh')
                fit_stats['fit_task_reuses'] += 1
                return adjusted, actual
            # A successful first-pass transform is independent of slot capacity.
            # Do not reuse a capacity-dependent retry, or bypass persistent cache
            # publication (checkpoint reuse is handled inside fit_cached_audio). Require the full decoded clip to fit the new slot.
            first_key = (stamp, tempo, rate)
            if checkpoint_dir is None and first_key in first_pass_reuse:
                adjusted, frames, output_stamp, exe_stamp = first_pass_reuse[first_key]
                if (not source_unchanged(source, stamp) or
                        not source_unchanged(adjusted, output_stamp) or
                        not source_unchanged(exe_stamp[0], exe_stamp)):
                    raise RuntimeError('Audio hoặc FFmpeg đã thay đổi khi tái sử dụng căn chỉnh')
                if frames <= capacity:
                    fit_reuse[key] = (adjusted, tempo, output_stamp, exe_stamp)
                    fit_stats['fit_cross_capacity_reuses'] += 1
                    return adjusted, tempo
            # Unity without an overflow is already cheap; retain the existing path.
            # Only memoize transformed private audio, not borrowed base clips.
            exe_stamp = None
            if abs(tempo-1.) >= 1e-8:
                exe_stamp = source_signature(require_executable('ffmpeg'))
            candidate = first_pass_reuse.get(first_key) if checkpoint_dir is not None else None
            options = {'first_pass': candidate} if candidate is not None else {}
            adjusted, actual = fit_cached_audio(source,temp,index,tempo,capacity,limit,rate,cancel,checkpoint_dir,fit_stats,**options)
            check_cancel(cancel)
            if adjusted != source:
                validate_voice_audio(adjusted, rate, cancel)
            if not source_unchanged(source, stamp):
                raise RuntimeError('Audio đã thay đổi khi căn chỉnh')
            if exe_stamp is not None and not source_unchanged(exe_stamp[0], exe_stamp):
                raise RuntimeError('FFmpeg đã thay đổi khi căn chỉnh')
            if exe_stamp is not None and adjusted != source and not measured_overflow(adjusted, capacity, rate):
                output_stamp = source_signature(adjusted)
                fit_reuse[key] = (adjusted, actual, output_stamp, exe_stamp)
                if actual == tempo and len(first_pass_reuse) < 256:
                    first_pass_reuse[first_key] = (adjusted, sf.info(str(adjusted)).frames, output_stamp, exe_stamp)
            return adjusted, actual

        base_reuse = {}
        task_reuse = {}
        borrowed = {}
        voice_sources = {}

        def verify_borrowed():
            verify_model_profile()
            for selected in voice_bindings:
                check_cancel(cancel)
                verify_voice(selected)
            for path, stamp in voice_sources.items():
                check_cancel(cancel)
                if not source_unchanged(path, stamp):
                    raise RuntimeError('Mẫu giọng đã thay đổi trong lúc lồng tiếng; hãy chạy lại.')
            start = perf_counter()
            try:
                for path, digest in reference_digests.items():
                    if reference_fingerprint(path, cancel) != digest:
                        raise RuntimeError('Nội dung mẫu giọng đã thay đổi trong lúc lồng tiếng; hãy chạy lại.')
            finally:
                fit_stats['reference_recheck_seconds'] += perf_counter() - start
            for path, stamp in borrowed.items():
                check_cancel(cancel)
                if not source_unchanged(path, stamp):
                    raise RuntimeError('Checkpoint giọng đã thay đổi trong lúc lồng tiếng; hãy chạy lại.')
        reference_path = None
        reference_signature = None
        if (prosody_source or emotion_bank) and (not review_only or verify_fit):
            if target_duration_ms is None or alignment_mode in ('off','natural_no_overlap'):
                raise ValueError('Bám ngữ điệu cần video nguồn và bật căn khớp')
            from .media_integrity import source_signature
            from .decoded_audio_cache import prepare_audio
            reference_signature = source_signature(prosody_source)
            reference_path = temp / 'prosody_reference.wav'
            if progress: progress(0,total_work,'Phân tích âm thanh gốc')
            prepare_audio(prosody_source, reference_path, cancel=cancel, checkpoint_dir=pcm_checkpoint_dir)
        emotion_rows = []
        selected_voices = [(voice_map or {}).get(getattr(c,'speaker',''),'') or voice for c in unique]
        if emotion_bank:
            if reference_path is None: raise ValueError('Cảm xúc cần âm thanh nguồn và căn khớp')
            from .emotional_dubbing import analyse, load_bank, select_voice
            from .chinese_asr import resolve_gap_verifier, create_recognizer
            bank = load_bank(emotion_bank)
            if emotion_report is not None:
                from .emotion_review import reviewed_rows
                emotion_rows = reviewed_rows(emotion_report,prosody_source,cues,emotion_language,original_rows)
            else:
                name, info, warning = resolve_gap_verifier('sensevoice',emotion_language)
                if name == 'none': raise ValueError(warning)
                recognizer = create_recognizer(name,emotion_language,info['path'])
                emotion_rows = analyse(reference_path,unique,recognizer,acoustic=True,cancel=cancel,progress=(lambda d,t,m: progress(0,total_work,f"{m} {d}/{t}")) if progress else None)
                del recognizer
                import gc
                gc.collect()
            selected_voices = [select_voice(base,row,bank) for base,row in zip(selected_voices,emotion_rows)]
        fit_stats["voice_work"] = voice_work
        fit_stats["selected_voice_count"] = len(set(selected_voices))
        # Track every selected voice, including unique cues without checkpoints.
        from .db import get_voice
        voice_bindings = {}
        reference_digests = {}
        for selected in dict.fromkeys(selected_voices):
            check_cancel(cancel)
            row = get_voice(selected) if selected else None
            ref = Path(row['reference_path']) if row else None
            stamp = source_signature(ref) if ref is not None else None
            voice_bindings[selected] = (ref, stamp)
            if ref is not None:
                voice_sources[ref] = stamp
                if model_profile is not None and ref not in reference_digests:
                    reference_digests[ref] = reference_fingerprint(ref, cancel)

        def verify_voice(selected):
            ref, stamp = voice_bindings[selected]
            row = get_voice(selected) if selected else None
            current = Path(row['reference_path']) if row else None
            if current != ref or (ref is not None and not source_unchanged(ref, stamp)):
                raise RuntimeError('Mẫu giọng đã thay đổi trong lúc lồng tiếng; hãy chạy lại.')

        from collections import Counter
        # Registered aliases route to the same reference-only SDK call. Keep
        # named presets separate and leave persistent checkpoint keys untouched.
        def task_voice_identity(selected):
            ref, stamp = voice_bindings[selected]
            return ('reference', stamp) if ref is not None else ('preset', selected)

        identities = {v: task_voice_identity(v) for v in voice_bindings}
        repeated_inputs = Counter((c.text, identities[v]) for c, v in zip(unique, selected_voices)) if checkpoint_dir is None and not quality_retry else {}
        # Bind full reference content for cross-name reuse, including ephemeral
        # renders that do not have a model inventory checkpoint.
        aliases = {}
        for v, identity in identities.items():
            aliases.setdefault(identity, []).append(v)
        for (text, identity), count in repeated_inputs.items():
            if count > 1 and identity[0] == 'reference' and len(aliases[identity]) > 1:
                for v in aliases[identity]:
                    ref, stamp = voice_bindings[v]
                    if ref not in reference_digests:
                        reference_digests[ref] = reference_fingerprint(ref, cancel)
                    verify_voice(v)
        fit_stats['fit_storage_reuses'] = 0
        fit_stats['alias_task_reuses'] = 0
        fit_stats['checkpoint_alias_reuses'] = 0
        # Only fresh, audited offline unity-speed base clips can seed another
        # name's checkpoint. Never borrow a row override or legacy cache hit.
        checkpoint_aliases = {}
        checkpoint_alias_enabled = (checkpoint_dir is not None and model_profile is not None
                                    and os.environ.get('HF_HUB_OFFLINE') == '1'
                                    and speed == 1.0 and not regenerate_rows and not quality_retry)
        phase_started = perf_counter()
        stage_seconds["prepare"] = phase_started - started
        for i,c in enumerate(unique):
            if progress: progress(i,total_work,f'Tạo giọng {i+1}/{len(unique)}')
            raw=temp/f'{i:05d}_raw.wav'; normalized=temp/f'{i:05d}_base.wav'
            selected=selected_voices[i]
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng lồng tiếng')
            verify_voice(selected)
            import hashlib
            cached = None
            task_key = None
            unity_source = None
            unity_seed = None
            # The existing persistent checkpoint already deduplicates exact
            # text/voice/speed. Apply the same rule to ephemeral runs, without
            # creating persistent cache files or mixing distinct voice samples.
            if checkpoint_dir is None and repeated_inputs.get((c.text, identities[selected]), 0) > 1:
                task_key = (c.text, identities[selected], speed)
                if task_key in task_reuse:
                    clip, frames, original_voice = task_reuse[task_key]
                    verify_voice(original_voice)
                    files.append(clip); durations.append(math.ceil(frames*1000/rate))
                    fit_stats['base_task_reuses'] += 1
                    if original_voice != selected:
                        fit_stats['alias_task_reuses'] += 1
                    continue
            if checkpoint_dir is not None:
                cache = Path(checkpoint_dir); cache.mkdir(parents=True,exist_ok=True)
                ref, voice_stamp = voice_bindings[selected]
                reference = None
                if ref is not None:
                    # Preserve the existing checkpoint namespace and key.
                    reference = (str(ref.resolve()),voice_stamp[3],voice_stamp[4])
                namespace = ('18.0rc6-onnx',c.text,selected,speed,reference)
                if model_profile is not None:
                    namespace = ('rc503-onnx-inventory',model_profile,c.text,selected,speed,reference_digests.get(ref,''))
                cached = cache / (hashlib.sha256(repr(namespace).encode()).hexdigest()+'.wav')
                # Regenerate only this identity, without replacing a cache file
                # shared by another row with the same spoken text and voice.
                force = original_rows[i]-1 in regenerate_rows
                if cue_ids is not None:
                    override = cache / ('cue-'+hashlib.sha256((cue_ids[original_rows[i]-1]+':'+cached.name).encode()).hexdigest()+'.wav')
                    if force or override.exists(): cached = override
                if not force and cached in base_reuse:
                    clip, frames = base_reuse[cached]
                    if clip in borrowed and not source_unchanged(clip, borrowed[clip]):
                        raise RuntimeError('Checkpoint giọng đã thay đổi trong lúc lồng tiếng; hãy chạy lại.')
                    files.append(clip); durations.append(math.ceil(frames*1000/rate))
                    fit_stats['base_task_reuses'] += 1
                    continue
                if cached.exists() and not force:
                    try:
                        stamp = source_signature(cached)
                        frames = validate_voice_audio(cached, rate, cancel)
                        if not source_unchanged(cached, stamp):
                            raise RuntimeError('Checkpoint thay đổi khi kiểm tra')
                    except InterruptedError:
                        raise
                    except (OSError, ValueError, RuntimeError):
                        pass
                    else:
                        borrowed[cached] = stamp
                        base_reuse[cached] = (cached, frames)
                        fit_stats['base_cache_hits'] += 1
                        files.append(cached); durations.append(math.ceil(frames*1000/rate)); continue
                # A unity-speed checkpoint is already normalized mono PCM. Reuse
                # it only for an audited offline inventory, never for a forced
                # retry or a row-specific override. Keep the original immutable.
                if (speed != 1.0 and not force and not quality_retry
                        and model_profile is not None and os.environ.get('HF_HUB_OFFLINE') == '1'
                        and not cached.name.startswith('cue-')):
                    unity_namespace = ('rc503-onnx-inventory', model_profile, c.text,
                                       selected, 1.0, reference_digests.get(ref,''))
                    candidate = cache / (hashlib.sha256(repr(unity_namespace).encode()).hexdigest()+'.wav')
                    # Never substitute the shared audio for a custom rendition.
                    has_override = cue_ids is not None and (cache / ('cue-'+hashlib.sha256((cue_ids[original_rows[i]-1]+':'+candidate.name).encode()).hexdigest()+'.wav')).exists()
                    if not has_override and not candidate.exists() and not candidate.is_symlink():
                        unity_seed = candidate
                    if not has_override and candidate.is_file() and not candidate.is_symlink():
                        try:
                            stamp = source_signature(candidate)
                            validate_voice_audio(candidate, rate, cancel)
                        except InterruptedError:
                            raise
                        except (OSError, ValueError, RuntimeError):
                            pass
                        else:
                            if not source_unchanged(candidate, stamp):
                                raise RuntimeError('Checkpoint giọng đã thay đổi khi kiểm tra')
                            unity_source = candidate
                            borrowed[candidate] = stamp
            checkpoint_alias_key = None
            checkpoint_alias_clip = None
            if (checkpoint_alias_enabled and cached is not None and not force
                    and not cached.name.startswith('cue-') and ref is not None
                    and len(aliases[identities[selected]]) > 1):
                checkpoint_alias_key = (c.text, identities[selected], reference_digests[ref])
                checkpoint_alias_clip = checkpoint_aliases.get(checkpoint_alias_key)
            hits_before = fit_stats["shared_audio_hits"]
            if checkpoint_alias_clip is not None:
                import shutil
                clip, original_voice, stamp = checkpoint_alias_clip
                verify_voice(original_voice)
                verify_model_profile()
                if not source_unchanged(clip, stamp):
                    raise RuntimeError('Audio đã thay đổi trong lúc lồng tiếng')
                shutil.copyfile(clip, normalized)
                frames = validate_voice_audio(normalized, rate, cancel)
                if not source_unchanged(clip, stamp):
                    raise RuntimeError('Audio đã thay đổi trong lúc lồng tiếng')
                avoided = 0
                fit_stats['checkpoint_alias_reuses'] += 1
            elif unity_source is not None:
                run_audio_filter(unity_source, normalized, speed, rate, cancel)
                frames = validate_voice_audio(normalized, rate, cancel)
                if not source_unchanged(unity_source, borrowed[unity_source]):
                    raise RuntimeError('Checkpoint giọng đã thay đổi khi đổi tốc độ')
                avoided = 0
                fit_stats['unity_speed_reuses'] += 1
            else:
                synthesize(c.text,str(raw),voice=selected,
                           shared_raw=not (original_rows[i]-1 in regenerate_rows or quality_retry))
                check_cancel(cancel)
                verify_voice(selected)
                if fit_stats['shared_audio_hits'] == hits_before:
                    fit_stats['synthesized_cues'] += 1
                try:
                    frames, avoided = normalize_owned_voice(raw, normalized, speed, rate, cancel)
                except InvalidCueAudio:
                    # Retry only decoded-signal failures, never SDK exceptions,
                    # cancellation, model/reference changes or FFmpeg failures.
                    # Bound additional requests across the entire render.
                    if quality_retry or fit_stats['cue_audio_retries'] >= 3:
                        raise
                    check_cancel(cancel)
                    verify_voice(selected)
                    verify_model_profile()
                    retry_ref = voice_bindings[selected][0]
                    if retry_ref in reference_digests and reference_fingerprint(retry_ref, cancel) != reference_digests[retry_ref]:
                        raise RuntimeError('Nội dung mẫu giọng đã thay đổi; hãy chạy lại.')
                    fit_stats['cue_audio_retries'] += 1
                    if progress:
                        progress(i,total_work,f'Tạo lại câu {original_rows[i]}: audio lỗi')
                    raw.unlink(missing_ok=True)
                    normalized.unlink(missing_ok=True)
                    check_cancel(cancel)
                    synthesize(c.text,str(raw),voice=selected,shared_raw=False)
                    check_cancel(cancel)
                    verify_voice(selected)
                    frames, avoided = normalize_owned_voice(raw, normalized, speed, rate, cancel)
                    fit_stats['cue_audio_recovered'] += 1
            if avoided:
                fit_stats['direct_pcm_moves'] += 1
                fit_stats['direct_pcm_bytes_avoided'] += avoided
            if cached is not None:
                # Seed only exact compatible native PCM, without changing DSP.
                seed_pending = None
                if ref is not None and not source_unchanged(ref, voice_stamp):
                    raise RuntimeError('Mẫu giọng đã thay đổi trong lúc tạo giọng; không lưu checkpoint.')
                import shutil
                fd, name = tempfile.mkstemp(suffix='.partial.wav', dir=cache)
                os.close(fd)
                try:
                    if unity_seed is not None and unity_source is None:
                        import soundfile as sf
                        try:
                            info = sf.info(str(raw))
                            if (info.format == "WAV" and info.subtype == "PCM_16"
                                    and info.channels == 1 and info.samplerate == rate):
                                validate_voice_audio(raw, rate, cancel)
                                fd, seed_name = tempfile.mkstemp(suffix=".partial.wav", dir=cache)
                                os.close(fd)
                                seed_pending = Path(seed_name)
                                with raw.open('rb') as inp, seed_pending.open('wb') as dest:
                                    while True:
                                        check_cancel(cancel)
                                        block = inp.read(1024 * 1024)
                                        if not block:
                                            break
                                        dest.write(block)
                        except InterruptedError:
                            if seed_pending is not None: seed_pending.unlink(missing_ok=True)
                            raise
                        except (OSError, RuntimeError, ValueError):
                            if seed_pending is not None: seed_pending.unlink(missing_ok=True)
                            seed_pending = None
                    shutil.copyfile(normalized,name); check_cancel(cancel)
                    if ref is not None and not source_unchanged(ref, voice_stamp):
                        raise RuntimeError('Mẫu giọng đã thay đổi trong lúc tạo giọng; không lưu checkpoint.')
                    if ref in reference_digests and reference_fingerprint(ref, cancel) != reference_digests[ref]:
                        raise RuntimeError('Nội dung mẫu giọng đã thay đổi trong lúc lồng tiếng; hãy chạy lại.')
                    verify_model_profile()
                    if unity_source is not None and not source_unchanged(unity_source, borrowed[unity_source]):
                        raise RuntimeError('Checkpoint giọng đã thay đổi khi lưu')
                    check_cancel(cancel)
                    os.replace(name,cached)
                    if seed_pending is not None:
                        # Atomic no-clobber publication; never replace a valid
                        # unity rendition written concurrently by another task.
                        try:
                            os.link(seed_pending, unity_seed)
                        except OSError:
                            pass
                        else:
                            fit_stats["unity_speed_seeds"] += 1
                finally:
                    Path(name).unlink(missing_ok=True)
                    if seed_pending is not None: seed_pending.unlink(missing_ok=True)
            if cached is not None:
                base_reuse[cached] = (normalized, frames)
            if checkpoint_alias_key is not None and checkpoint_alias_clip is None:
                checkpoint_aliases[checkpoint_alias_key] = (normalized, selected, source_signature(normalized))
            if task_key is not None:
                task_reuse[task_key] = (normalized, frames, selected)
            files.append(normalized)
            durations.append(math.ceil(frames*1000/rate))
        stage_seconds["synthesis_and_cache"] = perf_counter() - phase_started
        phase_started = perf_counter()
        quality_report = None
        if quality_check and review_only:
            from .dubbing_quality import review_dubbing
            files, quality_report = review_dubbing(unique, files, selected_voices, temp,
                synthesize=synthesize, normalize=lambda a,b: run_audio_filter(a,b,speed,rate,cancel),
                validate=lambda p: validate_voice_audio(p,rate,cancel), retry=quality_retry, cancel=cancel, checkpoint_dir=checkpoint_dir,
                progress=(lambda d,t,m: progress(len(unique)+min(len(unique),int(len(unique)*d/max(1,t))),total_work,f'{m} {d}/{t}')) if progress and not quality_retry else ((lambda d,t,m: progress(len(unique),total_work,f'{m} {d}/{t}')) if progress else None))
            check_cancel(cancel)
            durations = [math.ceil(sf.info(str(p)).frames*1000/rate) for p in files]
            verified_clips = snapshot_clips(files)
            if progress: progress(fit_offset,total_work,'Đã đối chứng nội dung TTS')
            verify_clips(verified_clips)
        timing_cues = unique
        before_trim = durations.copy()
        pause_removed = [0]*len(unique)
        tail_removed = [0]*len(unique)
        recovery = ["not_needed"]*len(unique)
        natural_spans = None
        # Without a video duration, retain complete speech in a sequential audio-only
        # timeline. Timestamp-locked fitting is used only when a target video exists.
        if target_duration_ms is None:
            # Schedule measured PCM frames rather than rounding every clip up
            # to whole milliseconds. Keep real cue gaps and the 250 ms tail.
            natural_spans = []
            cursor = 0
            for cue, path in zip(unique, files):
                check_cancel(cancel)
                start = max(cursor, round(cue.start_ms*rate/1000))
                frames = sf.info(str(path)).frames
                natural_spans.append((start, frames))
                cursor = start + frames
            natural_end = cursor + rate//4
            plan = [(start*1000/rate, frames*1000/rate, 1.0) for start, frames in natural_spans]
            end_ms = math.ceil(natural_end*1000/rate)  # report in whole ms only
        else:
            if alignment_mode == 'natural_no_overlap':
                # Schedule in integer PCM frames. Ceil-to-ms per cue creates
                # cumulative artificial gaps and can reject a fitting render.
                natural_spans = []
                natural_end = round(target_duration_ms*rate/1000)
                cursor = 0
                for i, cue in enumerate(unique):
                    check_cancel(cancel)
                    start = max(cursor, round(cue.start_ms*rate/1000))
                    boundary = min(natural_end, round(unique[i+1].start_ms*rate/1000)
                                   if i+1 < len(unique) else natural_end)
                    source = files[i]
                    frames = sf.info(str(source)).frames
                    needed = max(0, frames-max(0, boundary-start))
                    if needed:
                        trimmed = temp/f'{i:05d}_natural_tail.wav'
                        old_frames = frames
                        clip, frames = reuse_transform(tail_reuse, source, trimmed,
                            lambda: trim_conflicting_tail(source, trimmed, needed, rate, cancel=cancel),
                            (rate, needed, 40), 'natural_tail_reuses')
                        if clip != source:
                            files[i] = clip
                            durations[i] = math.ceil(frames*1000/rate)
                            tail_removed[i] = round((old_frames-frames)*1000/rate, 3)
                            fit_stats['natural_tail_trimmed_cues'] += 1
                            fit_stats['natural_tail_removed_frames'] += old_frames-frames
                    natural_spans.append((start, frames))
                    cursor = start + frames
            if alignment_mode in ('safe','custom','adaptive'):
                limit = dubbing_speed_limit(alignment_mode, max_fit_speed)
                recovery_limit = 1.3 if alignment_mode == 'adaptive' else limit
                recovery_cues = unique
                if alignment_mode == 'adaptive':
                    from .dubbing_reflow import reflow
                    recovery_cues = reflow(unique,durations,target_duration_ms,limit=limit)
                for i, _, _, _ in timing_conflicts(recovery_cues,durations,target_duration_ms,min(1.3,limit)):
                    check_cancel(cancel)
                    trimmed=temp/f'{i:05d}_trim.wav'
                    source = files[i]
                    clip, frames = reuse_transform(padding_reuse, source, trimmed,
                        lambda: trim_digital_padding(source, trimmed, rate, cancel=cancel),
                        (rate, 40), "padding_reuses")
                    if clip != source:
                        files[i]=clip; durations[i]=math.ceil(frames*1000/rate)
                        fit_stats['trimmed_cues'] += 1
                # Only shorten internal digital silence when edge trimming is insufficient.
                if alignment_mode == 'adaptive':
                    recovery_cues = reflow(unique,durations,target_duration_ms,limit=limit)
                for i, _, available, _ in timing_conflicts(recovery_cues,durations,target_duration_ms,recovery_limit):
                    check_cancel(cancel)
                    if available<=0: continue
                    candidate=temp/f'{i:05d}_pause.wav'
                    old_frames=sf.info(str(files[i])).frames
                    needed=max(0,old_frames-math.floor(available*recovery_limit*rate/1000*.985))
                    source = files[i]
                    clip, frames = reuse_transform(pause_reuse, source, candidate,
                        lambda: compress_digital_pauses(source, candidate, needed, rate, cancel=cancel),
                        (rate, needed, 180), "pause_reuses")
                    if clip != source:
                        files[i]=clip; durations[i]=math.ceil(frames*1000/rate)
                        pause_removed[i]=round((old_frames-frames)*1000/rate)
                        fit_stats['pause_compressed_cues'] += 1
                # Expensive resynthesis only for substantially overlong cues in adaptive mode.
                fragment_limit = 1.60 if alignment_mode=='adaptive' else recovery_limit
                fragment_cues = unique
                if alignment_mode == 'adaptive':
                    from .dubbing_reflow import reflow
                    fragment_cues = reflow(unique,durations,target_duration_ms,limit=limit)
                for i, _, available, _ in timing_conflicts(fragment_cues,durations,target_duration_ms,fragment_limit):
                    check_cancel(cancel)
                    if available <= 0: continue
                    cue = unique[i]
                    selected = selected_voices[i]
                    if alignment_mode=='adaptive' and not recovery_fragments(cue.text):
                        recovery[i]='not_eligible'
                        continue
                    if progress: progress(fit_offset if review_only else len(unique),total_work,f'Thử tạo lại câu {original_rows[i]}')
                    candidate = files[i]
                    # Reuse a validated alternative between preflight and render.
                    alt_cache = None
                    if checkpoint_dir is not None and recovery_fragments(cue.text):
                        digest = hashlib.sha256()
                        digest.update(repr(('clause-recovery-v1', cue.text, selected, speed, rate) if model_profile is None else ('clause-recovery-rc504',model_profile,cue.text,selected,speed,rate,reference_digests.get(voice_bindings[selected][0],''))).encode())
                        with open(files[i], 'rb') as source_file:
                            while block := source_file.read(1024*1024):
                                check_cancel(cancel)
                                digest.update(block)
                        alt_cache = Path(checkpoint_dir)/('clauses-'+digest.hexdigest()+'.wav')
                        if alt_cache.exists():
                            try:
                                stamp = source_signature(alt_cache)
                                if validate_voice_audio(alt_cache, rate, cancel)+round(rate*.04)<sf.info(str(files[i])).frames and source_unchanged(alt_cache, stamp):
                                    borrowed[alt_cache] = stamp
                                    candidate, recovery[i] = alt_cache, 'cached'
                            except InterruptedError:
                                raise
                            except (ValueError, RuntimeError, OSError):
                                pass
                    if candidate == files[i]:
                        with require_tts_inventory(model_profile):
                            candidate, recovery[i] = retry_fragmented_speech(cue.text, selected, files[i], temp, i, speed, rate, cancel)
                        if candidate != files[i] and alt_cache is not None:
                            import shutil
                            fd, name = tempfile.mkstemp(suffix='.partial.wav', dir=alt_cache.parent)
                            os.close(fd)
                            try:
                                shutil.copyfile(candidate, name)
                                check_cancel(cancel)
                                verify_voice(selected)
                                ref = voice_bindings[selected][0]
                                if ref in reference_digests and reference_fingerprint(ref, cancel) != reference_digests[ref]:
                                    raise RuntimeError('Nội dung mẫu giọng đã thay đổi trong lúc lồng tiếng; hãy chạy lại.')
                                verify_model_profile()
                                os.replace(name, alt_cache)
                            finally:
                                Path(name).unlink(missing_ok=True)
                    if candidate != files[i]:
                        files[i] = candidate
                        durations[i] = math.ceil(sf.info(str(candidate)).frames*1000/rate)
                if alignment_mode == 'adaptive':
                    from .dubbing_reflow import reflow
                    timing_cues = reflow(unique,durations,target_duration_ms,limit=limit)
                    shifted = sum(a.start_ms != b.start_ms for a,b in zip(unique,timing_cues))
                    if shifted and progress:
                        progress(fit_offset if review_only else len(unique),total_work,f'Tự cân bằng khung audio: {shifted} câu (≤350 ms)')
                unresolved=timing_conflicts(timing_cues,durations,target_duration_ms,limit)
                if unresolved and not review_only:
                    details='; '.join(f'Câu {original_rows[i]}: {length/1000:.2f}s / {slot/1000:.2f}s, cần {tempo:.2f}×' for i,length,slot,tempo in unresolved[:20])
                    raise ValueError(f'{len(unresolved)} câu chưa khớp; chế độ {alignment_mode} chỉ cho phép {limit:.2f}×; sau khi rút khoảng lặng số; đã tạo các đoạn giọng, giữ checkpoint nếu bật. '+details + (' · Không đủ khoảng trống trong giới hạn dịch mốc audio ±350 ms; hãy kiểm tra câu hoặc chọn Timecode tuyệt đối (có thể giảm tự nhiên).' if alignment_mode=='adaptive' else ''))
            if review_only and natural_spans is not None:
                from dataclasses import replace
                timing_cues = [replace(cue, start_ms=start*1000/rate,
                                       end_ms=(start+frames)*1000/rate)
                               for cue,(start,frames) in zip(unique,natural_spans)]
            if review_only:
                # This review measures the synthesized/normalized audio, not a text-length estimate.
                # Actual FFmpeg tempo output is checked again during rendering.
                limit = None if alignment_mode=='strict' else dubbing_speed_limit(alignment_mode, max_fit_speed)
                rows=[]
                review_stamps = snapshot_clips(files)
                for i,(cue,length) in enumerate(zip(timing_cues,durations)):
                    available=min(target_duration_ms,timing_cues[i+1].start_ms if i+1<len(timing_cues) else target_duration_ms)-cue.start_ms
                    if alignment_mode == 'off': available=target_duration_ms-cue.start_ms
                    needed=max(1.,length/max(1,available))
                    blocked=cue.start_ms<0 or available<=0 or (limit is not None and needed>limit+1e-8)
                    if natural_spans is not None:
                        start_frame, frame_count = natural_spans[i]
                        boundary = min(natural_end, natural_spans[i+1][0] if i+1<len(unique) else natural_end)
                        capacity = boundary-start_frame
                        available = math.ceil(capacity*1000/rate)
                        needed = max(1., frame_count/max(1,capacity))
                        blocked = capacity < frame_count
                    status='review' if blocked else ('recovered' if before_trim[i]>available*(1.3 if alignment_mode=='adaptive' else (limit if limit is not None else 1.3)) and before_trim[i]>length else 'fit')
                    if tail_removed[i] and not blocked: status='recovered'
                    row=dict(tail_removed_ms=tail_removed[i],row=original_rows[i],available_ms=available,before_ms=before_trim[i],audio_ms=length,required_speed=round(needed,4),status=status,pause_removed_ms=pause_removed[i],clause_recovery=recovery[i])
                    if alignment_mode in ('adaptive','natural_no_overlap'):
                        row['accelerated'] = alignment_mode == 'adaptive' and needed > 1.3
                        row['start_ms'] = round(cue.start_ms) if natural_spans is not None else cue.start_ms
                        row['original_start_ms'] = unique[i].start_ms
                        row['shift_ms'] = round(cue.start_ms - unique[i].start_ms) if natural_spans is not None else cue.start_ms - unique[i].start_ms
                    row['slot_overflow_ms'] = max(0, length-available)
                    row['subtitle_overflow_ms'] = max(0, length-(unique[i].end_ms-unique[i].start_ms))
                    if alignment_mode in ('off','natural_no_overlap'): row['fitted_ms'] = length; row['overflow_ms'] = max(0,length-available); row['actual_speed'] = 1.0
                    if natural_spans is not None:
                        row['slot_overflow_ms'] = row['overflow_ms'] = math.ceil(max(0,frame_count-capacity)*1000/rate)
                    if quality_report: row['quality'] = quality_report['chunks'][i]
                    if emotion_rows: row.update(emotion=emotion_rows[i]['emotion'],selected_voice=selected_voices[i],acoustics=emotion_rows[i].get('acoustics'),relative_energy_db=emotion_rows[i].get('relative_energy_db'),relative_pitch_st=emotion_rows[i].get('relative_pitch_st'))
                    if verify_fit and not blocked and alignment_mode not in ('off','natural_no_overlap'):
                        tempo=needed
                        if reference_path is not None and transfer_dynamics and alignment_mode != 'off':
                            tempo=preferred_tempo(length,available,unique[i].end_ms,cue.start_ms,tempo,limit if limit is not None else 4.)
                        capacity=round((cue.start_ms+available)*rate/1000)-round(cue.start_ms*rate/1000)
                        adjusted, actual=fit_for_render(files[i],i,tempo,capacity,limit if limit is not None else float('inf'))
                        overflow=measured_overflow(adjusted,capacity,rate)
                        frames = sf.info(str(adjusted)).frames
                        row.update(fitted_ms=math.ceil(frames*1000/rate),actual_speed=round(actual,4),overflow_ms=math.ceil(overflow*1000/rate))
                        if alignment_mode == 'adaptive': row['accelerated'] = actual > 1.3
                        if overflow: row['status']='review'
                        measured_span(row,unique[i],frames,capacity,rate,round(cue.start_ms*rate/1000),verified=not overflow,base_speed=speed)
                    if verify_fit and progress: progress(fit_offset+i+1,total_work,f'Kiểm chứng căn khớp {i+1}/{len(unique)}')
                    from .timing_authority import dubbing_timing
                    if alignment_mode in ('off','natural_no_overlap') and verify_fit and not blocked:
                        if natural_spans is None:
                            start_frame = round(cue.start_ms*rate/1000)
                            capacity = round(target_duration_ms*rate/1000)-start_frame
                        frames=sf.info(str(files[i])).frames
                        measured_span(row,unique[i],frames,capacity,rate,start_frame,verified=frames<=capacity,base_speed=speed,exact_clock=natural_spans is not None)
                    if 'timing_authority' not in row:
                        row["timing_authority"] = dubbing_timing(row, unique[i], verified=False)
                    rows.append(row)
                if alignment_mode == 'off':
                    flag_unaligned_overlaps(unique, rows, cancel)
                if progress: progress(total_work,total_work,'Đã kiểm tra thời lượng TTS')
                check_cancel(cancel)
                verify_clips(review_stamps)
                verify_borrowed()
                return dict(rows=sorted(rows,key=lambda r:r['row']),mode=alignment_mode,limit=limit,duplicates_or_empty=len(cues)-len(unique),estimated_fit=not verify_fit, quality_model=quality_report['model'] if quality_report else None, **fit_stats)
            if natural_spans is not None:
                for i,(start,frames) in enumerate(natural_spans):
                    if start+frames > natural_end:
                        raise ValueError(f'Câu {original_rows[i]} vượt cuối video {(start+frames-natural_end)/rate:.2f}s khi giữ giọng tự nhiên; không xuất track thiếu lời.')
                plan = [(start*1000/rate, frames*1000/rate, 1.0) for start,frames in natural_spans]
                end_ms = target_duration_ms
            else:
                plan,end_ms=plan_cue_timing(timing_cues,durations,target_duration_ms,max_fit_speed,alignment_mode)
        planned_clips = snapshot_clips(files)
        # All synthesis and clause recovery have finished; do not retain TTS
        # alongside the final ASR review or timeline mixing.
        from .production_runtime import release_tts
        release_tts()
        if quality_check and not review_only:
            # Verify the actual selected clips, including any clause recovery,
            # before tempo fitting and atomic output publication.
            from .dubbing_quality import review_dubbing
            _, quality_report = review_dubbing(unique, files, selected_voices, temp,
                synthesize=synthesize, normalize=lambda a,b: run_audio_filter(a,b,speed,rate,cancel),
                validate=lambda p: validate_voice_audio(p,rate,cancel), retry=False, cancel=cancel, checkpoint_dir=checkpoint_dir,
                progress=(lambda d,t,m: progress(len(unique)+min(len(unique),int(len(unique)*d/max(1,t))),total_work,f'{m} {d}/{t}')) if progress else None)
            check_cancel(cancel)
            flagged = [original_rows[i] for i,row in enumerate(quality_report['chunks']) if row['review']]
            if flagged:
                raise ValueError(f'{len(flagged)} câu có sai khác ASR/TTS; chưa xuất audio. Cần rà soát câu: '+', '.join(map(str,flagged[:20]))+' (sai khác ASR không chứng minh lỗi TTS).')
            if progress: progress(fit_offset,total_work,'Đã đối chứng nội dung TTS')
        if reference_path is not None and transfer_dynamics and alignment_mode != 'off':
            # Prefer the original subtitle duration where feasible; never exceed
            # the established slot or configured speed ceiling. No speech cuts.
            limit = 4.0 if alignment_mode == 'strict' else dubbing_speed_limit(alignment_mode, max_fit_speed)
            for i, (start, length, tempo) in enumerate(plan):
                boundary = plan[i+1][0] if i+1<len(plan) else end_ms
                candidate = preferred_tempo(durations[i],boundary-start,unique[i].end_ms,start,tempo,limit)
                if candidate != tempo:
                    plan[i]=(start,min(boundary-start,math.ceil(durations[i]/candidate)),candidate)
        conflicts=[] if natural_spans is not None else audit_timeline_conflicts(unique,plan,end_ms)
        # In 'off' mode overlapping speech is explicitly permitted by the user.
        if alignment_mode == 'off' and target_duration_ms is not None:
            conflicts = [c for c in conflicts if 'chồng giọng' not in c]
        if conflicts:
            raise ValueError('Xung đột timeline: ' + '; '.join(conflicts[:8]))
        stage_seconds["timing_and_review"] = perf_counter() - phase_started
        phase_started = perf_counter()
        verify_clips(planned_clips)
        output_frames=natural_end if target_duration_ms is None else math.ceil(end_ms*rate/1000)
        # Exact target length; no huge reserve buffer and no sequential drift.
        compact_spool = output_frames > rate*600 and alignment_mode != 'off'
        track = (CompactPCMSpool(temp/'track.dat') if compact_spool else
                 np.zeros(output_frames,dtype=np.float32) if output_frames<=rate*600 else
                 np.memmap(temp/'track.dat',dtype='float32',mode='w+',shape=(output_frames,)))
        try:
            peak = 0.0
            mixed_until = 0
            mixed_overlap = False
            mixed_spans = []
            scanned_frames = 0
            previous_cue_end = -1
            fit_failures = []
            rendered_until = 0
            from .session_integrity import ClipEvidence
            from hashlib import sha256
            clip_evidence=ClipEvidence()
            render_rows = []
            sparse_export = compact_spool
            if isinstance(track, np.memmap) and not sparse_export:
                # Explicit initialization for platform-independent silence.
                for pos in range(0, output_frames, rate*10):
                    check_cancel(cancel)
                    track[pos:pos+rate*10] = 0
            for i,(start_ms,slot_ms,tempo) in enumerate(plan):
                if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng lồng tiếng')
                if progress: progress(fit_offset+i,total_work,f'Căn chỉnh {i+1}/{len(unique)}' + (f' · tăng tốc thích ứng {tempo:.2f}×' if alignment_mode == 'adaptive' and tempo>1.3 else ''))
                start=round(start_ms*rate/1000)
                slot_end=min(output_frames,round((start_ms+slot_ms)*rate/1000))
                if natural_spans is not None:
                    start = natural_spans[i][0]
                    slot_end = min(natural_end, natural_spans[i+1][0] if i+1<len(plan) else natural_end)
                elif target_duration_ms is not None and alignment_mode == 'off':
                    # Review and render share the same full remaining capacity.
                    slot_end = output_frames
                elif target_duration_ms is not None:
                    boundary = plan[i+1][0] if i+1 < len(plan) else end_ms
                    slot_end=min(output_frames,round(boundary*rate/1000))
                limit = dubbing_speed_limit(alignment_mode, max_fit_speed)
                if target_duration_ms is None or alignment_mode == 'off': limit=tempo
                verify_clips({files[i]: planned_clips[files[i]]})
                if natural_spans is not None:
                    # No fitting is needed on the exact, unity-speed PCM clock.
                    adjusted, tempo = files[i], 1.0
                else:
                    adjusted,tempo=fit_for_render(files[i],i,tempo,slot_end-start,limit)
                if reference_path is not None and prosody_source and transfer_dynamics and alignment_mode != 'off':
                    from .dub_prosody import match_dynamics
                    cue = unique[i]
                    # Bound per-cue analysis; long cues retain natural TTS dynamics.
                    isolated = previous_cue_end <= cue.start_ms and (i+1 == len(unique) or cue.end_ms <= unique[i+1].start_ms)
                    previous_cue_end = max(previous_cue_end, cue.end_ms)
                    if isolated and cue.end_ms-cue.start_ms <= 30000 and sf.info(str(adjusted)).frames <= rate*30:
                        with sf.SoundFile(str(reference_path)) as ref:
                            a = min(ref.frames, round(cue.start_ms*ref.samplerate/1000))
                            b = min(ref.frames, round(cue.end_ms*ref.samplerate/1000))
                            ref.seek(a)
                            original = ref.read(max(0,b-a),dtype='float32')
                            ref_rate = ref.samplerate
                        spoken,_ = sf.read(str(adjusted),dtype='float32')
                        shaped, applied = match_dynamics(spoken,original,rate,ref_rate)
                        if applied:
                            adjusted = temp/f'{i:05d}_prosody.wav'
                            sf.write(str(adjusted),shaped,rate,subtype='PCM_16')
                adjusted_stamp = clip_signature(adjusted)
                with sf.SoundFile(str(adjusted)) as f:
                    if natural_spans is not None and f.frames != natural_spans[i][1]:
                        raise RuntimeError('Số mẫu audio đã thay đổi sau khi lập lịch')
                    capacity = slot_end-start
                    if f.channels != 1 or f.samplerate != rate or f.frames <= 0 or capacity <= 0 or start < 0:
                        raise ValueError(f'Câu {original_rows[i]} có audio hoặc khung thời gian không hợp lệ sau căn chỉnh')
                    excess = measured_overflow_open(f, capacity, rate)
                    if excess:
                        fit_failures.append(f'Câu {original_rows[i]} vẫn vượt khung {excess/rate:.2f}s sau căn chỉnh; cần sửa phụ đề.')
                        continue
                    if timing_out is not None:
                        render_rows.append(dict(tail_removed_ms=tail_removed[i],row=original_rows[i],start_ms=round(start_ms) if natural_spans is not None else start_ms,original_start_ms=unique[i].start_ms,shift_ms=round(start_ms-unique[i].start_ms) if natural_spans is not None else start_ms-unique[i].start_ms,available_ms=math.ceil(capacity*1000/rate) if natural_spans is not None else round(capacity*1000/rate),before_ms=before_trim[i],audio_ms=durations[i],fitted_ms=math.ceil(f.frames*1000/rate),actual_speed=round(tempo,4),pause_removed_ms=pause_removed[i],clause_recovery=recovery[i]))
                    if timing_out is not None:
                        measured_span(render_rows[-1],unique[i],f.frames,capacity,rate,start,verified=True,base_speed=speed,exact_clock=natural_spans is not None)
                    pos = start
                    expected_end = start + min(f.frames, capacity)
                    if alignment_mode != 'off' and start < rendered_until:
                        raise ValueError(f'Câu {original_rows[i]} chồng giọng thực tế sau căn chỉnh')
                    rendered_until = max(rendered_until, expected_end)
                    cue_peak = 0.0
                    clip_hash=sha256() if timing_out is not None else None
                    if alignment_mode == "off" and expected_end > start:
                        mixed_overlap = mixed_overlap or start < mixed_until
                        mixed_until = max(mixed_until, expected_end)
                        mixed_spans.append((start, expected_end))
                    if sparse_export:
                        mixed_spans.append((start, expected_end))
                    while pos < expected_end:
                        check_cancel(cancel)
                        requested = min(rate*5, expected_end-pos)
                        data = f.read(requested, dtype='float32')
                        if len(data) != requested: raise ValueError('Audio câu bị thiếu dữ liệu khi xuất')
                        if not np.isfinite(data).all():
                            raise ValueError('Audio chứa mẫu không hợp lệ')
                        block_peak = float(np.max(np.abs(data)))
                        cue_peak = max(cue_peak, block_peak)
                        if clip_hash is not None: clip_hash.update(memoryview(data).cast('B'))
                        if alignment_mode == 'off':
                            track[pos:pos+len(data)] += data
                            if not mixed_overlap:
                                peak = max(peak, block_peak)
                        else:
                            if compact_spool:
                                track.append(data)
                            else:
                                track[pos:pos+len(data)] = data
                            peak = max(peak, block_peak)
                        pos += len(data)
                    if clip_hash is not None:
                        clip_evidence.record(clip_hash.digest(),original_rows[i],unique[i].text,start,expected_end)
                    if not clip_unchanged(adjusted, adjusted_stamp):
                        raise RuntimeError('Audio câu đã thay đổi khi ghép track')
                    if cue_peak < 0.0001:
                        fit_failures.append(f'Câu {original_rows[i]} mất tiếng sau căn chỉnh; cần kiểm tra audio.')
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng lồng tiếng')
            if fit_failures:
                raise ValueError(f'{len(fit_failures)} câu cần sửa sau khi thử căn chỉnh; không xuất track thiếu lời thoại. '+ '; '.join(fit_failures[:20]))
            # Preserve waveform shape when overlapping voices exceed full scale.
            # Disjoint clips have the same peak before and after addition.
            # Only overlapping clips require a scan of the final mixed track.
            if alignment_mode == "off" and mixed_overlap:
                peak, scanned_frames = occupied_mix_peak(track, mixed_spans, rate*10, cancel)
            if timing_out is not None and alignment_mode == 'off' and target_duration_ms is not None:
                flag_unaligned_overlaps(unique, render_rows, cancel)
            fit_stats["mix_peak_rescan_frames"] = scanned_frames
            fit_stats["mix_zero_init_frames_saved"] = output_frames if sparse_export else 0
            fit_stats["mix_intermediate_bytes_saved"] = (output_frames-track.frames)*4 if compact_spool else 0
            gain = min(1.0, 0.98 / peak) if peak else 1.0
            fd, pending_name = tempfile.mkstemp(suffix='.partial.wav', dir=target.parent)
            os.close(fd)
            pending = Path(pending_name)
            try:
                with sf.SoundFile(str(pending),'w',samplerate=rate,channels=1,subtype='PCM_16') as f:
                    if sparse_export:
                        for block in track.blocks(mixed_spans, output_frames, rate*10, gain, cancel):
                            f.write(block)
                    else:
                        for pos in range(0,output_frames,rate*10):
                            check_cancel(cancel)
                            block = track[pos:min(pos+rate*10,output_frames)]
                            f.write(block if gain == 1.0 else block * gain)
                info = sf.info(str(pending))
                if (info.frames != output_frames or info.samplerate != rate or
                        info.channels != 1 or info.format != 'WAV' or info.subtype != 'PCM_16'):
                    raise RuntimeError('Tệp lồng tiếng xuất ra không đúng định dạng hoặc số mẫu')
                if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng lồng tiếng')
                if reference_path is not None:
                    from .media_integrity import source_unchanged
                    if not source_unchanged(prosody_source, reference_signature):
                        raise RuntimeError('Nguồn âm thanh đã thay đổi khi lồng tiếng')
                verify_clips(planned_clips)
                verify_borrowed()
                os.replace(pending, target)
                if timing_out is not None:
                    stage_seconds["fit_mix_publish"] = perf_counter() - phase_started
                    timing_out.update(repeated_clips=clip_evidence.pairs,stage_seconds=stage_seconds, mode=alignment_mode, duration_ms=end_ms, output_frames=output_frames, sample_rate=rate, rows=sorted(render_rows,key=lambda r:r['row']), accelerated_count=sum(r['actual_speed']>1.3 for r in render_rows), max_actual_speed=max((r['actual_speed'] for r in render_rows),default=1.0), **fit_stats)
            finally:
                pending.unlink(missing_ok=True)
        finally:
            # Windows cannot remove a memory-mapped temp file while it is open.
            if compact_spool:
                track.close()
            elif isinstance(track, np.memmap):
                track._mmap.close()
            del track
    if progress: progress(total_work,total_work,'Hoàn thành lồng tiếng')
    return str(target)
