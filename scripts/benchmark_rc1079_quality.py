"""Isolated RC1078/RC1079 recovery replay on generated PCM with scripted ASR."""
import argparse,json,os,subprocess,sys,tempfile,time,wave
from pathlib import Path
from types import SimpleNamespace as S
ROOT=Path(__file__).resolve().parents[1]

def probe(root):
    sys.path.insert(0,str(root/'src'))
    from vnvoice import __version__
    from vnvoice.asr_recovery import recover_gaps
    from vnvoice.recognition_outcome import classify
    from vnvoice.video_tools import Cue
    class Model:
        def __init__(self):self.calls=[]
        def transcribe(self,x,**kw):
            self.calls.append(len(x))
            return iter([S(start=0.,end=len(x)/16000,text='xin chào',avg_logprob=-.1,no_speech_prob=.05,compression_ratio=1.,words=[])]),None
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'a.wav'
        def run(parts,spans):
            with wave.open(str(p),'wb') as w:
                w.setparams((1,2,16000,0,'NONE',''))
                for n,v in parts:w.writeframes(v.to_bytes(2,'little',signed=True)*n)
            m=Model();r={};start=time.perf_counter()
            out=recover_gaps(m,p,[],'vi',sum(n for n,v in parts)/16000,{'beam_size':4},speech_spans=spans,report=r,fraction=2.)
            return dict(calls=len(m.calls),input_samples=sum(m.calls),seconds=time.perf_counter()-start,
                        rows=[(round(s.start*16000),round(s.end*16000),s.text) for s in out],
                        unresolved=r['unresolved'],digital_silence_skipped=r.get('digital_silence_skipped',0))
        cases={}
        # VAD false-positive on two exact-zero islands, valid evidence on two others.
        cases['mixed']=run([(16000,0),(16000,1),(16000,0),(16000,-1),(16000,0)],
                           [(0,16000),(16000,32000),(32000,48000),(48000,64000)])
        # Four disjoint mismatched islands; don't conflate contiguous VAD spans.
        cases['disjoint']=run([(16000,0),(16000,0),(16000,1),(16000,0),(16000,0),(16000,0),(16000,-1),(16000*8,0)],
                              [(0,16000),(32000,48000),(64000,80000),(96000,112000)])
        cases['tail']=run([(241600,1),(240000,0)],[(0,241600)])
        cases['quiet']=run([(16000,1)],[(0,16000)])
        cov={'speech_spans':[(0,17600)],'timecode_intelligence':{'ctc_deferred':1}}
        outcome=classify([Cue(0,1000,'xin chào')],cov)
        return dict(version=__version__,cases=cases,outcome=outcome,quality=cov.get('quality_control'))

def compare(baseline,candidate):
    def child(root):
        env=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
        return json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),'--probe',str(root)],cwd=root,env=env,timeout=90))
    b,c=child(baseline),child(candidate)
    old,new=b['cases'],c['cases'];x,y=old['disjoint'],new['disjoint']
    actual=[(s,e,t) for s,e,t in x['rows'] if s in (32000,96000)]
    actual=[list(row) for row in actual]
    gates=dict(
      baseline_correct=b['version']=='18.0.260rc1078',
      two_zero_islands_not_decoded=x['calls']==8 and y['calls']==4,
      nonzero_rows_preserved=y['rows']==actual and len(actual)==2,
      false_positive_not_inserted=len(x['rows'])==4 and len(y['rows'])==2,
      unresolved_not_hidden=y['unresolved']==2 and y['digital_silence_skipped']==2,
      quiet_input_parity=old['quiet']['rows']==new['quiet']['rows'] and new['quiet']['calls']==2,
      tail_covered=old['tail']['rows'][-1][1]==240000 and new['tail']['rows'][-1][1]==241600,
      no_overlapping_tail=sum(r[1]-r[0] for r in new['tail']['rows'])==241600,
      short_region_reported=c['quality']['short_residual']['samples']==1600,
      budget_status_preserved=b['outcome']['outcome']=='needs_review' and c['outcome']['outcome']=='paused')
    return dict(schema=1,scope='Generated PCM + scripted ASR; exact recovery geometry and invocation counts; not real ASR quality.',baseline_version=b['version'],candidate_version=c['version'],baseline=b,candidate=c,gates=gates,passed=all(gates.values()))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--probe',type=Path);p.add_argument('--baseline',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    if a.probe:print(json.dumps(probe(a.probe.resolve()),ensure_ascii=True))
    else:
        if not a.baseline or not a.output:p.error('--baseline and --output required')
        r=compare(a.baseline.resolve(),ROOT);a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8');print(r['gates']);sys.exit(0 if r['passed'] else 1)
