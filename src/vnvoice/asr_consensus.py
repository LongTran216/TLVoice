"""Bounded, opt-in independent ASR consensus for Mandarin speech."""
import math
from difflib import SequenceMatcher
from dataclasses import replace, is_dataclass
from types import SimpleNamespace
import unicodedata
import re
from .recognition_agreement import text_agrees, text_key


def clean(text):
    return re.sub(r'<\|[^|]*\|>', '', str(text)).strip()


def key(text):
    # Keep numbers and letters; do not silently equate simplified/traditional.
    return ''.join(c for c in unicodedata.normalize('NFC', clean(text)) if c.isalnum())


def decide(original, sense, para):
    a,b,c=map(key,(original,sense,para))
    if not a or not b or b!=c or not text_agrees(clean(sense),clean(para)): return 'review'
    if text_agrees(clean(original),clean(sense)): return 'agreement'
    if a==b: return 'review'
    # Replacement is limited to unambiguous Han-only lexical content.
    if not all('\u3400'<=x<='\u9fff' for x in text_key(clean(original))+text_key(clean(sense))): return 'review'
    if min(len(a),len(b))<4 or max(len(a),len(b))>512: return 'review'
    if re.findall(r'\d+',a)!=re.findall(r'\d+',b): return 'review'
    if not all('\u3400'<=x<='\u9fff' for x in a+b): return 'review'
    if len(a)!=len(b) or SequenceMatcher(None,a,b,autojunk=False).ratio()<.75: return 'review'
    return 'replace'


def _speech_probability_eligible(segment):
    value=getattr(segment,'no_speech_prob',0)
    return (isinstance(value,(int,float)) and not isinstance(value,bool)
            and math.isfinite(value) and 0<=value<=.6)


def apply_consensus(wav, raw, language, report, *, cancel=None, progress=None, checkpoint_dir=None):
    from .adaptive_asr import suspicious, confidence_score
    from .chinese_asr import resolve_gap_verifier, create_recognizer
    from .emotional_dubbing import analyse, atomic_json, overlapping_cue_indices
    from .video_tools import Cue
    from .precision_asr import valid_interval
    from .decoded_audio_cache import check
    from collections import Counter
    check(cancel)
    result=list(raw); raw=result.copy(); rows=[]; warnings=[]
    if language!='zh':
        atomic_json(report,dict(language=language,rows=[],warnings=['Tự sửa đa engine hiện chỉ hỗ trợ tiếng Trung.'],applied=0)); return result
    candidates=[i for i,s in enumerate(raw) if valid_interval(s.start,s.end) and suspicious(s) and .4<=s.end-s.start<=25]
    candidates.sort(key=lambda i:confidence_score(raw[i]))
    # Preserve neighbours that are not candidates, and use exactly the same
    # rounded cue geometry as the independent evidence decoder.
    mapping=[i for i,s in enumerate(raw) if valid_interval(s.start,s.end)]
    cues=[Cue(round(raw[i].start*1000),round(raw[i].end*1000),raw[i].text) for i in mapping]
    positions={i:j for j,i in enumerate(mapping)}
    overlap=overlapping_cue_indices(cues)
    excluded=Counter(); examples=[]; eligible=[]
    for i in candidates:
        check(cancel)
        j=positions[i]; c=cues[j]
        if c.start_ms<0 or not 400<=c.end_ms-c.start_ms<=25000:
            reason='invalid_window'
        elif j in overlap:
            reason='overlap'
        elif not _speech_probability_eligible(raw[i]):
            reason='uncertain_original_audio'
        elif not isinstance(raw[i].text,str) or not key(raw[i].text):
            reason='empty_original_text'
        else:
            eligible.append(i)
            continue
        excluded[reason]+=1
        if len(examples)<100: examples.append(dict(index=i,reason=reason))
    selected=[]; budget=120000
    for i in eligible:
        check(cancel)
        if len(selected)>=100: break
        c=cues[positions[i]]; duration=c.end_ms-c.start_ms
        if duration<=budget:
            selected.append(i); budget-=duration
    indices=[positions[i] for i in selected]
    # Cache keys retain the original chronological cue order, not rank order.
    indices.sort()
    requested={}; reasons={}; evidence={}; readiness={}
    engines=('sensevoice','paraformer-zh')
    def tick(done,total,message):
        if progress: progress(done,total,message)
        check(cancel)
    def finish(scope):
        check(cancel)
        atomic_json(report,dict(language=language,rows=rows,warnings=warnings,
            suspect=len(candidates),applied=sum(r['decision']=='replace' for r in rows),
            requested_windows=requested,skipped_second_policy=len(reasons),
            preflight_excluded=dict(excluded),preflight_examples=examples,
            eligible_windows=len(eligible),selected_windows=len(selected),
            budget_deferred=len(eligible)-len(selected),planned_ms=120000-budget,
            engine_readiness=readiness,scope=scope))
        return result
    if not indices:
        tick(200,200,'Không có câu cần đối chứng')
        return finish('No eligible evidence windows')
    # Consensus can never replace a row with only one verifier. Check both
    # installations before loading either, but do not load a model here.
    infos={}
    for engine in engines:
        check(cancel)
        try:
            effective,info,warning=resolve_gap_verifier(engine,language)
            ready=effective==engine and isinstance(info,dict) and bool(info.get('path'))
        except InterruptedError:
            raise
        except (OSError,ValueError,TypeError,KeyError) as exc:
            ready=False; warning=f'{engine}: {type(exc).__name__}'
        readiness[engine]=ready
        if ready: infos[engine]=info
        else: warnings.append(warning or engine)
    check(cancel)
    if len(infos)!=len(engines):
        requested.update({engine:0 for engine in engines})
        for i in selected:
            old=raw[i]
            rows.append(dict(index=i,start=old.start,end=old.end,original=old.text,
                sensevoice='',paraformer='',decision='review',reason='required_verifier_unavailable'))
        tick(200,200,'Thiếu engine đối chứng; giữ nguyên phụ đề')
        return finish('Required verifier unavailable; original transcript preserved.')
    for n,engine in enumerate(engines):
        check(cancel)
        info=infos[engine]; engine_indices=indices
        if n==1:
            engine_indices=[]
            for j in indices:
                check(cancel)
                i=mapping[j]
                first=evidence.get('sensevoice',{}).get(i,{})
                text=first.get('reference_text','')
                if first.get('event')!='speech' or not isinstance(text,str) or not key(text):
                    reasons[i]='missing_or_non_speech_first_evidence'
                elif not _speech_probability_eligible(raw[i]):
                    reasons[i]='uncertain_original_audio'
                elif decide(raw[i].text,text,text)=='review':
                    reasons[i]='first_evidence_outside_safe_policy'
                else:
                    engine_indices.append(j)
        requested[engine]=len(engine_indices)
        if not engine_indices:
            tick((n+1)*100,200,engine+' · bỏ qua đối chứng không đủ điều kiện')
            continue
        from .asr_evidence_cache import evidence as cached_evidence
        def compute():
            recognizer=create_recognizer(engine,language,info['path'])
            try:
                def inner_tick(done,total,message):
                    tick(n*100+round(100*done/max(1,total)),200,engine)
                return analyse(wav,cues,recognizer,indices=engine_indices,compare=True,cancel=cancel,progress=inner_tick)
            finally: del recognizer
        try:
            rows_for_engine=cached_evidence(wav,cues,engine_indices,engine,language,info['path'],compute,checkpoint_dir=checkpoint_dir,cancel=cancel)
            check(cancel)
            allowed={j+1 for j in engine_indices}
            from .asr_evidence_cache import _valid
            if not _valid(rows_for_engine,engine_indices):
                raise ValueError('Invalid evidence rows')
            evidence[engine]={mapping[r['row']-1]:r for r in rows_for_engine if r['row'] in allowed}
        except InterruptedError:
            raise
        except Exception as exc:
            warnings.append(f'{engine}: {type(exc).__name__}; giữ nguyên phụ đề')
        tick((n+1)*100,200,engine)
    for i in selected:
        check(cancel)
        a=evidence.get('sensevoice',{}).get(i,{}) ; b=evidence.get('paraformer-zh',{}).get(i,{})
        old=raw[i]; sense=clean(a.get('reference_text','')); para=clean(b.get('reference_text',''))
        decision=decide(old.text,sense,para) if a.get('event')=='speech' and b.get('reference_text') and b.get('event','') in ('','speech') and i not in reasons and _speech_probability_eligible(old) else 'review'
        reason=reasons.get(i) or ('three_way_agreement' if decision=='agreement' else 'two_verifiers_agree' if decision=='replace' else 'missing_or_conflicting_evidence')
        if decision=='replace':
            # Old word timestamps no longer correspond to corrected text.
            if is_dataclass(old): result[i]=replace(old,text=sense,words=[])
            elif hasattr(old,'_replace'): result[i]=old._replace(text=sense,words=[])
            else: result[i]=SimpleNamespace(**{**vars(old),'text':sense,'words':[]})
        rows.append(dict(index=i,start=old.start,end=old.end,original=old.text,sensevoice=sense,paraformer=para,decision=decision,reason=reason))
    return finish('Conservative agreement; not calibrated accuracy.')
