"""Optional independent ASR proposals for still-uncovered timeline regions.
Region boundaries are provisional, not word/segment timestamps. Never auto-insert.
"""
import re
import math
import logging
from .speech_first import check
from .dialogue_recovery import _pcm
from .deep_gap_recovery import residual_windows, has_pcm_signal
from .video_tools import Cue


class GapReview(list):
    def __init__(self, cues, report, deep_report=None):
        super().__init__(cues)
        self.independent_report = report
        self.deep_report = deep_report or {}


def provisional_bounds(observed, text, audio, a, b):
    """Narrow only with complete ordered token-start evidence and PCM silence.

    Token starts are not token ends. Never invent a final-token duration.
    All returned boundaries remain provisional and require manual review.
    """
    import numpy as np
    from .asr_recovery import _norm
    try:
        tokens = list(getattr(observed, 'tokens', ()) or ())
        times = list(getattr(observed, 'timestamps', ()) or ())
        if not tokens or len(tokens) != len(times) or len(tokens) > 4096:
            return a,b
        if not all(isinstance(t,str) and t.strip() for t in tokens): return a,b
        if _norm(''.join(tokens).replace('▁',' ')) != _norm(text): return a,b
        length = len(audio)/16000
        if not all(isinstance(t,(int,float)) and not isinstance(t,bool) and math.isfinite(t) and 0<=t<length for t in times): return a,b
        if any(x>y for x,y in zip(times,times[1:])): return a,b
        if not np.isfinite(audio).all(): return a,b
        active = np.flatnonzero(audio)
        if not active.size: return a,b
        # Require actual zero padding for narrowing. Keep 120 ms of guard audio
        # and never remove a token start, even if its PCM is zero.
        first = min(active[0]/16, times[0]*1000)
        last = max((active[-1]+1)/16, times[-1]*1000)
        lo = a+max(0,math.floor(first-120))
        hi = min(b,a+math.ceil(last+120))
        if hi-lo<200: return a,b
        return lo,hi
    except (TypeError,ValueError,AttributeError,OverflowError):
        return a,b


def independent_review(stream, regions, proposals, language, engine, *, cancel=None, progress=None, checkpoint_root=None, wav=None, budget=None):
    import numpy as np
    from .chinese_asr import resolve_gap_verifier, create_recognizer
    from .asr_recovery import _norm
    from .recovery_policy import DecodeBudget, split_long_targets, needs_acoustic_ranking, rank_evidence_groups
    if budget is None: budget=DecodeBudget(32,120)
    end = stream.getnframes() // 16
    regions = [(max(0,a),min(end,b)) for a,b in regions if min(end,b)>max(0,a)]
    targets = split_long_targets(residual_windows(regions, proposals))
    report = dict(engine=engine, planned=len(targets), checked=0, deferred=0,
                  added=0, reused=0, silent=0, acoustic_ranked=False, approximate=[], refined=[], warning='',noise_views=0,coherent_views=0,noise_timing_refined=0)
    from .recovery_candidate_gate import signal_cues
    result = list(proposals)
    deep_report = getattr(proposals,"deep_report",{})
    def finish():
        remaining=residual_windows(regions,result,minimum=100)
        report.update(remaining=len(remaining),remaining_ms=sum(b-a for a,b in remaining),
                      short_remaining=sum(b-a<200 for a,b in remaining),
                      calls=budget.calls,audio_seconds=budget.seconds)
        return GapReview(sorted(result,key=lambda c:(c.start_ms,c.end_ms)),report,deep_report)
    check(cancel)
    if not targets:
        if progress: progress(1, 1, 'Không còn vùng cần đối chứng độc lập')
        return finish()
    # Require a known language; never auto-load an engine from a guess.
    if language == 'auto':
        report.update(warning='Chọn ngôn ngữ nguồn cụ thể để dùng engine độc lập.', deferred=len(targets))
        return finish()
    effective, info, warning = resolve_gap_verifier(engine, language)
    if effective == 'none':
        report.update(warning=warning, deferred=len(targets))
        return finish()
    from .asr_checkpoint import checkpoint_path, load_stage, save_stage, prune_cache
    from types import SimpleNamespace
    folder = None
    if checkpoint_root is not None and wav is not None:
        try:
            folder = checkpoint_path(checkpoint_root,wav,info['path'],['gap-independent-v3',effective,language, *(['vi-context-v2'] if effective=='zipformer-vi' else [])],cancel,engine='sherpa-onnx',fingerprints=getattr(stream,'_vnvoice_audio_fingerprints',None))
        except OSError:
            logging.getLogger(__name__).warning('Không tạo được checkpoint đối chứng',exc_info=True)
    recognizer = None
    pending = []
    i = 0
    try:
        for i, (a,b) in enumerate(targets):
            check(cancel)
            duration = (b-a)/1000
            stage=f'gap-independent-{a}-{b}'
            cached=load_stage(folder,stage,stream.getnframes()/16000)
            if cached is not None and cached[1]==language and len(cached[0])<=1 and all(a<=round(r.start*1000)<round(r.end*1000)<=b and round(r.end*1000)-round(r.start*1000)>=200 and isinstance(r.text,str) and _norm(r.text) and len(r.text)<=512 for r in cached[0]):
                report['reused'] += 1
                for r in cached[0]:
                    lo,hi=round(r.start*1000),round(r.end*1000)
                    if not signal_cues(stream,[Cue(lo,hi,r.text)],cancel,report):continue
                    result.append(Cue(lo,hi,r.text))
                    report['approximate'].append((lo,hi,r.text))
                    if (lo,hi)!=(a,b): report['refined'].append((lo,hi,r.text))
                    report['added'] += 1
                continue
            # Exact zero only: do not spend ranking or decoder budget on silence.
            if not has_pcm_signal(stream,a*16,b*16,cancel):
                report['silent'] += 1
                continue
            pending.append((a,b))
        groups = [(a,b,[(a,b)]) for a,b in pending]
        if any(budget.can_claim((b-a)/1000) for a,b in pending) and needs_acoustic_ranking(groups,budget):
            groups = rank_evidence_groups(groups,stream,cancel)
            report['acoustic_ranked'] = True
        pending = [(a,b) for a,b,_ in groups]
        for i,(a,b) in enumerate(pending):
            check(cancel)
            if progress: progress(len(targets)-len(pending)+i,len(targets),f'{engine} · nhận dạng vùng ưu tiên')
            duration = (b-a)/1000
            stage=f'gap-independent-{a}-{b}'
            if not budget.can_claim(duration):
                report['deferred'] += 1
                continue
            audio = _pcm(stream, a*16, b*16)
            processed=audio; route='raw'
            if effective=='zipformer-vi':
                from .contextual_denoise import contextual_view
                processed,route=contextual_view(stream,a,b,cancel=cancel)
                # Zipformer has no SenseVoice speech-event output. A speech
                # vote is required before accepting a new proposal, but a
                # negative vote is not proof of silence.
                from .acoustic_rescue import vad_support
                if vad_support(processed,a,(a,b),cancel) is not True:
                    report['deferred']+=1;continue
                if route in ('two_flank_background','two_flank_coherent_tone'):report['noise_views']+=1
            if recognizer is None:
                recognizer = create_recognizer(effective, language, info['path'])
            st = recognizer.create_stream()
            st.accept_waveform(16000, processed)
            if not budget.claim(duration):
                report['deferred'] += 1
                continue
            recognizer.decode_stream(st)
            if route=='two_flank_coherent_tone':report['coherent_views']+=1
            check(cancel)
            report['checked'] += 1
            observed = st.result
            raw = getattr(observed, 'text', '')
            event = str(getattr(observed, 'event', '') or '').strip('<|> ').lower()
            # SenseVoice provides event evidence; reject music/noise/unknown.
            if not isinstance(raw, str):
                continue
            text = re.sub(r'<\|[^|]*\|>', '', raw).strip()
            if effective == 'sensevoice' and event != 'speech':
                # Cache the completed decode, not a claim that speech is absent.
                # Unknown events must not starve later windows on repeated runs.
                save_stage(folder,stage,[],language,stream.getnframes()/16000)
                continue
            if not _norm(text):
                save_stage(folder,stage,[],language,stream.getnframes()/16000)
                continue
            if len(text) > 512:
                continue
            from .independent_content import valid_text
            if not valid_text(observed,effective,audio):
                report['untrusted_candidates']=report.get('untrusted_candidates',0)+1
                continue
            lo,hi=provisional_bounds(observed,text,audio,a,b)
            if route in ('two_flank_background','two_flank_coherent_tone'):
                from .contextual_denoise import corroborated_start
                new=corroborated_start(observed,text,audio,processed,a,b,lo,hi,cancel=cancel)
                if new>lo:lo=new;report['noise_timing_refined']+=1
            if not signal_cues(stream,[Cue(lo,hi,text)],cancel,report):continue
            save_stage(folder,stage,[SimpleNamespace(start=lo/1000,end=hi/1000,text=text)],language,stream.getnframes()/16000)
            result.append(Cue(lo,hi,text))
            report['approximate'].append((lo,hi,text))
            if (lo,hi)!=(a,b): report['refined'].append((lo,hi,text))
            report['added'] += 1
    except InterruptedError:
        raise
    except Exception as exc:
        check(cancel)
        logging.getLogger(__name__).exception('Independent gap review failed')
        report['warning'] = f'{engine}: không hoàn tất đối chứng ({type(exc).__name__}); giữ kết quả Whisper.'
        report['deferred'] = max(0,len(targets)-report['checked']-report['reused']-report['silent'])
    check(cancel)
    if folder is not None: prune_cache(checkpoint_root,folder)
    if progress: progress(1,1,'Hoàn tất đối chứng độc lập · cần duyệt timecode')
    return finish()
