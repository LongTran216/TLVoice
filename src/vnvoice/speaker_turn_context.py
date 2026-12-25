"""Bounded local acoustic recovery inside a single uncontested diarized turn.

Never changes cue boundaries or replaces accepted direct labels. A turn is
supporting evidence, not proof of identity; require a matching local vote.
"""
from math import isfinite
import numpy as np


def recover_turn_votes(regions, assessments, results, timing, audio, turns,
                       classifier, gate, *, cancel=None, budget=32, rate=16000, excluded=()):
    from .voice_classifier import LABELS, UNKNOWN, vote_windows, call_speech_gate
    from .speaker_quality import SpeakerTurnIndex
    from .speaker_identity import turn_vote_candidates
    from .speech_timing import normalize_spans
    if not len(regions)==len(assessments)==len(results)==len(timing):
        raise ValueError('Số dòng bằng chứng không khớp')
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng lượt nói')
    if gate is None: return {}
    eligible=turn_vote_candidates(regions, assessments, results, timing)
    index=SpeakerTurnIndex(turns)
    recovered={}; cache={}; spent=0; scanned=0
    pending={}
    excluded=set(excluded)
    for i,(r,a,v,ev) in enumerate(zip(regions,assessments,results,timing)):
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng lượt nói')
        if i in excluded or i not in eligible: continue
        label,score=v
        # Require the entire cue inside one actual turn, not just a neighbouring cue.
        candidates=index.intersecting(*r)
        containing=[t for t in candidates if t.speaker==a.speaker and t.start_ms<=r[0] and t.end_ms>=r[1]]
        if not containing: continue
        t=min(containing,key=lambda t:(t.end_ms-t.start_ms,t.start_ms))
        if t.support_score is not None and (not isfinite(t.support_score) or not .85<=t.support_score<=1): continue
        # Fixed blocks enable sharing of acoustic evidence across neighbouring cues.
        center=(r[0]+r[1])//2
        left=max(t.start_ms, min(t.end_ms-4000,t.start_ms+((center-t.start_ms)//2000)*2000-1000))
        right=min(t.end_ms,left+4000)
        if not (left<=r[0]<r[1]<=right and right-left>=2000 and 0<=left<right<=len(audio)*1000/rate): continue
        if any(z.speaker!=a.speaker for z in index.intersecting(left,right)): continue
        key=(left,right,a.speaker)
        pending.setdefault(key, []).append((i,label,score,a.score))
    # Prefer blocks that can resolve more eligible cues for the same inference cost.
    # Ties retain source order; no predicted context label is used for ranking.
    for key, rows in sorted(pending.items(), key=lambda item: -len(item[1])):
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng lượt nói')
        left,right,_=key
        if key not in cache:
            if spent+2>budget or scanned>=budget//2: continue
            scanned+=1
            cache[key]=(UNKNOWN,0.)  # Remember unusable blocks too.
            x=np.asarray(audio[round(left*rate/1000):round(right*rate/1000)],dtype=np.float32)/32768
            if not np.isfinite(x).all() or np.sqrt(np.mean(x*x))<.003 or np.mean(np.abs(x)>=.999)>.005: continue
            spans=normalize_spans(call_speech_gate(gate,x,cancel),len(x))
            # Rank independent samples before inference, not by predicted label.
            from .voice_sample_quality import select_context_samples
            samples=select_context_samples(x,spans,rate)
            if len(samples)!=2 or spent+2>budget: continue
            spent+=2; flags=[]
            result=vote_windows(samples,classifier,cancel,diagnostics=flags)
            cache[key]=result if 'strong_window_consensus' in flags else (UNKNOWN,0.)
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng lượt nói')
        context_label,context_score=cache[key]
        for i,label,score,assessment_score in rows:
            if context_label==label:
                recovered[i]=(label,min(score,context_score,assessment_score))
    return recovered
