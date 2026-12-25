"""PCM + real legacy ASR dispatcher, deterministic fake model, no WER claim."""
import json, tempfile, wave
from pathlib import Path
from types import SimpleNamespace as S
from vnvoice.asr_recovery import recover_gaps

def row(a,b,text='xin chào'):
    return S(start=a,end=b,text=text,words=[],avg_logprob=-.2,no_speech_prob=.05,compression_ratio=1.)

class Model:
    def __init__(self): self.calls=[]
    def transcribe(self,x,**opts):
        self.calls.append((len(x),opts['beam_size']))
        return iter([row(0,len(x)/16000)]),None

def main():
    with tempfile.TemporaryDirectory() as root:
        p=Path(root)/'input.wav'
        with wave.open(str(p),'wb') as f:
            f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x00\x10\x00\xf0'*16000*10)
        old=[row(i*2,i*2+1,'câu gốc') for i in range(8)]
        spans=[(i*32000,i*32000+24000) for i in range(8)]
        def run(original,targets,**kw):
            model=Model(); report={}
            out=recover_gaps(model,p,original,'vi',20,{'beam_size':4},speech_spans=targets,fraction=2,report=report,**kw)
            return dict(calls=len(model.calls),audio_seconds=report['audio_seconds'],recovered=len(out)-len(original),
                unresolved=report['unresolved'],deferred=report['deferred'],status=report['status'],
                recovered_intervals=[(r.start,r.end) for r in out if r not in original],blocked_hits=report.get('tight_retry_blocked_hits',0))
        result={'eight_short_residuals':run(old,spans,max_candidates=16)}
        cp=Path(root)/'checkpoint'
        result['bounded_resume']=[run(old[:1],spans[:1],checkpoint=cp,max_candidates=1) for _ in range(3)]
        print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
