import wave
from types import SimpleNamespace as S
import numpy as np
import pytest
from vnvoice.gap_batch_asr import recognize_packed
from vnvoice import acoustic_intelligence
from test_rc339_gap_packing import pcm, segment

class Empty:
    def __init__(self): self.calls=0
    def transcribe(self,x,**kw):
        self.calls+=1
        return iter([]),S(language='zh')

@pytest.mark.parametrize('language,changed,expected',[('zh',False,1),('zh',True,2),('auto',False,2)])
def test_retry_exact_empty_input(tmp_path,monkeypatch,language,changed,expected):
    monkeypatch.setattr(acoustic_intelligence,'recovery_view',lambda x:(x*.5 if changed else x,'test'))
    model=Empty(); events=[]
    with wave.open(str(pcm(tmp_path/'x.wav',10)),'rb') as f:
        assert recognize_packed(model,f,[(1000,1500),(3000,3500)],language,dict(beam_size=5,patience=1),progress=lambda a,b,c:events.append((a,b)))==[]
    assert model.calls==expected
    assert events==sorted(events) and events[-1]==(4,4)

def test_regroup_still_retries(tmp_path,monkeypatch):
    monkeypatch.setattr(acoustic_intelligence,'recovery_view',lambda x:(x,'test'))
    class Model(Empty):
        def transcribe(self,x,**kw):
            self.calls+=1
            return iter([segment(.1,.4)]),S(language='zh')
    model=Model(); events=[]
    with wave.open(str(pcm(tmp_path/'x.wav',10)),'rb') as f:
        cues=recognize_packed(model,f,[(1000,1500),(3000,3500)],'zh',dict(beam_size=5,patience=1),progress=lambda a,b,c:events.append((a,b)))
    assert model.calls==2
    assert [c.start_ms for c in cues]==[1100,3100]
    assert events[0]==(3,4) and events[-1]==(4,4)

def test_invalid_alternate_clock(tmp_path,monkeypatch):
    monkeypatch.setattr(acoustic_intelligence,'recovery_view',lambda x:(x[:-1],'test'))
    with wave.open(str(pcm(tmp_path/'x.wav',10)),'rb') as f:
        with pytest.raises(ValueError,match='kiểm chứng'):
            recognize_packed(Empty(),f,[(1000,1500)],'zh',dict(beam_size=5,patience=1))
