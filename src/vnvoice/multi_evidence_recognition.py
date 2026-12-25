"""RC1086: bounded cross-evidence triage; hints are not calibrated probabilities.

The existing recognizer, regional cache and completion controller remain owners
of inference and edits. This module does not create a parallel job or cache.
"""
from .recognition_evidence_audit import review_hints
from .asr_word_evidence import finite_number, valid_word_evidence

POLICY = 'rc1086-multi-evidence-v2'


def lexical_risk(row, language):
    """Moderate confidence + weak native words can warrant targeted review."""
    reasons = list(review_hints(row.text, round(row.start*1000), round(row.end*1000), (language or 'auto')))
    score = getattr(row, 'avg_logprob', None)
    words = getattr(row, 'words', None) or ()
    if finite_number(score) and words and valid_word_evidence(row):
        # A good average can hide a single substitution. Require a reliable
        # neighbouring token and a sharp drop, not just punctuation.
        if any(w.probability < .35 and any(ch.isalnum() for ch in w.word)
               and row.start <= w.start < w.end <= row.end
               and any(words[j].probability >= .8 for j in (i-1,i+1) if 0 <= j < len(words))
               for i,w in enumerate(words)):
            reasons.append('Độ tin cậy giảm mạnh tại một từ')
        elif -.99 <= score <= -.5 and any(w.probability < .5 for w in words):
            reasons.append('ASR và độ tin cậy từ cùng yếu')
    return tuple(reasons)


def guidance_routes(stamp, cues):
    """Split current guidance into lexical, timing and source-inspection routes.

    Typed timing or PCM conflicts must not become lexical ASR priority merely
    because their intervals overlap a cue. Untyped legacy review remains eligible.
    """
    from .completion_guidance import current_guidance
    from .speech_workspace import SpeechIntervalIndex
    g=current_guidance(stamp,cues) or {}
    labels={(a,b):set(kinds) for a,b,kinds in g.get('review_labels',())}
    groups={'lexical':[], 'timing':[], 'acoustic':[]}
    for a,b in g.get('review_windows',()):
        kinds=labels.get((a,b),set())
        if kinds & {'cue_no_activity','cue_low_activity','residual_pcm_conflict'}:
            groups['acoustic'].append((a,b))
        elif any(k.startswith('timing_') or k=='residual_alignment' for k in kinds):
            groups['timing'].append((a,b))
        elif not kinds:
            groups['lexical'].append((a,b))
        # residual_checkpoint / residual_partial belong to gap recovery,
        # not within-cue lexical review.
    return {key:SpeechIntervalIndex(rows) for key,rows in groups.items()}


def cue_priorities(cues, stamp, language='auto', *, routes=None):
    """Only exact-snapshot lexical guidance may boost automatic review."""
    routes=guidance_routes(stamp,cues) if routes is None else routes
    scores={}
    for i,c in enumerate(cues):
        labels=list(review_hints(c.text,c.start_ms,c.end_ms,(language or 'auto')))
        if routes['lexical'].covered_ms(c.start_ms,c.end_ms)>0:
            labels.append('ASR trước đó còn nghi vấn')
        if labels:
            scores[i]=(min(20,4*len(labels)),tuple(labels))
    return scores


def cue_review_routes(cues, stamp, full_spans=None, *, routes=None):
    """Route known conflicts to listening/timing without claiming a VAD silence."""
    from .speech_workspace import SpeechIntervalIndex
    routes=guidance_routes(stamp,cues) if routes is None else routes
    full=SpeechIntervalIndex(full_spans or ())
    result={}
    for i,c in enumerate(cues):
        a,b=c.start_ms,c.end_ms
        if b<=a:continue
        if routes['acoustic'].covered_ms(a,b)>0:
            result[i]='acoustic_conflict'
        elif routes['timing'].covered_ms(a,b)>0:
            result[i]='timing_conflict'
        elif full.spans and b-a>=100 and full.covered_ms(a,b)*2<b-a:
            result[i]='low_vad_support'
    return result


def confirmation_options(opts):
    """Distinct decode policy, same model (not independent ASR)."""
    result = dict(opts)
    beam = opts['beam_size']
    result['beam_size'] = min(10, max(6, beam+2)) if beam < 10 else 5
    result['patience'] = 1.3 if opts['patience'] != 1.3 else 1.0
    return result


def assess_views(original, first, second=None):
    """No text edit on a disagreement between two decoding policies."""
    from .recognition_agreement import text_agrees, text_key
    from .recognition_loop_guard import loop_risk
    if loop_risk(first) or (second is not None and loop_risk(second)):
        return '', 'confirmation_required' if second is None else 'unresolved_conflict'
    if text_agrees(original, first):
        return first, 'original_agreement'
    if second is None:
        return '', 'confirmation_required'
    if text_key(first) and text_agrees(first, second):
        return first, 'candidate_agreement'
    if not text_key(first) and text_agrees(original, second):
        return second, 'original_agreement'
    return '', 'unresolved_conflict'


def full_scan_needed(stamp, spans):
    from .speech_workspace import speech_map_scope
    return spans is not None and speech_map_scope(stamp) != 'full' and (stamp or {}).get('full_scan_attempted') is not True


def supported_core_text(wav, rows, start_ms, end_ms, *, cancel=None):
    """Check token PCM from one bounded read; fail closed on truncated source.

    Preserve sample-cell floor/ceil semantics of digital_silence. No RMS gate.
    """
    import math, wave
    from .cue_review_context import core_text
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng PCM')
    try: rows=tuple(rows)
    except TypeError: return ''
    text=core_text(rows,start_ms,end_ms)
    if not text: return ''
    a,b=start_ms/1000,end_ms/1000
    intervals=[]
    for row in rows:
        if row.end<=a or row.start>=b:continue
        words=getattr(row,'words',None) or ()
        if words:
            intervals.extend((w.start,w.end) for w in words if a<=w.start<w.end<=b)
        else:
            intervals.append((max(a,row.start),min(b,row.end)))
    if not intervals:return ''
    samples=[(math.floor(lo*16000),math.ceil(hi*16000)) for lo,hi in intervals]
    left=min(x for x,_ in samples);right=max(y for _,y in samples)
    with wave.open(str(wav),'rb') as reader:
        channels=reader.getnchannels()
        if reader.getsampwidth()!=2 or reader.getframerate()!=16000 or channels not in (1,2):
            return ''
        if not 0<=left<right<=reader.getnframes():return ''
        # Explicit worker windows max 25 s; keep a public-call fallback bounded.
        if right-left>26*16000:
            width=channels*2
            for lo,hi in samples:
                active=False
                reader.setpos(lo)
                while lo<hi:
                    if cancel is not None and cancel.is_set():raise InterruptedError('Đã hủy kiểm chứng PCM')
                    n=min(16000,hi-lo)
                    block=reader.readframes(n)
                    if len(block)!=n*width:return ''
                    active=active or block.count(b'\x00')!=len(block)
                    lo+=n
                if not active:return ''
            return text
        reader.setpos(left)
        data=reader.readframes(right-left)
        width=channels*2
        if len(data)!=(right-left)*width:return ''
        for lo,hi in samples:
            if cancel is not None and cancel.is_set():raise InterruptedError('Đã hủy kiểm chứng PCM')
            if hi<=lo or data.count(b'\x00',(lo-left)*width,(hi-left)*width)==(hi-lo)*width:return ''
    return text


def acoustic_cue_priorities(cues, spans, duration_ms, language='auto'):
    """Conservative within-cue triage using a validated full speech map.

    Relative text density is a review hint, never proof of omitted words.
    Compare only against sufficiently many cues of the same source language.
    No negative inference from missing or empty speech maps.
    """
    from statistics import median
    from .speech_workspace import SpeechIntervalIndex
    from .word_acoustic_audit import audit_words
    if spans is None:
        return {}
    try:
        spans = tuple(spans)
    except TypeError:
        return {}
    if not spans or audit_words([], spans, duration_ms) is None:
        return {}
    index = SpeechIntervalIndex(spans)
    from unicodedata import normalize, name
    samples = {}
    cohorts = {}
    for i,c in enumerate(cues):
        a,b = c.start_ms,c.end_ms
        if not 0 <= a < b <= duration_ms:
            continue
        speech = index.covered_ms(a,b)
        text = normalize("NFC", c.text)
        chars = sum(ch.isalnum() for ch in text)
        # Compare like scripts only; Latin words and Han characters have
        # different typical densities even in the same source.
        letters = [name(ch, "") for ch in text if ch.isalpha()]
        han = sum("CJK" in n for n in letters)
        latin = sum("LATIN" in n for n in letters)
        cohort = "han" if han and han >= .8*len(letters) else "latin" if latin and latin >= .8*len(letters) else None
        if speech >= 1200 and speech >= .65*(b-a) and chars and cohort:
            samples[i] = (speech,chars,1000*chars/speech,cohort)
            cohorts.setdefault(cohort, []).append(1000*chars/speech)
    typical = {k:median(v) for k,v in cohorts.items() if len(v)>=5}
    return {i:(8,('within_cue_sparse_relative',)) for i,(speech,chars,rate,cohort) in samples.items()
            if cohort in typical and speech >= 2200 and rate < .45*typical[cohort]
            and typical[cohort]*speech/1000-chars >= 5}


def weak_core_word(rows, start_ms, end_ms):
    """Low native word confidence vetoes certification, never invents text."""
    return any(finite_number(w.probability) and w.probability < .35
               for row in rows for w in (getattr(row,'words',None) or ())
               if start_ms/1000 <= w.start < w.end <= end_ms/1000
               and hasattr(w, 'probability'))


def boundary_vote(rows, start_ms, end_ms):
    """Context that crosses an edge can contradict a match but never supply an edit."""
    from .recognition_agreement import joined_text
    a,b=start_ms/1000,end_ms/1000
    active=[r for r in rows if r.start<b and a<r.end]
    if not active or not any(r.start<a or r.end>b for r in active):
        return None
    if any(not valid_word_evidence(r,require_probability=False) or
           not getattr(r,'words',None) or
           any(w.end<=a or w.start>=b for w in r.words)
           for r in active):
        return ''
    return joined_text(active)


def resolve_review(original, first, second, *, boundary=None, weak=False):
    from .recognition_agreement import text_agrees
    from .recognition_loop_guard import loop_risk
    if any(loop_risk(t) for t in (first,second,boundary)):
        return '', 'unresolved_conflict'
    if weak:
        return '', 'unresolved_weak_word'
    if boundary is not None:
        if not (text_agrees(original, boundary) and text_agrees(original, second)):
            return '', 'unresolved_boundary'
        return original, 'boundary_agreement'
    if first and text_agrees(original,first) and not text_agrees(first,second):
        return '', 'unresolved_conflict'
    return assess_views(original,first,second)


def silent_padding_consensus(wav, padded, core, bounds, target, other, *, cancel=None):
    """Admit a review proposal only if both windows contain identical signal.

    The decoder may align an edge word into zero padding. Check every token
    against original PCM in both views. Never clip, splice or retime words.
    """
    import wave
    from .recognition_director import digital_silence
    from .recognition_agreement import text_agrees
    left,right=bounds
    a,b=target
    if not (0<=left<=a<b<=right and bounds!=target and other and padded and core):
        return False
    for row in (*padded,*core):
        if not getattr(row,'words',None) or not valid_word_evidence(row):
            return False
        if any(w.probability<.5 or w.end<=a/1000 or w.start>=b/1000 for w in row.words):
            return False
    with wave.open(str(wav),'rb') as reader:
        for lo,hi in ((left,a),(b,right)):
            if hi>lo and not digital_silence(reader,lo/1000,hi/1000,cancel=cancel):
                return False
    return (text_agrees(other,supported_core_text(wav,padded,left,right,cancel=cancel))
            and text_agrees(other,supported_core_text(wav,core,a,b,cancel=cancel)))
