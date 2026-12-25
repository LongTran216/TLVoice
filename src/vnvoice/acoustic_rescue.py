"""Bounded, proposal-only acoustic rescue after existing deep gap recovery.

Local level adaptation and soft stationary-noise attenuation preserve sample
geometry. Neither is source separation nor independent speech evidence.
"""
import numpy as np
from .speech_first import check

RATE=16000
POLICY='rc1086-acoustic-rescue-v5'


def level_view(audio):
    """Smooth gain, no noise gate; quiet samples must not disappear."""
    x=np.asarray(audio,dtype=np.float32)
    if x.ndim!=1 or not len(x) or not np.isfinite(x).all() or not np.any(x):return x
    n=len(x); width=640
    padded=np.pad(x,(0,(-n)%width))
    rms=np.sqrt(np.mean(padded.reshape(-1,width)**2,axis=1))
    # Bound the gain for very quiet speech, without scaling full-scale peaks.
    gains=np.clip(.065/np.maximum(rms,1e-5),1.,32.)
    gains=np.minimum(gains,.85/np.maximum(np.max(np.abs(padded.reshape(-1,width)),axis=1),1e-5))
    curve=np.interp(np.arange(n),np.arange(len(gains))*width+width/2,gains)
    y=x*curve
    peak=float(np.max(np.abs(y)))
    if peak>.95:y*=.95/peak
    return y.astype(np.float32)


def noise_view(audio):
    """Soft spectral floor suppression, no hard mask. Exact length."""
    try:
        from scipy.signal import stft, istft
    except ImportError:
        from .stationary_noise import reduce_stationary_noise
        return level_view(reduce_stationary_noise(audio))
    x=np.asarray(audio,dtype=np.float32)
    if x.ndim!=1 or len(x)<1024 or not np.isfinite(x).all() or not np.any(x):return x
    _,_,z=stft(x,fs=RATE,nperseg=512,noverlap=384,boundary='zeros',padded=True)
    magnitude=np.abs(z)
    floor=np.percentile(magnitude,20,axis=1,keepdims=True)
    # Never fully suppress any bin (including sustained tonal speech).
    mask=np.maximum(.40,1.-1.25*floor/np.maximum(magnitude,1e-9))
    _,y=istft(z*mask,fs=RATE,nperseg=512,noverlap=384,boundary=True)
    if len(y)<len(x):return x
    y=y[:len(x)].astype(np.float32)
    if not np.isfinite(y).all() or np.linalg.norm(y)<.25*np.linalg.norm(x):return x
    return level_view(y)


def acoustic_hint(x):
    """Evidence for choosing a route, not proof of speech/non-speech."""
    from .background_intelligence import profile
    if not np.any(x):return 'digital_zero'
    rms=float(np.sqrt(np.mean(x*x)))
    p=profile(x)
    if rms<.015:return 'quiet'
    if p['kind'] in ('out_of_band','stable_spectrum'):return 'background_or_tonal'
    return 'unresolved_activity'


def vad_support(audio,lo,target,cancel=None):
    """Advisory Silero vote within target, not a definitive silence decision."""
    try:
        from faster_whisper.vad import VadOptions,get_speech_timestamps
        from .speech_evidence import detect_spans
        options=VadOptions(threshold=.30,min_speech_duration_ms=90,min_silence_duration_ms=120,speech_pad_ms=0)
        spans=detect_spans(get_speech_timestamps,audio,options,RATE,cancel=cancel)
        a,b=(target[0]-lo)*16,(target[1]-lo)*16
        return sum(max(0,min(b,y)-max(a,x)) for x,y in spans)>=1440
    except InterruptedError:raise
    except (ImportError,RuntimeError,OSError,ValueError):return None


def distinct(a,b):
    if a.shape!=b.shape:return True
    return bool(np.max(np.abs(a-b))>1e-5 and np.linalg.norm(a-b)>.08*max(np.linalg.norm(a),1e-9))


def _decode(model,stream,x,lo,target,language,opts,budget,cancel,beam):
    from .deep_gap_recovery import project_row,has_pcm_signal
    from .recognition_agreement import text_key
    from .asr_word_evidence import valid_word_evidence
    from .video_tools import Cue
    check(cancel)
    duration=len(x)/RATE
    if not budget.claim(duration):return None
    rows,_=model.transcribe(x,language=language,beam_size=beam,patience=max(1.,opts['patience']),
        vad_filter=False,word_timestamps=True,temperature=0.,condition_on_previous_text=False,no_speech_threshold=.75)
    candidates=[]
    for r in rows:
        check(cancel)
        if not valid_word_evidence(r,duration) or not getattr(r,'words',None):continue
        projected=project_row(r,lo,*target,duration)
        if projected is None or not text_key(projected.text) or not projected.words:continue
        if min(w.probability for w in projected.words)<.55:continue
        if any(not has_pcm_signal(stream,round(w.start*RATE),round(w.end*RATE),cancel) for w in projected.words if round(w.start*RATE)<round(w.end*RATE)):
            continue
        a,b=round(projected.start*1000),round(projected.end*1000)
        if target[0]<=a<b<=target[1]:
            candidates.append(Cue(a,b,projected.text.strip()))
    check(cancel)
    candidates.sort(key=lambda c:c.start_ms)
    if any(a.end_ms>b.start_ms for a,b in zip(candidates,candidates[1:])):return []
    return candidates


def consensus(first,second):
    """Mutually unique lexical and native time agreement; never invent times."""
    from .recognition_agreement import text_agrees
    pairs=[]
    for i,a in enumerate(first):
        for j,b in enumerate(second):
            overlap=max(0,min(a.end_ms,b.end_ms)-max(a.start_ms,b.start_ms))
            extent=max(a.end_ms,b.end_ms)-min(a.start_ms,b.start_ms)
            if text_agrees(a.text,b.text) and extent and overlap/extent>=.5 and abs(a.start_ms-b.start_ms)<=200 and abs(a.end_ms-b.end_ms)<=200:
                pairs.append((i,j))
    return [first[i] for i,j in pairs if sum(k==i for k,_ in pairs)==1 and sum(k==j for _,k in pairs)==1]


def rescue(model,stream,regions,cues,language,opts,budget,cancel=None):
    from .deep_gap_recovery import residual_windows
    from .dialogue_recovery import _pcm
    report=dict(policy=POLICY,targets=[],calls=0,proposals=0,deferred=0,coherent_views=0)
    if language=='auto':return [],report
    # Only residuals no longer than 3 s; longer regions remain eligible for
    # the existing independent ASR or manual review, not arbitrarily split words.
    # Keep original selected boundaries even when geometry union merges
    # adjacent targets. A wholly unrecognized target outranks edge padding.
    targets=[]
    for lo,hi in regions:
        parts=residual_windows([(lo,hi)],cues,minimum=200)
        for a,b in parts:targets.append((a,b,0 if (a,b)==(lo,hi) else 1))
    ranked=[]
    for a,b,partial in targets:
        check(cancel)
        if b-a>3000:report['deferred']+=1;continue
        core=_pcm(stream,a*16,b*16)
        hint=acoustic_hint(core)
        if hint=='digital_zero':
            report['targets'].append(dict(start=a,end=b,hint=hint,status='no_pcm_signal'));continue
        ranked.append((partial,{'quiet':0,'background_or_tonal':1,'unresolved_activity':2}[hint],-(b-a),a,b,hint))
    result=[]
    for partial,__,___,a,b,hint in sorted(ranked):
        check(cancel)
        # Require enough budget for two views or leave review pending.
        lo=max(0,a-500);hi=min(stream.getnframes()//16,b+500)
        if not budget.can_claim(2*(hi-lo)/1000) or budget.call_limit-budget.calls<2:
            report['deferred']+=1;continue
        raw=_pcm(stream,lo*16,hi*16)
        focus_lo=max(0,a-150);focus_hi=min(stream.getnframes()//16,b+150)
        focus=_pcm(stream,focus_lo*16,focus_hi*16)
        level=level_view(focus); noise=noise_view(raw)
        # Only Vietnamese is eligible for the new optional view. Chinese
        # preliminary A/B showed degradation. Use target core, not packed
        # context, and never add an extra Whisper call.
        core_background=None;core_route=None
        if language=='vi' and not partial and b-a>=300:
            from .contextual_denoise import contextual_view
            try:
                candidate,route=contextual_view(stream,a,b,cancel=cancel)
                if route in ('two_flank_background','two_flank_coherent_tone'):core_background=candidate;core_route=route
            except (ImportError,RuntimeError,ValueError):pass
        # Different acoustic transform when indicated, otherwise alternate
        # real context length; never repeat numerically equivalent inputs.
        first=noise if hint=='background_or_tonal' and distinct(noise,raw) else level
        first_lo=lo if first is noise else focus_lo
        second=level if first is noise else noise
        alt_lo=focus_lo if first is noise else lo
        if core_background is not None:
            first,first_lo=core_background,a
            second,alt_lo=noise,lo
        if not distinct(first,second):
            alt_lo=max(0,a-150);alt_hi=min(stream.getnframes()//16,b+150)
            second=_pcm(stream,alt_lo*16,alt_hi*16)
            if alt_lo==first_lo and not distinct(first,second):
                report['targets'].append(dict(start=a,end=b,hint=hint,status='no_distinct_view'));continue
        vote1=vad_support(first,first_lo,(a,b),cancel)
        vote2=vad_support(second,alt_lo,(a,b),cancel)
        if vote1 is not True and vote2 is not True:
            report['targets'].append(dict(start=a,end=b,hint=hint,status='vad_unconfirmed_pending',vad_available=vote1 is not None or vote2 is not None))
            continue
        # Decode the speech-supported view first, not a fixed filter order.
        # Negative VAD on the other view is not silence evidence; it is only
        # a reason to avoid unproductive ASR when the supported view has no
        # usable text. The target remains pending.
        if vote1 is not True and vote2 is True:
            first,second=second,first
            first_lo,alt_lo=alt_lo,first_lo
            vote1,vote2=vote2,vote1
        beam=max(3,min(6,opts['beam_size']))
        if core_route=='two_flank_coherent_tone' and first is core_background:report['coherent_views']+=1
        r1=_decode(model,stream,first,first_lo,(a,b),language,opts,budget,cancel,beam)
        if not r1 and (partial or vote2 is not True):
            report['targets'].append(dict(start=a,end=b,hint=hint,status='alternate_deferred_no_candidate',
                                          proposals=0,partial_target=bool(partial),alternate_vad=vote2))
            report['deferred']+=1
            continue
        if core_route=='two_flank_coherent_tone' and second is core_background:report['coherent_views']+=1
        r2=_decode(model,stream,second,alt_lo,(a,b),language,opts,budget,cancel,8 if beam!=8 else 5)
        accepted=consensus(r1 or [],r2 or [])
        # If the first strategy failed, a successful alternative can be
        # confirmed by a third original context, provided it actually differs.
        if not accepted and bool(r1)!=bool(r2) and budget.can_claim((hi-lo)/1000):
            other=r1 or r2
            used=first if r1 else second
            if distinct(used,raw) or (first_lo if r1 else alt_lo)!=lo:
                r3=_decode(model,stream,raw,lo,(a,b),language,opts,budget,cancel,5)
                accepted=consensus(other,r3 or [])
        result.extend(accepted)
        report['targets'].append(dict(start=a,end=b,hint=hint,status='candidate_agreement' if accepted else 'unresolved_no_agreement',proposals=len(accepted)))
    report.update(calls=budget.calls,proposals=len(result))
    return result,report
