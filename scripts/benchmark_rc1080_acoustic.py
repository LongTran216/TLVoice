"""Controlled A/B actual PCM and scripted ASR responses; no model accuracy claim."""
from pathlib import Path
import argparse,json,os,subprocess,sys,tempfile,wave
from types import SimpleNamespace as S
ROOT=Path(__file__).resolve().parents[1]

def probe(root):
    sys.path.insert(0,str(root/'src'))
    import numpy as np
    from vnvoice import __version__, background_intelligence as bg,pipeline_recovery
    from unittest.mock import patch
    def tone(freq,amp=.3,seconds=1):
        return (amp*np.sin(2*np.pi*freq*np.arange(round(16000*seconds))/16000)).astype(np.float32)
    def row(a,b,text='xin chào'):
        return S(start=a,end=b,text=text,words=[],avg_logprob=-.1,no_speech_prob=.05,compression_ratio=1.)
    class Engine:
        def __init__(self,fn):self.fn=fn;self.calls=[]
        def transcribe(self,x,**opts):
            self.calls.append(dict(samples=len(x),norm=float(np.linalg.norm(x)),beam=opts['beam_size']))
            return iter(self.fn(x)),S(language='vi')
    with tempfile.TemporaryDirectory() as t:
        t=Path(t);p=t/'audio.wav'
        def write(x):
            with wave.open(str(p),'wb') as f:
                f.setparams((1,2,16000,0,'NONE',''));f.writeframes(np.round(x*32767).astype('<i2').tobytes())
        def run(x,fn,cp=None):
            write(x);m=Engine(fn)
            with patch.object(bg,'speech_band_view',wraps=bg.speech_band_view) as flt:
                # New module imports the helper at module load. Instrument its
                # local call too; old module imports from bg inside the function.
                if __version__.endswith('rc1080'):
                    import vnvoice.acoustic_recovery_views as views
                    with patch.object(views,'speech_band_view',wraps=bg.speech_band_view):
                        out,r=pipeline_recovery.recover_selectively(m,p,[],'vi',len(x)/16000,{'beam_size':3},[(0,len(x))],high_recall=True,adaptive_gaps=True,checkpoint=cp)
                else:
                    out,r=pipeline_recovery.recover_selectively(m,p,[],'vi',len(x)/16000,{'beam_size':3},[(0,len(x))],high_recall=True,adaptive_gaps=True,checkpoint=cp)
            return dict(calls=len(m.calls),input_samples=sum(c['samples'] for c in m.calls),filter_calls=flt.call_count,
                        rows=[(round(s.start*16000),round(s.end*16000),s.text) for s in out],
                        unresolved=r['unresolved'],route=r.get('acoustic_view_routing',{}),cache_hits=r['cache_hits'])
        normal=tone(440)
        case={}
        case['inband']=run(normal,lambda x:[row(0,len(x)/16000)])
        # Scripted ASR accepts only when a minimum signal norm survives.
        case['low_frequency']=run(tone(25),lambda x:[row(0,len(x)/16000)] if np.linalg.norm(x)>10 else [])
        case['mixed_silent_row']=run(np.r_[tone(440,seconds=.5),np.zeros(8000)],lambda x:[row(0,.5),row(.5,1,'ma')])
        cp=t/'cache'
        case['empty_first']=run(normal,lambda x:[],cp)
        case['recover_after_empty']=run(normal,lambda x:[row(0,len(x)/16000)],cp)
        case['warm_success']=run(normal,lambda x:[row(0,len(x)/16000)],cp)
        return dict(version=__version__,cases=case)

def compare(baseline,candidate):
    def child(root):
        env=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
        return json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),'--probe',str(root)],cwd=root,env=env,timeout=90))
    b,c=child(baseline),child(candidate);x,y=b['cases'],c['cases']
    gates=dict(baseline_correct=b['version']=='18.0.261rc1079',
      inband_output_parity=x['inband']['rows']==y['inband']['rows'] and len(y['inband']['rows'])==1,
      inband_filter_avoided=x['inband']['filter_calls']>0 and y['inband']['filter_calls']==0,
      inband_two_decodes=x['inband']['calls']==y['inband']['calls']==2,
      lowfreq_view_preserved=y['low_frequency']['route']['filter_rejected']==1 and len(y['low_frequency']['rows'])==1,
      lowfreq_fewer_decodes=x['low_frequency']['calls']==3 and y['low_frequency']['calls']==2,
      mixed_silent_candidate_blocked=len(x['mixed_silent_row']['rows'])==2 and y['mixed_silent_row']['rows']==x['mixed_silent_row']['rows'][:1],
      mixed_suspicion_retained=any(r['reason']=='candidate_pcm_zero' for r in y['mixed_silent_row']['unresolved']),
      stale_empty_retried=x['recover_after_empty']['calls']==0 and not x['recover_after_empty']['rows'] and y['recover_after_empty']['calls']==2 and len(y['recover_after_empty']['rows'])==1,
      weak_not_persisted=y['empty_first']['route']['weak_checkpoint_not_saved']==2,
      positive_checkpoint_reused=y['warm_success']['calls']==0 and y['warm_success']['cache_hits']==2 and y['warm_success']['rows']==y['recover_after_empty']['rows'])
    return dict(schema=1,scope='Actual generated 16k PCM; scripted ASR and replay; not CER/WER or production CPU benchmark.',baseline_version=b['version'],candidate_version=c['version'],baseline=b,candidate=c,gates=gates,passed=all(gates.values()))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--probe',type=Path);p.add_argument('--baseline',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    if a.probe:print(json.dumps(probe(a.probe.resolve()),ensure_ascii=True))
    else:
        if not a.baseline or not a.output:p.error('--baseline and --output required')
        r=compare(a.baseline.resolve(),ROOT);a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8');print(r['gates']);sys.exit(0 if r['passed'] else 1)
