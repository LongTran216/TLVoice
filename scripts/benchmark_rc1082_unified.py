"""Compare untouched RC1081 and RC1082 on exact PCM/geometry and scripted providers."""
import argparse,json,os,subprocess,sys,tempfile,wave
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def probe(root):
    from benchmark_rc1081_convergence import probe as previous
    prior=previous(root)
    from vnvoice.recovery_convergence import Convergence
    from vnvoice.recognition_quality_controller import final_quality
    from vnvoice.recall_alignment import recover_aligned
    from vnvoice.recall_verifier import confirm_pending,select_pending
    from vnvoice.unified_verification import VerificationDirector
    from vnvoice.video_tools import Cue
    from types import SimpleNamespace as S
    def row(a,b):return S(start=a,end=b,text='xin chào',words=[],avg_logprob=-.1,no_speech_prob=.05,compression_ratio=1.)
    def report():return dict(acoustic_view_routing={},independent_checked=0,independent_recovered=0,recovered=0,unresolved=[])
    class V:
        calls=0
        def create_stream(self):return S(accept_waveform=lambda *a:None,result=S(text='xin chào'))
        def decode_stream(self,s):self.calls+=1
    r=report();r['unresolved']=[dict(start=0,end=.05,reason='inference_budget'),dict(start=.05,end=.1,reason='independent_partial_coverage'),dict(start=.1,end=.15,reason='ctc_partial_coverage')]
    q=Convergence([(0,3200)],[]).finish(r)
    micro=final_quality([Cue(0,1000,'x')],{'speech_spans':[(0,17264)]})
    missing=final_quality([Cue(0,1000,'x')],{})
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'pcm.wav'
        def pcm(v):
            with wave.open(str(p),'wb') as f:
                f.setparams((1,2,16000,0,'NONE',''));f.writeframes(v.to_bytes(2,'little',signed=True)*32000)
        pcm(0);r=report();r['unresolved']=[dict(start=0,end=1,reason='independent_only_no_verified_timecode',independent='xin chào',independent_checked=True)]
        calls=[]
        def align(*args):calls.append(1);return (200,700)
        out=recover_aligned([],p,r,align)
        zero=dict(calls=len(calls),rows=len(out),remaining=len(r['unresolved']))
        pcm(1000);r=report();out=confirm_pending([],[(0,2,[[row(.3,.6)],[row(0,.3)],[row(.6,.9)]])],p,V(),r)
        triple=dict(rows=len(out),conflicts=r.get('independent_timing_conflicts',0))
        r=report();out=confirm_pending([],[(0,1,[[row(0,1)]]),(.2,.8,[[row(.2,.8)]])],p,V(),r)
        stale=dict(rows=len(out),review=len(r.get('independent_review_windows',[])))
    return dict(version=prior['version'],prior=prior['cases'],cases=dict(
        fragmentation=q['action_samples'],micro=micro.get('micro_residual',{}).get('samples',0),
        map_route='review_speech_map' in missing['next_actions'],ctc_zero=zero,timing_triple=triple,stale=stale))

def compare(baseline,candidate,candidate_version="18.0.264rc1082"):
    def child(root):
        env=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
        return json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),'--probe',str(root)],cwd=root,env=env,timeout=90))
    b,c=child(baseline),child(candidate);x,y=b['cases'],c['cases']
    gates=dict(baseline_correct=b['version']=='18.0.263rc1081',
        candidate_correct=c['version']==candidate_version,
        recovery_regression_parity=b['prior']==c['prior'],
        micro_accounted=x['micro']==0 and y['micro']==1264,
        map_routed=not x['map_route'] and y['map_route'],
        partition_conserved=sum(x['fragmentation'].values())==sum(y['fragmentation'].values())==3200,
        fragmented_budget_retained=x['fragmentation'].get('continue_checkpoint',0)==0 and y['fragmentation'].get('continue_checkpoint')==800,
        fragmented_residual_retained=y['fragmentation'].get('review_residual')==1600,
        zero_ctc_avoided=x['ctc_zero']['calls']==1 and y['ctc_zero']['calls']==0 and x['ctc_zero']['rows']==y['ctc_zero']['rows']==0 and y['ctc_zero']['remaining']==1,
        nontransitive_conflict=x['timing_triple']['rows']==1 and y['timing_triple']['rows']==0 and y['timing_triple']['conflicts']==1,
        stale_review_preserved=x['stale']['review']==0 and y['stale']['review']==1 and x['stale']['rows']==y['stale']['rows']==1)
    return dict(schema=1,scope='Generated PCM and scripted providers, not real-model recognition accuracy, RTF, or Windows RAM.',baseline_version=b['version'],candidate_version=c['version'],baseline=b,candidate=c,gates=gates,passed=all(gates.values()))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--probe',type=Path);p.add_argument('--baseline',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    if a.probe:print(json.dumps(probe(a.probe.resolve()),ensure_ascii=True))
    else:
        if not a.baseline or not a.output:p.error('--baseline and --output required')
        r=compare(a.baseline.resolve(),ROOT);a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8');print(r['gates']);sys.exit(0 if r['passed'] else 1)
