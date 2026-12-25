"""Native PCM + soundfile analysis; recognizers simulated, no real-model accuracy."""
import json
import tempfile
import wave
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import patch
from vnvoice import __version__, chinese_asr as ca
from vnvoice.asr_consensus import apply_consensus


def benchmark(scenario):
    loads=[]; decodes=[]
    def resolve(engine,language):
        if scenario=='missing_second' and engine=='paraformer-zh':
            return 'none',None,'missing Paraformer'
        return engine,{'path':'mock'},''
    class Recognizer:
        def __init__(self,engine): self.engine=engine
        def create_stream(self):
            st=S(result=S(text='萧炎来到这里',event='speech',emotion='neutral'),samples=0)
            def accept(rate,x): st.samples=len(x)
            st.accept_waveform=accept
            return st
        def decode_stream(self,st): decodes.append((self.engine,st.samples))
    def create(engine,*args):
        loads.append(engine); return Recognizer(engine)
    def row(a,b,silence=.1,score=-1.5):
        return S(start=a,end=b,text='萧言来到这里',words=[],no_speech_prob=silence,avg_logprob=score,compression_ratio=1.)
    if scenario=='uncertain_starvation':
        raw=[row(i*24,(i+1)*24,.9,-2.) for i in range(5)]+[row(120,121)]
    elif scenario=='overlap_starvation':
        raw=[row(0,24,.1,-2.) for _ in range(5)]+[row(25,26)]
    else: raw=[row(0,1)]
    with tempfile.TemporaryDirectory() as d:
        wav=Path(d)/'source.wav'; report=Path(d)/'report.json'
        with wave.open(str(wav),'wb') as w:
            w.setparams((1,2,16000,0,'NONE',''))
            w.writeframes(b'\x00\x10'*int(max(r.end for r in raw)*16000))
        with patch.object(ca,'resolve_gap_verifier',resolve),patch.object(ca,'create_recognizer',create):
            out=apply_consensus(wav,raw,'zh',report)
        rep=json.loads(report.read_text())
    return dict(scenario=scenario,model_loads=loads,decode_calls=len(decodes),decoded_samples=sum(n for _,n in decodes),applied=rep['applied'],last_corrected=out[-1].text!=raw[-1].text,requested=rep.get('requested_windows',{}),preflight_excluded=rep.get('preflight_excluded',{}))

if __name__=='__main__':
    print(json.dumps(dict(version=__version__,cases=[benchmark(s) for s in ('uncertain_starvation','overlap_starvation','missing_second')]),ensure_ascii=False,indent=2))
