"""Compare previous and current real PCM + scripted decoders. Not model quality."""
import argparse,json,os,subprocess,sys,tempfile,wave
from pathlib import Path
from types import SimpleNamespace as S
from time import perf_counter
p=argparse.ArgumentParser()
p.add_argument('--baseline',type=Path)
p.add_argument('--child',action='store_true')
args=p.parse_args()

def worker():
    from vnvoice.pipeline_recovery import recover_selectively
    from vnvoice.recall_verifier import confirm_pending
    from vnvoice.recovery_convergence import residual_plan
    from vnvoice.recognition_quality_controller import final_quality
    class Engine:
        def __init__(self,r):self.r=r;self.calls=0;self.samples=0
        def transcribe(self,audio,**kw):
            self.calls+=1;self.samples+=len(audio)
            return iter([self.r]),S(language='en')
    class Independent:
        calls=0
        def create_stream(self):return S(accept_waveform=lambda *a:None,result=S(text='real ghost'))
        def decode_stream(self,s):self.calls+=1
    row=S(start=0,end=1,text='real ghost',words=[S(start=.1,end=.4,word='real',probability=.9),S(start=.7,end=.9,word=' ghost',probability=.9)],avg_logprob=-.1,no_speech_prob=.05,compression_ratio=1.)
    root=Path(__file__).resolve().parents[2]
    results={}
    with tempfile.TemporaryDirectory() as tmp:
        wav=Path(tmp)/'mixed.wav'
        for name,active in [('ghost_token',8000),('quiet_nonzero',16000)]:
            with wave.open(str(wav),'wb') as f:
                f.setparams((1,2,16000,0,'NONE',''));f.writeframes(b'\x01\x00'*active+bytes((16000-active)*2))
            m=Engine(row);pending=[];start=perf_counter()
            out,r=recover_selectively(m,wav,[],'en',1.,{'beam_size':3},[(0,16000)],high_recall=True,adaptive_gaps=True,pending=pending)
            results[name]=dict(calls=m.calls,decoded_samples=m.samples,accepted=[s.text for s in out],seconds=perf_counter()-start,avoided_seconds=r.get('pcm_confirmation_avoided_seconds',0),residual_plan=residual_plan([(0,16000)] if not out else [],r)['action_samples'])
            if name=='ghost_token':
                ir=dict(acoustic_view_routing={},unresolved=[],recovered=0,independent_recovered=0,independent_checked=0)
                independent=Independent();output=confirm_pending([],[(0,1,[[row]])],wav,independent,ir)
                results['independent_ghost_token']=dict(calls=independent.calls,accepted=[s.text for s in output])
        ir=dict(acoustic_view_routing={},unresolved=[dict(start=0,end=1,reason='inference_budget')],recovered=0,independent_recovered=0,independent_checked=0)
        independent=Independent();confirm_pending([],[(0,1,[])],wav,independent,ir)
        results['independent_text_only']=dict(reasons=[r['reason'] for r in ir['unresolved']],actions=residual_plan([(0,16000)],ir)['action_samples'])
    return results
if args.child:
    print(json.dumps(worker(),ensure_ascii=False))
else:
    root=Path(__file__).resolve().parents[2]
    results={}
    for name,path in [('baseline',args.baseline.resolve()),('candidate',root)]:
        env=dict(os.environ,PYTHONPATH=str(path/'src'),PYTHONDONTWRITEBYTECODE='1')
        results[name]=json.loads(subprocess.check_output([sys.executable,__file__,'--child'],env=env,text=True))
    print(json.dumps(results,ensure_ascii=False,indent=2))
