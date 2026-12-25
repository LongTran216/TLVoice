"""Real source WAV, scripted hypotheses; decoder workload not wall-clock or WER."""
import argparse,json,os,subprocess,sys,wave,tempfile
from pathlib import Path
from types import SimpleNamespace as S
ROOT=Path(__file__).resolve().parents[1]
REGIONS=[(500,960),(4000,5000),(8500,9548)]
def probe(root):
    from vnvoice import __version__
    from vnvoice.gap_batch_asr import recognize_packed
    from vnvoice.deep_gap_recovery import recover_residual
    from vnvoice.recovery_policy import DecodeBudget
    from vnvoice.recovery_attempt_evidence import balanced_windows
    from vnvoice.auto_recovery_ledger import record_empty,restore_history
    from vnvoice.subtitle_completion import CompletionRun
    class Model:
        def __init__(self,rows=()):self.calls=[];self.rows=rows
        def transcribe(self,x,**kw):self.calls.append(len(x));return iter(self.rows),S(language='en')
    def row(a,b,text):return S(start=a,end=b,text=text,words=[],avg_logprob=-.1,no_speech_prob=.05,compression_ratio=1.)
    path=root/'tests/media/rc52/narration.wav';opts={'beam_size':3,'patience':1};m=Model()
    with wave.open(str(path)) as f:
        p=recognize_packed(m,f,REGIONS,'en',opts,retry=False,budget=DecodeBudget(2,10))
        d=recover_residual(m,f,REGIONS,p,'en',opts,mode='balanced',budget=DecodeBudget(1,3))
    d.recovery_attempt_windows=balanced_windows('balanced',REGIONS,REGIONS,p.packed_report,d.deep_report,d)
    d.recovery_attempt_complete=False
    with tempfile.TemporaryDirectory() as t:
        folder=Path(t);key='a'*64;pcm='b'*64
        record_empty(folder,key,12000,REGIONS,d)
        pending=CompletionRun().plan(REGIONS,[],12000,prior_empty=restore_history(folder,key,12000))[0]
        extra={}; priority={}; saved=[]
        if __version__=='18.0.267rc1085':
            from vnvoice.context_resume import update,resume_targets
            update(folder,key,pcm,REGIONS,p.packed_report,d.deep_report,d)
            saved=resume_targets(folder,key,pcm,pending)
            extra={'resume_primary':saved};priority={'priority_targets':saved}
        m2=Model()
        with wave.open(str(path)) as f:
            p2=recognize_packed(m2,f,pending,'en',opts,retry=False,budget=DecodeBudget(2,10),**extra)
            d2=recover_residual(m2,f,pending,p2,'en',opts,mode='balanced',budget=DecodeBudget(1,3),**priority)
    m3=Model([row(.1,.2,'bad'),row(.55,.8,'ok')])
    with wave.open(str(path)) as f:
        p3=recognize_packed(m3,f,[(0,1500)],'en',opts,retry=False)
        d3=recover_residual(m3,f,[(0,1500)],[],'en',opts,mode='balanced',budget=DecodeBudget(1,3))
    def cues(rows):return [[r.start_ms,r.end_ms,r.text] for r in rows]
    return dict(version=__version__,first_samples=m.calls,next_samples=m2.calls,pending=pending,saved=saved,
        next_proposals=cues(d2),next_deferred=d2.deep_report['deferred'],confirmed=balanced_windows('balanced',pending,pending,p2.packed_report,d2.deep_report,d2),
        packed_cues=cues(p3),context_cues=cues(d3),packed_rejected=p3.packed_report.get('pcm_zero_candidates_rejected',0),context_rejected=d3.deep_report.get('pcm_zero_candidates_rejected',0))
def compare(baseline,candidate):
    def child(root):
        e=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
        return json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),'--probe',str(root)],cwd=root,env=e,timeout=60))
    b,c=child(baseline),child(candidate)
    gates=dict(version=b['version']=='18.0.266rc1084' and c['version']=='18.0.267rc1085',
        first_pass_parity=b['first_samples']==c['first_samples'],exact_handoff=b['pending']==c['pending']==c['saved']==[[500,960]],
        next_samples=b['next_samples']==[7360,24960] and c['next_samples']==[24960],
        complete=b['confirmed']==c['confirmed']==[[500,960]] and b['next_deferred']==c['next_deferred']==0,
        no_fabrication=b['next_proposals']==c['next_proposals']==[],
        packed_pcm_guard=b['packed_cues']==[[100,200,'bad'],[550,800,'ok']] and c['packed_cues']==[[550,800,'ok']] and c['packed_rejected']==1,
        context_pcm_guard=b['context_cues']==[[100,200,'bad'],[550,800,'ok']] and c['context_cues']==[[550,800,'ok']] and c['context_rejected']>=1)
    return dict(scope=__doc__,baseline=b,candidate=c,gates=gates,passed=all(gates.values()))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--probe',type=Path);p.add_argument('--baseline',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    if a.probe:print(json.dumps(probe(a.probe.resolve())))
    else:
        r=compare(a.baseline.resolve(),ROOT);a.output.write_text(json.dumps(r,indent=2),encoding='utf8');print(r['gates']);sys.exit(not r['passed'])
