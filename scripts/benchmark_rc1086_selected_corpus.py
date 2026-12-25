"""Local paired selected-region recognition probe, with explicit reference windows.

Run the same manifest/model on baseline and candidate separately; this is a
proposal-level benchmark, not a release or automatic-application gate.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import time
import unicodedata
import wave

from benchmark_rc1086_selected import distance


def normalized(value):
    return unicodedata.normalize('NFKC', value).casefold()


def chars(value):
    return ''.join(c for c in normalized(value) if c.isalnum() or unicodedata.category(c).startswith('M'))


def words(value):
    return re.findall(r'\w+', normalized(value))


def manifest_cases(path):
    raw=json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(raw, list) or not raw:
        raise ValueError('Manifest must contain at least one case')
    cases=[]; ids=set()
    for case in raw:
        ident,lang=case['id'],case['language']
        if not isinstance(ident,str) or not ident or ident in ids or not isinstance(lang,str) or not re.fullmatch('[a-z]{2,3}',lang):
            raise ValueError('Unique ID and explicit language code required')
        ids.add(ident)
        audio=(path.parent/case['audio']).resolve()
        with wave.open(str(audio),'rb') as wav:
            duration=wav.getnframes()*1000//wav.getframerate()
        regions=[]; timings={}
        for r in case['regions']:
            a,b,t=r['start_ms'],r['end_ms'],r['text']
            if type(a) is not int or type(b) is not int or not 0<=a<b<=duration or not 100<=b-a<=25000 or not isinstance(t,str) or (not chars(t) and r.get('negative') is not True):
                raise ValueError(f'{ident}: invalid labelled region')
            if 'speech_start_ms' in r or 'speech_end_ms' in r:
                x,y=r.get('speech_start_ms'),r.get('speech_end_ms')
                if not (type(x) is int and type(y) is int and a<=x<y<=b and chars(t)):
                    raise ValueError(f'{ident}: invalid speech timing')
                timings[(a,b)]=(x,y)
            regions.append((a,b,t))
        regions.sort()
        if not regions or any(b>c for (_,b,_),(c,_,_) in zip(regions,regions[1:])):
            raise ValueError(f'{ident}: empty or overlapping labelled regions')
        cases.append((ident,lang,audio,duration,regions,timings))
    return cases


def evaluate(regions,cues,language,timings=None):
    # A time-crossing candidate is not silently credited to the correct cue.
    by_target=[[] for _ in regions]; unexpected=[]
    for cue in sorted(cues,key=lambda c:(c.start_ms,c.end_ms)):
        for i,(a,b,_) in enumerate(regions):
            if a<=cue.start_ms<cue.end_ms<=b:
                by_target[i].append(cue); break
        else: unexpected.append(dict(start_ms=cue.start_ms,end_ms=cue.end_ms,text=cue.text))
    details=[]; ce=cn=we=wn=0
    supports_words=language not in {'zh','ja','th','lo','my','km','bo','yue'}
    for (a,b,ref),texts in zip(regions,by_target):
        hyp=' '.join(c.text for c in texts); ca,cb=chars(ref),chars(hyp)
        ce+=distance(ca,cb); cn+=len(ca)
        if supports_words:
            wa,wb=words(ref),words(hyp); we+=distance(wa,wb); wn+=len(wa)
        detail=dict(start_ms=a,end_ms=b,reference=ref,proposal=hyp,exact=ca==cb)
        truth=(timings or {}).get((a,b))
        # Timing scored only when text agrees; omissions remain explicit.
        if truth:
            detail['reference_timing_ms']=truth
            if texts and ca==cb:
                detail['start_abs_error_ms']=abs(texts[0].start_ms-truth[0])
                detail['end_abs_error_ms']=abs(texts[-1].end_ms-truth[1])
        details.append(detail)
    matched=[d for d in details if 'start_abs_error_ms' in d]
    negative=[d for d in details if not chars(d['reference'])]
    positive=[d for d in details if chars(d['reference'])]
    return dict(positive_targets=len(positive),negative_targets=len(negative),false_positive_targets=sum(bool(chars(d['proposal'])) for d in negative),
                timing_reference_targets=len(timings or {}),timing_exact_text_targets=len(matched),
                timing_start_mae_ms=sum(d['start_abs_error_ms'] for d in matched)/len(matched) if matched else None,
                timing_end_mae_ms=sum(d['end_abs_error_ms'] for d in matched)/len(matched) if matched else None,
                targets=len(regions),targets_with_proposals=sum(bool(chars(d['proposal'])) for d in details),
                exact_targets=sum(d['exact'] for d in details),cer=ce/cn if cn else None,character_errors=ce,reference_characters=cn,
                wer=we/wn if wn else None,word_errors=we if wn else None,reference_words=wn if wn else None,
                unexpected_proposals=unexpected,details=details)


def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',required=True,type=Path);p.add_argument('--model',required=True,type=Path)
    p.add_argument('--model-size',default='tiny');p.add_argument('--threads',type=int,default=4)
    p.add_argument('--output',required=True,type=Path)
    a=p.parse_args()
    if not 1<=a.threads<=16: p.error('threads must be 1–16')
    model=a.model.resolve()
    required=('model.bin','config.json','tokenizer.json','vocabulary.txt')
    if not all((model/f).is_file() for f in required): p.error('model must be a complete local Faster-Whisper directory')
    cases=manifest_cases(a.manifest.resolve())
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_DATASETS_OFFLINE='1')
    from vnvoice import dialogue_recovery,model_manager,adaptive_asr,region_model_cache
    model_manager.inspect_model=lambda *args,**kwargs:{'ready':True,'path':str(model)}
    policy=adaptive_asr.policy
    adaptive_asr.policy=lambda *args,**kwargs:dict(policy(*args,**kwargs),cpu_threads=a.threads)
    report=dict(schema=1,manifest_sha256=sha(a.manifest),model_size=a.model_size,model_files={f:sha(model/f) for f in required},
                cpu_threads=a.threads,quality='proposal-only exact time windows; CER NFKC; WER whitespace/word-like tokens, not segmented Chinese; no release certification',cases=[])
    for ident,language,audio,duration,regions,timings in cases:
        before=sha(audio);start=time.perf_counter()
        try:
            out=dialogue_recovery.recognize_timeline_regions.__wrapped__(audio,[(s,e) for s,e,_ in regions],language,a.model_size,3,
                recovery_mode='deep',all_selected=True,progress=lambda *_:None)
            seconds=time.perf_counter()-start
        finally: region_model_cache.release()
        if before!=sha(audio): raise RuntimeError(f'{ident}: audio changed during benchmark')
        report['cases'].append(dict(id=ident,language=language,audio_sha256=before,source_seconds=duration/1000,
            seconds=seconds,**evaluate(regions,out,language,timings),acoustic_rescue=getattr(out,"acoustic_rescue_report",None),timing_padding=getattr(out,"timing_padding_report",None),budget=out.recovery_budget_report,
            model_inference=getattr(out,'model_inference_report',None)))
    a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
