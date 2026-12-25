"""Offline paired review on one frozen SRT. The reference is opened only after ASR."""
import argparse
import json
import os
import sys
import time
from collections import Counter
from dataclasses import replace
from pathlib import Path
from importlib.metadata import version


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('audio','prediction','reference','output'):
        p.add_argument(name,type=Path)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--model',required=True)
    p.add_argument('--language',required=True)
    args=p.parse_args()
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
    sys.path.insert(0,str(args.root.resolve()/'src'))
    from vnvoice.video_tools import parse_srt
    from vnvoice.region_asr import recognize_cue_regions
    from vnvoice.review_session import plan_session
    from vnvoice.subtitle_deep_review import evidence_results
    from vnvoice.subtitle_benchmark import compare
    from vnvoice.recognition_benchmark_metrics import evaluate
    from vnvoice.recognition_acceptance import sha256
    from vnvoice.model_manager import model_path
    from vnvoice.precision_content import classify
    from production_acceptance import source_fingerprint
    if args.output.exists():p.error('Choose a new output file')
    cs=parse_srt(args.prediction.read_text(encoding='utf-8-sig'))
    if not cs:p.error('Empty prediction')
    plan=plan_session(cs,None,max(c.end_ms for c in cs),(),{},range(len(cs)),confirmation=True)
    regions=plan['regions']
    stats={}
    start=time.monotonic()
    rows=recognize_cue_regions(str(args.audio.resolve()),regions,args.language,args.model,
        original_texts={i:cs[i].text for i,_,_ in regions},review_stats=stats,
        skip_exact_silence=True,context_bounds=plan['bounds'])
    elapsed=time.monotonic()-start
    ev=evidence_results(cs,regions,rows)
    if len(ev)!=len(regions):raise RuntimeError('Partial result')
    ref=parse_srt(args.reference.read_text(encoding='utf-8-sig'))
    simulated=list(cs)
    for i,text in rows:
        if ev[i] in ('change','addition'):simulated[i]=replace(cs[i],text=text)
    def metrics(pred):
        return dict(cer=compare(ref,pred)['cer'],wer=evaluate(ref,pred,args.language)['wer'])
    # Score matches only on unambiguous one-to-one temporal pairs.
    import bisect
    def pairs(items,others):
        order=sorted(range(len(others)),key=lambda i:others[i].start_ms)
        starts=[others[i].start_ms for i in order]
        if any(others[i].end_ms>others[j].start_ms for i,j in zip(order,order[1:])):return {}
        ends=[others[i].end_ms for i in order]
        result={}
        for i,c in enumerate(items):
            a=bisect.bisect_right(ends,c.start_ms)
            b=bisect.bisect_left(starts,c.end_ms)
            if b==a+1:
                other=others[order[a]]
                overlap=min(c.end_ms,other.end_ms)-max(c.start_ms,other.start_ms)
                if 2*overlap>=max(c.end_ms-c.start_ms,other.end_ms-other.start_ms):result[i]=order[a]
        return result
    forward,back=pairs(cs,ref),pairs(ref,cs)
    valid={i:j for i,j in forward.items() if back.get(j)==i and i in ev}
    matrix=Counter(('correct' if classify(ref[j].text,cs[i].text)=='match' else 'wrong')+'_'+ev[i]
                   for i,j in valid.items())
    report=dict(schema=1,source_sha256=source_fingerprint(args.root.resolve()),audio_sha256=sha256(args.audio),
        prediction_sha256=sha256(args.prediction),reference_sha256=sha256(args.reference),
        model=args.model,model_sha256=sha256(model_path(args.model)/'model.bin'),language=args.language,
        python=sys.version,backend=version('faster-whisper'),seconds=elapsed,stats=stats,counts=dict(Counter(ev.values())),
        paired_rows=len(valid),excluded=len(cs)-len(ev),matrix=dict(matrix),before=metrics(cs),
        accept_all_simulation=metrics(simulated),release_certified=False,
        scope='Manual review, unchanged timing. No edits applied. Single run including model load.')
    with args.output.open('x',encoding='utf-8') as out:json.dump(report,out,indent=2,ensure_ascii=False)
    print(matrix,stats,elapsed)


if __name__=='__main__':
    main()
