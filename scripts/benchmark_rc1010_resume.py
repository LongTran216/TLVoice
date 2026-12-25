"""Synthetic bounded recovery A/B fixture. Run with PYTHONPATH=src in either release."""
import tempfile,wave
from pathlib import Path
from types import SimpleNamespace as S
from vnvoice import __version__
from vnvoice.asr_recovery import recover_gaps
class Model:
    def __init__(self): self.calls=0
    def transcribe(self,samples,**opts):
        self.calls+=1
        return iter([S(start=0.,end=len(samples)/16000,text='xin chào',words=[],avg_logprob=-.2,no_speech_prob=.05,compression_ratio=1.)]),None
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/'a.wav'; ck=Path(tmp)/'cache'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes((12000).to_bytes(2,'little')*160000)
    print(__version__)
    for i in range(4):
        model=Model(); report={}
        out=recover_gaps(model,p,[],'vi',10,{'beam_size':4},fraction=2,max_candidates=2,speech_spans=[(j*16000,j*16000+12000) for j in range(6)],checkpoint=ck,report=report)
        print(i+1,'rows',len(out),'calls',model.calls,'cache hits',report['pass_hits'],'deferred',report.get('deferred','not reported'))
