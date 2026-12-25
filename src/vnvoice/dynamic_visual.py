"""RC148: bounded visual scheduling and optional acoustic confirmation of OCR hints.

A visual hint is not evidence of speech. Only VAD-confirmed samples enter the
primary speech map. No OCR text is passed to Whisper as a prompt.
"""
from collections import defaultdict
import math


def uniform_light_shift(a, b):
    """Only allow a tiny *uniform* brightness change, never changed edges.

    This is not exact pixel identity and may change OCR thresholding; callers
    must require a confident nonempty anchor and force frequent new reads.
    """
    import numpy as np
    if a.shape != b.shape or a.dtype != np.uint8 or b.dtype != np.uint8 or a.size == 0:
        return False
    # Reject changed endpoints before allocating a full signed difference.
    shift = int(a.flat[0]) - int(b.flat[0])
    if abs(shift) > 3 or int(a.flat[-1]) - int(b.flat[-1]) != shift:
        return False
    if shift == 0:
        return np.array_equal(a, b)
    delta = np.subtract(a, b, dtype=np.int16)
    return int(delta.min()) == int(delta.max()) == shift


def read_group(group, reader, cache, cancel=None, *, allow_light_reuse=True):
    """Batch anchors, then independently read any candidate with weak anchor.

    Preserve all frame indices. Force an independent anchor after at most two
    grid ticks; exact duplicates remain handled by the existing cache.
    """
    from .video_ocr import check_cancel
    anchors = []
    assignments = []
    for i, img in group:
        check_cancel(cancel)
        if (allow_light_reuse and anchors and i-anchors[-1][0] <= 2
                and uniform_light_shift(anchors[-1][1], img)):
            assignments.append((len(anchors)-1, int(anchors[-1][1].flat[0]) == int(img.flat[0])))
        else:
            anchors.append((i,img)); assignments.append((len(anchors)-1, True))
    anchor_keys=[cache.key(img) for _,img in anchors]
    if hasattr(reader, 'batch'):
        cache.prefetch([img for _,img in anchors], cancel=cancel,keys=anchor_keys)
    values = []
    for (_, img),key in zip(anchors,anchor_keys):
        check_cancel(cancel)
        values.append(cache.read_key(img,key))
    fallback=[]; results=[]
    for (i,img), (j, exact) in zip(group, assignments):
        check_cancel(cancel)
        anchor_i, _ = anchors[j]
        text, score = values[j]
        if i == anchor_i:
            results.append((i,text,score,False))
        elif exact:
            results.append((i,text,score,False))
        elif str(text).strip() and math.isfinite(float(score)) and float(score) >= .95:
            results.append((i,text,score,True))
        else:
            fallback.append((len(results),img)); results.append((i,None,None,False))
    fallback_keys=[cache.key(img) for _,img in fallback]
    if fallback and hasattr(reader,'batch'):
        cache.prefetch([img for _,img in fallback], cancel=cancel,keys=fallback_keys)
    for (pos,img),key in zip(fallback,fallback_keys):
        check_cancel(cancel)
        text,score=cache.read_key(img,key); results[pos]=(results[pos][0],text,score,False)
    return results


def visual_hints(rows):
    """Strong multi-frame visual observations only; no text leaves this stage."""
    out=[]
    for r in rows:
        try:
            a,b=r['start_ms'],r['end_ms']
            if (type(a) is int and type(b) is int and 0<=a<b and 250<=b-a<=8000
                    and not r.get('review',True) and r.get('count',0)>=2
                    and math.isfinite(float(r.get('confidence',0))) and r['confidence']>=.9
                    and str(r.get('text','')).strip()):
                out.append((a,b))
        except (TypeError, ValueError, KeyError):
            continue
    return sorted(set(out))


def confirm_visual_hints(wav, spans, hints, options, cancel=None, *, gate=None):
    """Dovetail strong OCR regions with *uncovered* PCM, then independently VAD.

    Two windows/minute, max four seconds/window; skip digital silence. Never
    remove existing VAD spans or create speech solely from OCR timestamps.
    """
    import wave
    import numpy as np
    from bisect import bisect_right
    from .speech_first import RATE, union, check
    base=union(spans); ends=[b for _,b in base]
    report=dict(hints=len(hints), candidates=0, scanned=0, deferred=0, silent=0, confirmed=0, confirmed_samples=0)
    extra=[]; used=defaultdict(int)
    with wave.open(str(wav),'rb') as f:
        if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(RATE,1,2):
            raise ValueError('Visual guidance cần PCM mono 16 kHz')
        total=f.getnframes(); candidates=[]
        for a,b in hints:
            check(cancel)
            if type(a) is not int or type(b) is not int or not 0<=a<b: continue
            lo,hi=min(total,a*RATE//1000),min(total,b*RATE//1000)
            cursor=lo
            for j in range(bisect_right(ends,lo),len(base)):
                x,y=base[j]
                if x>=hi: break
                if x>cursor: candidates.append((cursor,min(x,hi)))
                cursor=max(cursor,y)
                if cursor>=hi: break
            if cursor<hi: candidates.append((cursor,hi))
        # Merge duplicate OCR cues before spending the acoustic budget.
        windows=[]
        for a,b in union(candidates):
            while b-a>=RATE//4:
                hi=min(b,a+4*RATE,(a//(60*RATE)+1)*60*RATE)
                if hi-a>=RATE//4: windows.append((a,hi))
                a=hi
        report['candidates']=len(windows)
        for a,b in windows:
            check(cancel)
            bucket=a//(60*RATE)
            if used[bucket]>=2:
                report['deferred']+=1; continue
            f.setpos(a); pcm=np.frombuffer(f.readframes(b-a),dtype='<i2')
            if not np.any(pcm):
                report['silent']+=1; continue
            used[bucket]+=1; report['scanned']+=1
            if gate is None:
                from faster_whisper.vad import get_speech_timestamps, VadOptions
                config=VadOptions(**(dict(options)|{'speech_pad_ms':0,'threshold':max(.25,float(options.get('threshold',.5))-.1)}))
                def gate(x):
                    from .speech_evidence import detect_spans
                    return detect_spans(get_speech_timestamps, x, config, RATE, cancel=cancel)
            x=pcm.astype(np.float32)/32768
            for lo,hi in gate(x):
                lo,hi=max(0,int(lo)),min(len(x),int(hi))
                if hi>lo: extra.append((a+lo,a+hi))
    check(cancel)
    extra=union(extra); report['confirmed']=len(extra);report['confirmed_samples']=sum(b-a for a,b in extra)
    return union(base+extra),report
