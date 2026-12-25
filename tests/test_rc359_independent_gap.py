import wave
from types import SimpleNamespace as S
import numpy as np
import pytest
from vnvoice import chinese_asr as ca
from vnvoice.independent_gap_review import independent_review
from vnvoice.video_tools import Cue

@pytest.fixture
def pcm(tmp_path):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(np.full(16000*40,1000,dtype='<i2').tobytes())
    return p

class Recognizer:
    def __init__(self, event='speech',text='漏掉的话'):
        self.calls=0; self.event=event; self.text=text
    def create_stream(self):
        return S(accept_waveform=lambda rate,audio: None,result=S(event=self.event,text=self.text))
    def decode_stream(self,st): self.calls+=1

@pytest.mark.parametrize('event,expected',[('speech',1),('music',0),('',0),('noise',0)])
def test_review(pcm,monkeypatch,event,expected):
    m=Recognizer(event)
    monkeypatch.setattr(ca,'resolve_gap_verifier',lambda *a:('sensevoice',{'path':'fake'},''))
    monkeypatch.setattr(ca,'create_recognizer',lambda *a:m)
    old=Cue(0,500,'已有')
    with wave.open(str(pcm),'rb') as f:
        out=independent_review(f,[(0,1000)],[old],'zh','sensevoice')
    assert out[0] is old and len(out)==1+expected and m.calls==1
    assert out.independent_report['added']==expected
    if expected: assert (out[1].start_ms,out[1].end_ms)==(500,1000)

@pytest.mark.parametrize('language',['auto','zh'])
def test_unavailable(pcm,monkeypatch,language):
    monkeypatch.setattr(ca,'resolve_gap_verifier',lambda *a:('none',None,'missing'))
    monkeypatch.setattr(ca,'create_recognizer',lambda *a:pytest.fail('loaded'))
    with wave.open(str(pcm),'rb') as f:
        out=independent_review(f,[(0,1000)],[],language,'sensevoice')
    assert not out and out.independent_report['warning'] and out.independent_report['deferred']==1

def test_budget(pcm,monkeypatch):
    m=Recognizer()
    monkeypatch.setattr(ca,'resolve_gap_verifier',lambda *a:('sensevoice',{'path':'fake'},''))
    monkeypatch.setattr(ca,'create_recognizer',lambda *a:m)
    with wave.open(str(pcm),'rb') as f:
        out=independent_review(f,[(i*1000,i*1000+500) for i in range(40)],[],'zh','sensevoice')
    assert m.calls==32 and out.independent_report['deferred']==8

def test_cancel(pcm):
    import threading
    stop=threading.Event(); stop.set()
    with wave.open(str(pcm),'rb') as f, pytest.raises(InterruptedError):
        independent_review(f,[(0,1000)],[],'zh','sensevoice',cancel=stop)

def test_worker_uses_selected_engine_after_whisper(pcm,monkeypatch,tmp_path):
    from vnvoice import decoded_audio_cache, model_manager, region_asr, dialogue_recovery, gap_batch_asr, deep_gap_recovery, region_model_cache
    mp=tmp_path/'model'; mp.mkdir()
    events=[]
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda src,dst,**kw: dst.write_bytes(pcm.read_bytes()) and {})
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(mp)})
    monkeypatch.setattr(region_asr,'_LazyRegionModel',lambda *a:S(close=lambda retain: events.append('close')))
    monkeypatch.setattr(region_model_cache,'release',lambda: events.append('release'))
    monkeypatch.setattr(gap_batch_asr,'recognize_packed',lambda *a:[Cue(0,500,'已有')])
    monkeypatch.setattr(deep_gap_recovery,'recover_residual',lambda *a:a[3])
    monkeypatch.setattr(ca,'resolve_gap_verifier',lambda *a:('paraformer-zh',{'path':'fake'},''))
    def create(*a):
        assert events==['close','release']
        return Recognizer(event='')
    monkeypatch.setattr(ca,'create_recognizer',create)
    out=dialogue_recovery.recognize_timeline_regions.__wrapped__(pcm,[(0,1000)],'zh','small',packed=True,deep=True,verifier='paraformer-zh')
    assert len(out)==2 and out.independent_report['approximate']==[(500,1000,'漏掉的话')]


def test_model_error_preserves_whisper(pcm,monkeypatch):
    monkeypatch.setattr(ca,'resolve_gap_verifier',lambda *a:('sensevoice',{'path':'fake'},''))
    def fail(*a): raise RuntimeError('model unavailable')
    monkeypatch.setattr(ca,'create_recognizer',fail)
    old=Cue(0,500,'已有')
    with wave.open(str(pcm),'rb') as f:
        out=independent_review(f,[(0,1000)],[old],'zh','sensevoice')
    assert out==[old] and out.independent_report['deferred']==1 and out.independent_report['warning']
