"""Bounded OCR-guided acoustic recovery; explicit approval, never infer timing from text."""
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from .asr_consensus import key
from .video_tools import Cue
from .resource_runtime import coordinated_model


def plan(report, *, audit=None):
    """Only isolated OCR gaps or contained, ordered ASR fragments with missing text."""
    rows=report['visual_original']; speech=report['result']; proposals=[]
    from .interval_index import IntervalIndex
    from .subtitle_reconstruction import visual_is_strong
    visual_index = IntervalIndex(rows, lambda r: (int(r['start_ms']), int(r['end_ms'])))
    speech_index = IntervalIndex(speech, lambda r: (r['start_ms'], r['end_ms']))
    for i,r in enumerate(rows):
        a,b=int(r['start_ms']),int(r['end_ms']); text=key(r['text'])
        if not visual_is_strong(r) or not 600<=b-a<=6000 or not 4<=len(text)<=80: continue
        if not all('\u3400'<=c<='\u9fff' for c in text): continue
        if any(j != i for j in visual_index.hits(a,b)): continue
        hits=[(j,speech[j]) for j in speech_index.hits(a,b)]
        if len(hits)>6: continue
        old=None; idx=None; group=None
        if len(hits)>1:
            from .subtitle_reconstruction import fragment
            group=[c for _,c in hits]
            first=group[0]
            if not any(fragment(Cue(**c)) for c in group): continue
            if any(c.get('speaker') or c.get('karaoke') or (c.get('x'),c.get('y'))!=(first.get('x'),first.get('y')) or c['start_ms']<a or c['end_ms']>b for c in group): continue
            if any(not 0<=v['start_ms']-u['end_ms']<=350 or u['text'].rstrip().endswith(('。','！','？','!','?','；',';','.')) for u,v in zip(group,group[1:])): continue
            if [j for j,_ in hits]!=list(range(hits[0][0],hits[-1][0]+1)): continue
            pos=0; pieces=[]
            for c in group:
                part=key(c['text']); at=text.find(part,pos) if part else -1
                if at<0: break
                pieces.append(part);pos=at+len(part)
            if len(pieces)!=len(group) or ''.join(pieces)==text: continue
            idx,old=hits[0]
            proposals.append(dict(visual_index=i,start_ms=a,end_ms=b,text=r['text'],output_index=idx,original=old,original_group=group))
            continue
        if hits:
            idx,old=hits[0]; orig=key(old['text'])
            if old.get('speaker') or old.get('karaoke') or not orig or orig==text or orig not in text: continue
            # Never erase speech outside the visual window, or extend an existing timestamp.
            if old['start_ms']<a or old['end_ms']>b: continue
        proposals.append(dict(visual_index=i,start_ms=a,end_ms=b,text=r['text'],output_index=idx,original=old))
    # Reject overlapping ownership, including disjoint OCR windows sharing a cue.
    from collections import Counter
    uses=Counter(j for p in proposals if p['output_index'] is not None for j in range(p['output_index'],p['output_index']+len(p.get('original_group',[p['original']]))))
    proposals=[p for p in proposals if p['output_index'] is None or all(uses[j]==1 for j in range(p['output_index'],p['output_index']+len(p.get('original_group',[p['original']]))))]
    # Keep isolated omissions first; within each class prefer strong visual evidence.
    proposals.sort(key=lambda p:(p['original'] is not None, -float(rows[p['visual_index']].get('confidence',0)), p['start_ms']))
    out=[]; remaining=45000
    for p in proposals:
        d=p['end_ms']-p['start_ms']
        if len(out)>=16: break
        if d<=remaining: out.append(p); remaining-=d
    if audit is not None:
        selected = {p['visual_index'] for p in out}
        audit.update(eligible=len(proposals), planned=len(out), planned_ms=45000-remaining,
                     deferred_visual_indices=[p['visual_index'] for p in proposals if p['visual_index'] not in selected],
                     max_regions=16, max_ms=45000)
    return out


def confirm(plans,sense,para):
    result=[]
    for p,s,t in zip(plans,sense,para):
        expected=key(p['text']); ok=bool(expected) and s.get('event')=='speech' and key(s.get('reference_text',''))==expected==key(t.get('reference_text',''))
        result.append(dict(p,sensevoice=s.get('reference_text',''),paraformer=t.get('reference_text',''),accepted=ok))
    return result


@coordinated_model
def verify(source,report,*,checkpoint_dir=None,cancel=None,progress=None,inference=None):
    from .chinese_asr import resolve_gap_verifier,create_recognizer
    from .emotional_dubbing import analyse
    from .decoded_audio_cache import prepare_audio, source_signature, source_unchanged, check
    from .asr_evidence_cache import evidence
    from .inference_director import BudgetExhausted
    from .recognition_performance import LazyEngine
    audit={}; plans=plan(report,audit=audit); warnings=[]
    report=dict(report,recovery_budget=audit)
    if not plans: return dict(report,recovery_candidates=[],recovery_evidence=[],recovery_warnings=[])
    models=[]
    for name in ('sensevoice','paraformer-zh'):
        effective,info,warn=resolve_gap_verifier(name,'zh')
        if effective!=name: warnings.append(warn or name)
        else: models.append((name,info))
    if len(models)!=2: return dict(report,recovery_candidates=[],recovery_evidence=[],recovery_warnings=warnings)
    cues=[Cue(p['start_ms'],p['end_ms'],p['text']) for p in plans]; indices=list(range(len(cues))); answers=[]
    signature = source_signature(source)
    with TemporaryDirectory(prefix='vnvoice_recovery_') as tmp:
        wav=Path(tmp)/'source.wav'; diagnostic=prepare_audio(source,wav,checkpoint_dir=checkpoint_dir,cancel=cancel)
        if diagnostic.get('recovered'): return dict(report,recovery_candidates=[],recovery_evidence=[],recovery_warnings=['AAC phục hồi: không đề xuất thêm lời thoại.'])
        for n,(name,info) in enumerate(models):
            selected = indices if n == 0 else [i for i,row in enumerate(answers[0]) if row.get('event')=='speech' and key(plans[i]['text']) and key(row.get('reference_text',''))==key(plans[i]['text'])]
            if n == 1:
                audit.update(paraformer_planned=len(selected),paraformer_skipped=len(indices)-len(selected),
                             paraformer_skipped_visual_indices=[plans[i]['visual_index'] for i in indices if i not in selected])
            if not selected:
                answers.append([{} for _ in indices])
                if progress: progress(200,200,'Paraformer · không cần đối chứng')
                continue
            def compute():
                recognizer=LazyEngine(lambda: create_recognizer(name,'zh',info['path'])) if inference is not None else create_recognizer(name,'zh',info['path'])
                try: return analyse(wav,cues,recognizer,indices=selected,compare=True,cancel=cancel,**({'inference':inference,'engine':'hybrid_'+name} if inference is not None else {}),progress=(lambda d,t,s:progress(n*100+round(100*d/max(1,t)),200,name)) if progress else None)
                finally: del recognizer
            try:
                rows=evidence(wav,cues,selected,name,'zh',info['path'],compute,checkpoint_dir=checkpoint_dir,cancel=cancel)
                if len(rows)!=len(selected) or any(row.get('row')!=i+1 for i,row in zip(selected,rows)):
                    raise ValueError('Bằng chứng không khớp')
                mapped=dict(zip(selected,rows))
                answers.append([mapped.get(i,{}) for i in indices])
            except BudgetExhausted:
                # Never publish partial evidence or cache a denied batch as negative.
                audit['inference_deferred_visual_indices']=[p['visual_index'] for p in plans]
                return dict(report,recovery_candidates=[],recovery_evidence=[],recovery_warnings=warnings+['Hết ngân sách kiểm chứng Hybrid; giữ đề xuất chưa xác nhận.'])
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy phục hồi')
        if any(len(x)!=len(plans) for x in answers): raise ValueError('Bằng chứng không khớp')
        checked=confirm(plans,*answers)
        # Verify speaker continuity only for multi-fragment replacements. Fail closed.
        groups=[p for p in checked if p['accepted'] and p.get('original_group')]
        if groups and inference is not None and inference.report['selective']:
            # Full-source diarization is not a bounded regional inference. Defer it.
            checked=[dict(p,accepted=False,speaker_check='deferred_budget') if p in groups else p for p in checked]
            warnings.append('Hoãn xác minh phân vai toàn nguồn trong chế độ chọn lọc.')
        elif groups:
            from .speaker_diarization import diarize_video
            from .recovery_alignment import guard_speakers
            try:
                turns=diarize_video(source,backend='sherpa_onnx',cues=[Cue(p['start_ms'],p['end_ms'],p['text']) for p in groups],cancel=cancel)
                replacements={p['visual_index']:p for p in guard_speakers(groups,turns)}
            except InterruptedError: raise
            except Exception as exc:
                if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy phục hồi')
                warnings.append('Không xác minh được người nói: '+str(exc))
                replacements={p['visual_index']:dict(p,accepted=False,speaker_check='unavailable') for p in groups}
            checked=[replacements.get(p['visual_index'],p) for p in checked]
        check(cancel)
        if not source_unchanged(source, signature): raise RuntimeError('Nguồn đã thay đổi khi phục hồi Hybrid')
        # Optional local CTC uses the existing model contract, not OCR timing as speech proof.
        from .model_manager import app_root
        folder=app_root()/'models'/'alignment'/'zh'
        if any(p['accepted'] for p in checked) and (folder/'alignment.json').is_file() and (folder/'model.onnx').is_file():
            try:
                from .ctc_alignment import LocalCTC
                from .recovery_alignment import align_candidates
                aligner=LazyEngine(lambda: LocalCTC(folder)) if inference is not None else LocalCTC(folder)
                def bounded_align(pcm,text):
                    try:
                        with inference.attempt('hybrid_ctc',len(pcm)/16000): return aligner(pcm,text)
                    except BudgetExhausted:
                        audit['ctc_deferred']=audit.get('ctc_deferred',0)+1
                        return None
                checked=align_candidates(checked,wav,bounded_align if inference is not None else aligner,cancel=cancel)
            except InterruptedError: raise
            except Exception as exc:
                if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy CTC')
                warnings.append('CTC không khả dụng: '+str(exc))
        check(cancel)
        if not source_unchanged(source, signature): raise RuntimeError('Nguồn đã thay đổi khi phục hồi Hybrid')
        for p in checked:
            p.setdefault('timing_status','provisional' if p['output_index'] is None else 'original_asr')
        accepted=[p for p in checked if p['accepted']]
        replaced={j for p in accepted if p['output_index'] is not None for j in range(p['output_index'],p['output_index']+len(p.get('original_group',[p['original']])))}
        return dict(report,manual_candidates=[p for p in report.get('manual_candidates',[]) if p['output_index'] not in replaced],recovery_candidates=accepted,recovery_evidence=checked,recovery_warnings=warnings)


def apply_recovery(cues,report,selected):
    from dataclasses import replace
    out=list(cues); applied=[]; removed=set(); claimed=set(); added=[]; candidates=report.get('recovery_candidates',[])
    # Existing manual correction must not silently overwrite the source of a recovery.
    for i in sorted(set(selected)):
        if type(i) is not int or not 0<=i<len(candidates): raise ValueError('Đề xuất phục hồi không hợp lệ')
        p=candidates[i]; j=p['output_index']
        if not p.get('accepted'): raise ValueError('Đề xuất chưa đủ bằng chứng')
        aligned=p.get('timing_status')=='ctc_supported'
        a,b=(p['aligned_start_ms'],p['aligned_end_ms']) if aligned else (p['start_ms'],p['end_ms'])
        if type(a) is not int or type(b) is not int or not 0<=p['start_ms']<=a<b<=p['end_ms']: raise ValueError('Mốc CTC không hợp lệ')
        if j is not None:
            group=p.get('original_group',[p['original']])
            if type(j) is not int or j<0 or not group or j+len(group)>len(out): raise ValueError('Chỉ số câu phục hồi không hợp lệ')
            indices=range(j,j+len(group))
            if any(k in claimed for k in indices) or [asdict(c) for c in out[j:j+len(group)]]!=group: raise ValueError('Câu đã sửa: chọn một phương án duy nhất')
            if aligned:
                if not a<=min(c['start_ms'] for c in group) or not b>=max(c['end_ms'] for c in group): raise ValueError('CTC không bao phủ đoạn gốc')
                if any(min(b,c.end_ms)>max(a,c.start_ms) for k,c in enumerate(out) if k not in indices and k not in removed) or any(min(b,c.end_ms)>max(a,c.start_ms) for c in added): raise ValueError('CTC chồng timecode')
            out[j]=replace(out[j],text=p['text'],start_ms=a if aligned else min(c['start_ms'] for c in group),end_ms=b if aligned else max(c['end_ms'] for c in group))
            claimed.update(indices)
            removed.update(range(j+1,j+len(group)))
        else:
            if any(min(b,c.end_ms)>max(a,c.start_ms) for k,c in enumerate(out) if k not in removed): raise ValueError('Phục hồi chồng timecode')
            if any(min(b,c.end_ms)>max(a,c.start_ms) for c in added): raise ValueError('Phục hồi chồng timecode')
            added.append(Cue(a,b,p['text']))
        applied.append(p)
    out=[c for i,c in enumerate(out) if i not in removed]+added
    out.sort(key=lambda c:c.start_ms)
    return out,dict(report,recovery_applied=applied,final_result=[asdict(c) for c in out])
