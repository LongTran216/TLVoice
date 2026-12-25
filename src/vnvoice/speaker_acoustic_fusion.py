"""Experimental, read-only acoustic confirmation of contextual review targets."""
import hashlib
import json
from collections import defaultdict
from pathlib import Path
import numpy as np


def propose(report, review, anchors, read_samples, extract, *, budget=64, threshold=.88, margin=.10, cancel=None, selected_rows=(), quality_cache=None, speech_gate=None):
    rows = report['rows']
    if any(type(r.get('row')) is not int or r['row'] != i or type(r.get('locked')) is not bool or type(r.get('start_ms')) is not int or type(r.get('end_ms')) is not int or not 0 <= r['start_ms'] < r['end_ms'] for i,r in enumerate(rows,1)):
        raise ValueError('Invalid report rows')
    if not 0 < threshold <= 1 or not 0 < margin <= 1: raise ValueError('Invalid thresholds')
    budget=max(0,min(256,int(budget)))
    by_id={r['row']:r for r in rows}
    banks=defaultdict(list); used=set()
    for a in anchors:
        i=a['row']; name=a['identity']
        if type(i) is not int or i not in by_id or i in used or not isinstance(name,str) or not name.strip() or name.strip().casefold() in {'nam','nữ','male','female','unknown','chưa rõ','chưa xác định'}:
            raise ValueError('Use distinct manually confirmed identity anchors, not gender labels')
        r=by_id[i]
        if any(a.get(k)!=r.get(k) for k in ('text','start_ms','end_ms')): raise ValueError('Anchor does not match report')
        used.add(i); banks[name.strip()].append(i)
    # Never trust a stale AI report or allow an unreviewed row to be injected.
    reviewed={r['row']:r for r in review['reviewed_source']}
    targets=[]
    for s in review['suggestions']:
        i=s['row']; r=by_id.get(i)
        if r is None or i not in reviewed or any(s.get(k)!=r.get(k) or reviewed[i].get(k)!=r.get(k) for k in ('text','start_ms','end_ms')): raise ValueError('Stale contextual review')
        if r['group']=='unknown' and not r['locked'] and i not in used and i not in targets: targets.append(i)
    for i in selected_rows:
        if type(i) is not int or i not in by_id: raise ValueError('Invalid selected row')
        if not by_id[i]['locked'] and i not in used and i not in targets: targets.append(i)
    out={'calls':0,'targets':len(targets),'results':[], 'note':'Cosine similarity is not probability. Manual approval only; reference identities must cover plausible speakers.'}
    out['target_source']=[{k:by_id[i].get(k) for k in ('row','text','start_ms','end_ms','label','locked')} for i in targets]
    cache={}; fingerprints={}
    from .speaker_signal_quality import signal_quality
    if quality_cache is not None: signal_quality=quality_cache
    out["signal_quality"]={}
    out['speech_quality']={}
    out['speech_quality_enabled']=speech_gate is not None
    out['speech_quality_checks']=0
    out['quiet_speech_rows']=[]
    from .speaker_speech_quality import speech_quality, quiet_candidate, quiet_confirmed
    def speech_ok(i,x):
        if speech_gate is None:return True
        if i not in out['speech_quality']:
            if cancel is not None and cancel.is_set():raise InterruptedError('Cancelled')
            out['speech_quality_checks']+=1
            q=speech_quality(x,speech_gate)
            if cancel is not None and cancel.is_set():raise InterruptedError('Cancelled')
            out['speech_quality'][i]=q
        return out['speech_quality'][i]['usable']
    # A sorted prefix maximum avoids scanning every cue per sampled row.
    ordered=sorted((r['start_ms'],r['end_ms'],r['row']) for r in rows)
    starts=[a for a,_,_ in ordered]; positions={i:j for j,(_,_,i) in enumerate(ordered)}
    prefix=[]
    for _,b,_ in ordered:prefix.append(max(b,prefix[-1] if prefix else 0))
    def overlaps(i):
        r=by_id[i]; a,b=r['start_ms'],r['end_ms']; j=positions[i]
        return (j>0 and prefix[j-1]>a) or (j+1<len(starts) and starts[j+1]<b)
    def vector(i):
        if cancel is not None and cancel.is_set(): raise InterruptedError('Cancelled')
        if i in cache:return cache[i]
        cache[i]=None; r=by_id[i]; a,b=r['start_ms'],r['end_ms']
        # Refuse overlapping cues, including same-label overlaps.
        if overlaps(i):return None
        if b-a<1000:return None
        if b-a>3000:a+=(b-a-3000)//2;b=a+3000
        x=np.asarray(read_samples(a,b),dtype=np.float32)
        if x.ndim!=1 or x.size != (b-a)*16:return None
        quality=signal_quality(x); out["signal_quality"][i]=quality
        quiet = not quality['usable'] and speech_gate is not None and quiet_candidate(quality)
        if not quality['usable'] and not quiet:return None
        fp=hashlib.sha256(np.ascontiguousarray(x)).hexdigest()
        if fp not in fingerprints and out['calls']>=budget:return None
        if not speech_ok(i,x):return None
        if quiet:
            if not quiet_confirmed(out['speech_quality'][i]):return None
            out['quiet_speech_rows'].append(i)
        if fp in fingerprints:cache[i]=fingerprints[fp];return cache[i]
        if out['calls']>=budget:return None
        out['calls']+=1
        # A failed inference on identical PCM must not consume another slot.
        fingerprints[fp]=None
        try:
            v=np.asarray(extract(x),dtype=np.float64); n=np.linalg.norm(v)
            if v.ndim!=1 or not 0<v.size<=4096 or not np.isfinite(v).all() or not np.isfinite(n) or n<1e-8:return None
        except InterruptedError:raise
        except Exception:return None
        finally:
            if cancel is not None and cancel.is_set():raise InterruptedError('Cancelled')
        cache[i]=fingerprints[fp]=(v/n,fp);return cache[i]
    if not targets:return out
    from .speaker_profile_quality import diagnose
    profiles={}
    out["profile_quality"]={}
    for name,ids in banks.items():
        entries=[vector(i) for i in ids[:4]]
        out["profile_quality"][name]=diagnose([(i,e[0] if e is not None else None,e[1] if e is not None else None) for i,e in zip(ids[:4],entries)],threshold)
        entries=[e for e in entries if e is not None]
        unique={e[1]:e[0] for e in entries}
        if len(unique)>=2 and len({v.shape for v in unique.values()})==1:
            m=np.stack(list(unique.values()))
            if np.min(m@m.T)>=threshold:profiles[name]=unique
    all_fingerprints=[fp for p in profiles.values() for fp in p]
    independent=len(all_fingerprints)==len(set(all_fingerprints))
    out["cross_profile_duplicate_pcm"]=not independent
    out["cross_profile_conflicts"]=[]
    names=list(profiles)
    for j,name in enumerate(names):
        for other in names[j+1:]:
            similarities=[float(v@w) for v in profiles[name].values() for w in profiles[other].values() if v.shape==w.shape]
            if not similarities or max(similarities)>=threshold:
                out["cross_profile_conflicts"].append([name,other])
    for i in targets:
        if cancel is not None and cancel.is_set():raise InterruptedError('Cancelled')
        entry={'row':i,'previous_label':by_id[i].get('label',''),'status':'insufficient_reference','identity':None}
        out['results'].append(entry)
        if not independent or len(profiles)<2 or set(profiles)!=set(banks):continue
        if out['cross_profile_conflicts']:
            entry['status']='ambiguous'
            entry['reason']='cross_profile_conflict'
            continue
        t=vector(i)
        if t is None:entry['status']='missing_target';continue
        if any(t[1] in p or any(v.shape!=t[0].shape for v in p.values()) for p in profiles.values()):entry['status']='nonindependent_or_invalid';continue
        scores={name:[float(v@t[0]) for v in p.values()] for name,p in profiles.items()}
        winner=max(scores,key=lambda n:min(scores[n])); own=min(scores[winner]); rival=max(max(s) for n,s in scores.items() if n!=winner)
        entry.update(own_similarity=own,rival_similarity=rival,status='ambiguous')
        if own>=threshold and own-rival>=margin:entry.update(status='proposed_for_manual_approval',identity=winner)
    # Expose row groups, not PCM fingerprints, for downstream independent-evidence counting.
    groups=defaultdict(list)
    for i,e in cache.items():
        if e is not None: groups[e[1]].append(i)
    out['duplicate_pcm_groups']=[sorted(ids) for ids in groups.values() if len(ids)>1]
    out['valid_reference_rows']=[i for name,ids in banks.items() if name in profiles
                                 for i in ids if cache.get(i) is not None]
    out['reference_banks_complete']=independent and len(profiles)>=2 and set(profiles)==set(banks) and not out['cross_profile_conflicts']
    # Suggest replacements only for problematic banks, never silently replace anchors.
    from .speaker_profile_quality import suggested_samples
    out['replacement_candidates']={}
    out['replacement_pcm_checks']=0
    out['replacement_scan_limit']=24
    candidates=suggested_samples(report,per_label=12,exclude=used,minimum=1)
    affected=[name for name,q in out['profile_quality'].items()
              if q['missing_rows'] or q['duplicate_rows'] or q['conflicting_pairs'] or name not in profiles]
    # Round-robin bounds PCM reads even for large casts. Existing quality is reused.
    conflicted={name for pair in out['cross_profile_conflicts'] for name in pair}
    pending={name:list(candidates.get(name,())) for name in banks if name in affected or name in conflicted or not independent}
    while any(pending.values()) and out['replacement_pcm_checks']<24:
        for name,ids in pending.items():
            if not ids or out['replacement_pcm_checks']>=24:continue
            if cancel is not None and cancel.is_set():raise InterruptedError('Cancelled')
            i=ids.pop(0)
            if overlaps(i):continue
            r=by_id[i]; a,b=r['start_ms'],r['end_ms']
            if b-a>3000:a+=(b-a-3000)//2;b=a+3000
            q=out['signal_quality'].get(i)
            fresh=q is None
            out['replacement_pcm_checks']+=1
            if q is None:
                x=np.asarray(read_samples(a,b),dtype=np.float32)
                q=signal_quality(x) if x.ndim==1 and x.size==(b-a)*16 else {'usable':False,'reason':'invalid_pcm'}
                out['signal_quality'][i]=q
            quiet = not q['usable'] and speech_gate is not None and quiet_candidate(q)
            if (q['usable'] or quiet) and speech_gate is not None and i not in out['speech_quality']:
                x=np.asarray(read_samples(a,b),dtype=np.float32) if not fresh else x
                if x.ndim!=1 or x.size!=(b-a)*16 or not speech_ok(i,x):continue
            if quiet and i in out['speech_quality'] and quiet_confirmed(out['speech_quality'][i]):
                if i not in out['quiet_speech_rows']:out['quiet_speech_rows'].append(i)
            if (q['usable'] or i in out['quiet_speech_rows']) and (speech_gate is None or out['speech_quality'][i]['usable']):
                out['replacement_candidates'].setdefault(name,[]).append({'row':i,'active_fraction':q['active_fraction'],'clipping_fraction':q['clipping_fraction'], **({'speech_fraction':out['speech_quality'][i]['speech_fraction'], 'speech_background_contrast_db':out['speech_quality'][i]['speech_background_contrast_db']} if speech_gate is not None else {})})
    for name,items in out['replacement_candidates'].items():
        # Prefer non-background-dominated samples; unknown contrast is neutral.
        items.sort(key=lambda v:(v['clipping_fraction'], (v.get('speech_background_contrast_db') is not None and v['speech_background_contrast_db'] < 0), -v.get('speech_fraction',0),-v['active_fraction'],v['row']))
        out['replacement_candidates'][name]=items[:4]
    if quality_cache is not None: out["quality_cache"]=quality_cache.stats()
    return out


def main():
    import argparse
    from .sherpa_models import model_root
    from .resource_runtime import cpu_budget, model_scope
    from .speaker_embedding_cache import EmbeddingCache, refinement_cache_root
    from .media_integrity import source_signature
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('wav',type=Path);p.add_argument('report',type=Path);p.add_argument('review',type=Path);p.add_argument('anchors',type=Path);p.add_argument('output',type=Path);p.add_argument('--budget',type=int,default=64)
    a=p.parse_args(); load=lambda f:json.loads(f.read_text(encoding='utf-8-sig'))
    report,review,manifest=map(load,(a.report,a.review,a.anchors))
    sig=source_signature(a.wav)
    from .decoded_audio_cache import digest
    if manifest['wav_sha256'].lower()!=digest(a.wav,None):raise ValueError('WAV hash mismatch')
    if manifest['report_sha256'].lower()!=digest(a.report,None):raise ValueError('Report hash mismatch')
    with model_scope(release_tts=True, task="speaker_acoustic_review"):
        import sherpa_onnx as s
        threads=cpu_budget(4); model=model_root()/'embedding.onnx'
        if not model.is_file():raise FileNotFoundError(model)
        def factory(path):
            engine=s.SpeakerEmbeddingExtractor(s.SpeakerEmbeddingExtractorConfig(model=str(path),num_threads=threads,provider='cpu'))
            def extract(x):
                stream=engine.create_stream();stream.accept_waveform(sample_rate=16000,waveform=x);stream.input_finished()
                return engine.compute(stream) if engine.is_ready(stream) else None
            return extract
        cache=EmbeddingCache(refinement_cache_root(),model,16000,threads,factory)
        try:
            from .acoustic_runtime import wav_window_reader
            with wav_window_reader(a.wav) as read:
                from .speaker_quality_cache import QualityCache
                from .speaker_speech_quality import LazySpeechGate
                result=propose(report,review,manifest['anchors'],read,cache,budget=a.budget,quality_cache=QualityCache.default(),speech_gate=LazySpeechGate())
            if source_signature(a.wav)!=sig:raise ValueError('Source changed')
            with a.output.open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
        finally:cache.close()
    print(a.output)

if __name__=='__main__':main()
