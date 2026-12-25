import wave
from types import SimpleNamespace as S
import pytest
from vnvoice.coverage_asr import windows,audit_coverage

def row(a,b,text='好',score=-.2):
    return S(start=a,end=b,text=text,avg_logprob=score,no_speech_prob=.1,compression_ratio=1.,words=[])

def test_windows_no_vad():
    assert list(windows([row(1,2)],15))==[(0,1),(2,14),(14,15)]

@pytest.fixture
def pcm(tmp_path):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''));f.writeframes(b'\0\0'*48000)
    return p

class Model:
    def __init__(self, texts): self.texts=iter(texts);self.calls=0
    def transcribe(self,audio,**kw):
        assert kw['vad_filter'] is False
        self.calls+=1
        text=next(self.texts)
        return iter([row(.1,.4,text)] if text else []),None

def test_recover_single_character(pcm):
    m=Model(['好','好','',''])
    old=row(1,2,'原文')
    out,report=audit_coverage(m,pcm,pcm,[old],'zh',3,{'beam_size':6})
    assert len(out)==2 and out[1] is old and report['recovered']==1 and report['scanned']==2

def test_disagreement_keeps_original(pcm):
    old=row(1,2,'原文');m=Model(['甲','乙','',''])
    out,report=audit_coverage(m,pcm,pcm,[old],'zh',3,{'beam_size':6})
    assert out==[old] and len(report['unresolved'])==1

def test_cancel(pcm):
    import threading
    stop=threading.Event();stop.set()
    with pytest.raises(InterruptedError): audit_coverage(Model([]),pcm,pcm,[],'zh',3,{'beam_size':6},cancel=stop)
