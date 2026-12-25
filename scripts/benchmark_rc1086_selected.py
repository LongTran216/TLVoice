"""CPU gap recovery benchmark: repeated bundled speech (not a diverse corpus).

Provide a locally installed Faster-Whisper tiny model directory. No downloads.
Compare the existing one-budget task with the all-selected route.
"""
import argparse,json,os,sys,tempfile,time,wave,re
try:
    import resource
except ImportError:
    resource=None
import psutil
from pathlib import Path
from vnvoice import dialogue_recovery,model_manager,region_model_cache
from vnvoice.video_tools import parse_srt
from vnvoice.interval_geometry import subtract

def distance(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        next_row=[i]
        for j,y in enumerate(b,1):
            next_row.append(min(next_row[-1]+1,row[j]+1,row[j-1]+(x!=y)))
        row=next_row
    return row[-1]

def tokens(s):return re.findall(r'\w+',s.lower())
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--model',required=True);ap.add_argument('--repeat',type=int,default=20);ap.add_argument('--output',required=True)
    ap.add_argument('--route',choices=['legacy','selected'],required=True)
    args=ap.parse_args()
    model=Path(args.model).resolve()
    assert all((model/f).is_file() for f in ('model.bin','config.json','tokenizer.json','vocabulary.txt'))
    model_manager.inspect_model=lambda *a,**kw:{'ready':True,'path':str(model)}
    from vnvoice import adaptive_asr
    original_policy=adaptive_asr.policy
    def policy(*a,**kw):
        out=original_policy(*a,**kw);out['cpu_threads']=4;return out
    adaptive_asr.policy=policy
    fixture=Path(__file__).resolve().parents[1]/'tests/media/rc52'
    reference=parse_srt((fixture/'reference.srt').read_text(encoding='utf-8-sig'))
    with tempfile.TemporaryDirectory() as tmp:
        source=Path(tmp)/'repeated.wav'
        with wave.open(str(fixture/'narration.wav'),'rb') as f:
            params=f.getparams();data=f.readframes(f.getnframes()); duration=f.getnframes()*1000//f.getframerate()
        with wave.open(str(source),'wb') as f: f.setparams(params);f.writeframes(data*args.repeat)
        windows=[(i*duration+a,i*duration+b) for i in range(args.repeat) for a,b in [(0,1500),(1500,4200),(7500,11000)]]
        start=time.perf_counter()
        out=dialogue_recovery.recognize_timeline_regions.__wrapped__(source,windows,'en','tiny',3,
            recovery_mode='deep',all_selected=args.route=='selected',progress=lambda a,b,c:None)
        elapsed=time.perf_counter()-start
        region_model_cache.release()
        words=chars=word_errors=char_errors=nonempty=exact=0
        for i,(a,b) in enumerate(windows):
            truth=tokens(reference[i%3].text)
            guess=tokens(' '.join(c.text for c in out if a<=c.start_ms<c.end_ms<=b))
            words+=len(truth); chars+=len(''.join(truth)); word_errors+=distance(truth,guess);char_errors+=distance(''.join(truth),''.join(guess))
            nonempty+=bool(guess);exact+=truth==guess
        remaining=subtract(windows,[(c.start_ms,c.end_ms) for c in out],100)
        report=dict(route=args.route,repeated_clips=args.repeat,source_seconds=duration*args.repeat/1000,targets=len(windows),
            targets_with_proposal=nonempty,exact_targets=exact,wer=word_errors/words,cer=char_errors/chars,
            remaining_intervals=len(remaining),remaining_ms=sum(b-a for a,b in remaining),
            seconds=elapsed,rss_peak_mib=(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024 if resource else getattr(psutil.Process().memory_info(),"peak_wset",psutil.Process().memory_info().rss)/1048576),
            budget=out.recovery_budget_report,model_inference=getattr(out,'model_inference_report',None),proposals=len(out),cpu_threads=4,model='tiny int8',
            quality='proposal only, repeated fixture, no applied changes')
        Path(args.output).write_text(json.dumps(report,indent=2))
        print(json.dumps(report,indent=2),flush=True)
if __name__=='__main__':main()
