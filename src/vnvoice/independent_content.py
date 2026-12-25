"""Original cue verification by a second model family, proposal only."""
import math
import re
from .speech_first import check
from .recognition_agreement import text_agrees, text_key

def verifier_identity(engine):
    from .chinese_asr import inspect_asr, model_files, VERIFIERS
    from .media_integrity import source_signature
    from pathlib import Path
    from importlib.metadata import version, PackageNotFoundError
    if engine not in VERIFIERS:return ('none',)
    info=inspect_asr(engine)
    if not info['ready']:return (engine,'missing')
    try:
        root=Path(info['path'])
        files=tuple((name,source_signature(root/name),(root/name).stat().st_ctime_ns) for name in model_files(engine))
        return (engine,version('sherpa-onnx'),files)
    except (OSError,ValueError,RuntimeError,PackageNotFoundError):return (engine,'unavailable')

def independent_review_options(ui):
    combo=getattr(ui,'video_asr_gap_verifier',None)
    engine=combo.currentData() if combo is not None else 'none'
    from .chinese_asr import VERIFIERS
    return {'independent_verifier':engine} if engine in VERIFIERS else {}

def valid_text(observed, engine, audio):
    """No timestamps invented; model token starts only used as a sanity veto."""
    import numpy as np
    raw=getattr(observed,'text','')
    if not isinstance(raw,str):return ''
    if engine=='sensevoice' and str(getattr(observed,'event','') or '').strip('<|> ').lower()!='speech':
        return ''
    text=re.sub(r'<\|[^|]*\|>', '', raw).strip()
    from .recognition_loop_guard import loop_risk
    if not text_key(text) or len(text)>512 or loop_risk(text):return ''
    if not np.isfinite(audio).all() or not np.any(audio):return ''
    times=getattr(observed,'timestamps',None)
    if times is not None:
        try:times=list(times)
        except TypeError:return ''
        if any(isinstance(v,bool) or not isinstance(v,(float,int)) or not math.isfinite(v)
               or v<0 or v>len(audio)/16000+.08 for v in times):return ''
        if any(a>b for a,b in zip(times,times[1:])):return ''
    return text

def verify_pending(wav, pending, engine, info, language, *, cancel=None, progress=None):
    """Use one independent recognizer, one bounded core per pending cue.
    Only exact lexical agreement with a strong native Whisper core permits
    an editable proposal. Independent-only text is listening evidence.
    """
    import wave
    from .chinese_asr import create_recognizer
    from .dialogue_recovery import _pcm
    from .acoustic_rescue import acoustic_hint, noise_view, level_view, distinct
    from .recovery_policy import DecodeBudget
    from .media_integrity import source_signature
    from pathlib import Path
    from .chinese_asr import model_files
    root=Path(info['path'])
    def fingerprint():return tuple((source_signature(root/n),(root/n).stat().st_ctime_ns) for n in model_files(engine))
    before=fingerprint()
    budget=DecodeBudget(len(pending),sum((p[2]-p[1])/1000 for p in pending))
    results={};details={};hints={};recognizer=None
    with wave.open(str(wav),'rb') as f:
        for i,(idx,a,b,original,first,weak,boundary) in enumerate(pending):
            check(cancel)
            results[idx]=''
            details[idx]='unresolved_independent'
            if progress:progress(i,len(pending),'Kiểm chứng độc lập · '+engine)
            if not budget.can_claim((b-a)/1000):continue
            raw=_pcm(f,a*16,b*16)
            if not raw.any():continue
            # One adaptive view, not raw + transformed duplicate ASR calls.
            hint=acoustic_hint(raw)
            processed=level_view(raw) if hint=='quiet' else noise_view(raw) if hint=='background_or_tonal' else raw
            audio=processed if distinct(raw,processed) else raw
            if language=='vi':
                from .contextual_denoise import contextual_view
                view,route=contextual_view(f,a,b,cancel=cancel)
                if route in ('two_flank_background','two_flank_coherent_tone'):audio=view
            if recognizer is None:recognizer=create_recognizer(engine,language,info['path'])
            st=recognizer.create_stream();st.accept_waveform(16000,audio)
            if not budget.claim((b-a)/1000):continue
            recognizer.decode_stream(st);check(cancel)
            other=valid_text(st.result,engine,raw)
            if other:hints[idx]=other
            # Preserve strict boundary and word evidence: model families do
            # not share native word ends and cannot authorize retiming here.
            from .recognition_loop_guard import loop_risk
            if not weak and boundary is None and first and not loop_risk(first) and text_agrees(first,other):
                results[idx]=first
                details.pop(idx,None)
            elif boundary is not None:details[idx]='unresolved_boundary'
            elif weak:details[idx]='unresolved_weak_word'
    check(cancel)
    if before!=fingerprint():raise RuntimeError('Model đối chứng đã thay đổi.')
    return results,details,hints,budget.calls
