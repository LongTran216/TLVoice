"""RC1080 vs RC1081 actual synthetic PCM + scripted ASR/independent/CTC."""
import argparse,json,os,subprocess,sys,tempfile,wave
from pathlib import Path
from types import SimpleNamespace as S
ROOT=Path(__file__).resolve().parents[1]

def probe(root):
    sys.path.insert(0,str(root/'src'))
    from vnvoice import __version__
    from vnvoice.recall_verifier import select_pending,confirm_pending
    from vnvoice.recall_alignment import recover_aligned
    from vnvoice.unified_verification import VerificationDirector
    from vnvoice.pipeline_recovery import recover_selectively
    def row(a,b,t='xin chào'):return S(start=a,end=b,text=t,words=[],avg_logprob=-.1,no_speech_prob=.05,compression_ratio=1.)
    def report(*intervals):
        return dict(acoustic_view_routing={},independent_checked=0,independent_recovered=0,recovered=0,
                    unresolved=[dict(start=a,end=b,reason='unconfirmed_candidate') for a,b in intervals])
    class Verifier:
        calls=0
        def create_stream(self):return S(accept_waveform=lambda *a:None,result=S(text='xin chào'))
        def decode_stream(self,s):self.calls+=1
    def residual(r):return [(round(x['start']*16000),round(x['end']*16000),x.get('reason')) for x in r['unresolved']]
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'pcm.wav'
        with wave.open(str(p),'wb') as f:
            f.setparams((1,2,16000,0,'NONE',''));f.writeframes(b'\x20\x04'*48000)
        cases={}
        # Duplicate discovery/confirmation can reserve multiple slots even if
        # the cache avoids an exact repeated engine call.
        r=report((0,1),(0,1),(0,1));d=VerificationDirector(60,True);m=Verifier()
        selected,spare=select_pending([(0,1,[]),(0,1,[[row(.2,.7)]]),(0,1,[[row(.2,.7)]])],[],d,r)
        reservations=d.report['reserved_regions']
        out=confirm_pending([],selected,p,m,r,speech_spans=[(0,16000)])
        cases['duplicate_partial']=dict(reservations=reservations,calls=m.calls,rows=[(s.start,s.end,s.text) for s in out],residual=residual(r))
        r=report((0,1),(.2,.8));m=Verifier()
        out=confirm_pending([],[(0,1,[[row(0,1)]]),(.2,.8,[])],p,m,r)
        cases['covered_discovery']=dict(calls=m.calls,rows=[(s.start,s.end,s.text) for s in out])
        r=report();r['unresolved']=[dict(start=0,end=1,reason='independent_only_no_verified_timecode',independent='xin chào',independent_checked=True)]
        out=recover_aligned([],p,r,lambda *_:(200,700))
        cases['ctc_partial']=dict(rows=[(s.start_ms,s.end_ms,s.text) for s in out],residual=residual(r))
        r=report((0,1));m=Verifier()
        out=confirm_pending([],[(0,1,[[row(0,.2)],[row(.7,1)]])],p,m,r)
        cases['timing_conflict']=dict(rows=[(s.start,s.end,s.text) for s in out],residual=residual(r))
        class Engine:
            calls=0
            def transcribe(self,*a,**kw):
                self.calls+=1
                return iter([row(0,.1)]),None
        engine=Engine();pending=[]
        out,r=recover_selectively(engine,p,[],'vi',3,{'beam_size':3},[(0,32000)],high_recall=True,adaptive_gaps=True,pending=pending)
        cases['low_gain']=dict(calls=engine.calls,rows=[(s.start,s.end,s.text) for s in out],residual=residual(r),followups=r['partial_gap_followups'],handoff=len(pending))
        return dict(version=__version__,cases=cases)

def compare(baseline,candidate):
    def child(root):
        env=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
        return json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),'--probe',str(root)],cwd=root,env=env,timeout=90))
    b,c=child(baseline),child(candidate);x,y=b['cases'],c['cases']
    gates=dict(baseline_correct=b['version']=='18.0.262rc1080',
      duplicate_reservations_reduced=x['duplicate_partial']['reservations']==3 and y['duplicate_partial']['reservations']==1,
      accepted_row_parity=x['duplicate_partial']['rows']==y['duplicate_partial']['rows'],
      independent_tails_retained=not x['duplicate_partial']['residual'] and [r[:2] for r in y['duplicate_partial']['residual']]==[[0,3200],[11200,16000]],
      covered_discovery_avoided=x['covered_discovery']['calls']==2 and y['covered_discovery']['calls']==1,
      covered_output_parity=x['covered_discovery']['rows']==y['covered_discovery']['rows'],
      ctc_row_parity=x['ctc_partial']['rows']==y['ctc_partial']['rows'],
      ctc_tails_retained=not x['ctc_partial']['residual'] and [r[:2] for r in y['ctc_partial']['residual']]==[[0,3200],[11200,16000]],
      ambiguous_timing_abstains=len(x['timing_conflict']['rows'])==1 and not y['timing_conflict']['rows'] and y['timing_conflict']['residual'][0][2]=='independent_only_no_verified_timecode',
      low_gain_followup_avoided=x['low_gain']['followups']==1 and y['low_gain']['followups']==0 and y['low_gain']['calls']<x['low_gain']['calls'],
      low_gain_residual_handoff=y['low_gain']['handoff']>0 and y['low_gain']['residual'][0][2]=='no_material_gain')
    return dict(schema=1,scope='Generated PCM, scripted ASR/Sherpa/CTC; exact scheduling, residuals and model call counts, not actual recognition quality.',baseline_version=b['version'],candidate_version=c['version'],baseline=b,candidate=c,gates=gates,passed=all(gates.values()))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--probe',type=Path);p.add_argument('--baseline',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    if a.probe:print(json.dumps(probe(a.probe.resolve()),ensure_ascii=True))
    else:
        if not a.baseline or not a.output:p.error('--baseline and --output required')
        r=compare(a.baseline.resolve(),ROOT);a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8');print(r['gates']);sys.exit(0 if r['passed'] else 1)
