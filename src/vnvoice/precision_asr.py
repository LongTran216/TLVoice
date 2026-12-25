"""Conservative ASR timestamp and digital-silence checks (no extra model)."""
import math
import wave
import struct


def pcm_rms(block):
    values = [v[0] for v in struct.iter_unpack("<h", block)]
    return math.sqrt(sum(v*v for v in values) / len(values)) if values else 0

def pcm_peak(block):
    return max((abs(v[0]) for v in struct.iter_unpack("<h", block)), default=0)


def valid_interval(start, end):
    try:
        return math.isfinite(start) and math.isfinite(end) and end > start
    except (TypeError, ValueError):
        return False


def trusted_segment_words(segment, *, tolerance=.25):
    """Accept complete, structurally valid native words; otherwise keep segment."""
    from .asr_word_evidence import valid_word_evidence
    if not valid_interval(getattr(segment, 'start', None), getattr(segment, 'end', None)):
        return []
    if not valid_word_evidence(segment, require_probability=False):
        return []
    words = getattr(segment, 'words', None) or []
    if any(w.start < segment.start-tolerance or w.end > segment.end+tolerance for w in words):
        return []
    return list(words)


def word_bounds(segment):
    words = trusted_segment_words(segment)
    return (words[0].start, words[-1].end) if words else (segment.start, segment.end)


def reject_silent_segments(segments, wav_path, cancel=None):
    """Reject low-confidence ASR only with complete exact-zero PCM evidence."""
    from .recognition_director import digital_silence
    with wave.open(str(wav_path), 'rb') as wav:
        if (wav.getsampwidth(), wav.getnchannels(), wav.getframerate()) != (2, 1, 16000):
            return list(segments)
        duration = wav.getnframes()/16000
        kept = []
        for seg in segments:
            if cancel is not None and cancel.is_set():
                raise RuntimeError('Tác vụ nhận dạng đã bị hủy')
            if not valid_interval(seg.start, seg.end):
                continue
            ns = getattr(seg, 'no_speech_prob', None)
            lp = getattr(seg, 'avg_logprob', None)
            if not (isinstance(ns, (int, float)) and not isinstance(ns, bool)
                    and .8 <= ns <= 1 and isinstance(lp, (int, float))
                    and not isinstance(lp, bool) and math.isfinite(lp) and lp <= -1
                    and 0 <= seg.start < seg.end <= duration):
                kept.append(seg); continue
            lo, hi = max(0., seg.start-.1), min(duration, seg.end+.1)
            if hi-lo > 30 or not digital_silence(wav, lo, hi, cancel=cancel):
                kept.append(seg)
        return kept


def split_word_segments(segments, *, protect_fragments=False):
    """Split only when complete word text is available; preserve original otherwise."""
    from types import SimpleNamespace
    for seg in segments:
        words = trusted_segment_words(seg)
        if not words:
            yield seg; continue
        groups = [[]]
        for w in words:
            g = groups[-1]
            if g and (w.start-g[-1].end >= .45 or w.end-g[0].start > 4.8 or
                      (g[-1].word.rstrip().endswith(("。", "！", "？", "!", "?", "；", ";"))
                       and g[-1].end-g[0].start >= .65 and w.start >= g[-1].end)):
                groups.append([])
            groups[-1].append(w)
        if protect_fragments and len(groups)>1:
            # Only repair boundaries introduced inside this ASR segment. Never
            # merge across a sentence ending or a substantial acoustic pause.
            i=0
            while i<len(groups):
                g=groups[i]
                tiny=g[-1].end-g[0].start<.7 or sum(c.isalnum() for w in g for c in w.word)<=1
                if not tiny:
                    i+=1; continue
                def compatible(left,right):
                    return (0<=right[0].start-left[-1].end<=.65 and
                            right[-1].end-left[0].start<=6 and
                            not left[-1].word.rstrip().endswith(('。','！','？','!','?','；',';','.')))
                if i>0 and compatible(groups[i-1],g):
                    groups[i-1].extend(g); groups.pop(i); i=max(0,i-1)
                elif i+1<len(groups) and compatible(g,groups[i+1]):
                    g.extend(groups.pop(i+1))
                else: i+=1
        for index, g in enumerate(groups):
            yield SimpleNamespace(source_start=min(seg.start,g[0].start) if index==0 else g[0].start, source_end=max(seg.end,g[-1].end) if index==len(groups)-1 else g[-1].end, start=g[0].start,end=max(w.end for w in g),text=''.join(w.word for w in g),words=g,avg_logprob=getattr(seg,'avg_logprob',0),no_speech_prob=getattr(seg,'no_speech_prob',0))
