"""Deterministic A/B of shared-budget admission; real WAV, fake engines."""
import json
from pathlib import Path
import tempfile
import wave
from types import SimpleNamespace as S
from vnvoice import __version__
from vnvoice.adaptive_asr import retry_segments
from vnvoice.asr_recovery import verify_recovered
from vnvoice.inference_director import InferenceDirector


def row(a,b,text='hello',score=-1.5):
    return S(start=a,end=b,text=text,avg_logprob=score,no_speech_prob=.1,compression_ratio=1.,words=[])


def budget(remaining):
    d=InferenceDirector(30)
    with d.attempt('prior',12-remaining): pass
    return d


class Model:
    def __init__(self): self.calls=[]
    def transcribe(self,audio,**kw):
        self.calls.append(len(audio)); return iter([row(.2,1.2,score=-.1)]),None


class Verifier:
    def __init__(self): self.calls=[]
    def create_stream(self):
        s=S(result=S(text='hello')); s.accept_waveform=lambda rate,x:self.calls.append(len(x)); return s
    def decode_stream(self,s): pass


def main():
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'audio.wav'
        with wave.open(str(p),'wb') as f:
            f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x01\x02'*480000)
        result={'version':__version__, 'fixture':'30 s synthetic PCM, simulated decoders', 'remaining_audio_seconds':1.5,'cases':{}}
        rows=[row(1,4,'long',-2),row(8,9)]
        d=budget(1.5); model=Model(); report={}
        out=retry_segments(model,p,rows,'vi',{'beam_size':3},30,inference=d,report=report)
        result['cases']['retry']={'accepted':report['accepted'],'calls':len(model.calls),'decoded_samples':sum(model.calls),'deferred':report['deferred'],'prior_audio_seconds':10.5,'total_audio_seconds':d.report['audio_seconds'],'unchanged_long':out[0] is rows[0],'report':report}
        d=budget(1.5); v=Verifier(); report={}
        old=row(0,.5); long=row(1,4); short=row(8,9)
        out=verify_recovered([old,long,short],[old],p,v,inference=d,report=report)
        result['cases']['independent']={'accepted':report['accepted'],'calls':len(v.calls),'decoded_samples':sum(v.calls),'budget_denied':report['budget_denied'],'prior_audio_seconds':10.5,'total_audio_seconds':d.report['audio_seconds'],'original_preserved':out[0] is old,'output':[(s.start,s.end,s.text) for s in out],'report':report}
        print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
