import wave
from types import SimpleNamespace as S
import numpy as np
import pytest
from vnvoice.deep_gap_recovery import residual_windows, recover_residual, project_row
from vnvoice.video_tools import Cue
from vnvoice import dialogue_recovery as r
from vnvoice.pipeline_recovery import recover_selectively


def row(a,b,text='好',words=()):
    return S(start=a,end=b,text=text,words=list(words),avg_logprob=-.15,no_speech_prob=.1,compression_ratio=1.)


def wav(p, silence=False):
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes((np.zeros(160000,dtype='<i2') if silence else np.full(160000,1200,dtype='<i2')).tobytes())
    return p

class Model:
    def __init__(self,results): self.results=iter(results); self.calls=[]
    def transcribe(self,audio,**kw):
        self.calls.append((len(audio),kw)); return iter(next(self.results)),S(language='zh')


def test_residual_partial_and_unresolved():
    assert residual_windows([(1000,3000),(5000,6000)],[Cue(1100,1700,'已识别')])==[(1700,3000),(5000,6000)]


def test_context_projection_complete_words_only():
    words=[S(start=.1,end=.4,word='旧',probability=.9),S(start=.7,end=1.,word='新',probability=.9)]
    s=row(.1,1.,'旧新',words)
    p=project_row(s,1000,1600,2200,1.2)
    assert p.text=='新' and p.start==1.7 and p.end==2.
    assert project_row(s,1000,1800,2200,1.2) is None
    words[1].probability=.4
    assert project_row(s,1000,1600,2200,1.2) is None
    assert project_row(row(.1,1.,'旧新'),1000,1600,2200,1.2) is None


def test_deep_recovery_partial_and_empty(tmp_path):
    m=Model([[row(.8,1.4,'第二句')],[row(.7,1.1,'漏掉')]])
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        out=recover_residual(m,f,[(1000,3000),(5000,6000)],[Cue(1000,1700,'第一句')],'auto',{'beam_size':3,'patience':1})
    assert [(c.start_ms,c.end_ms,c.text) for c in out]==[(1000,1700,'第一句'),(1900,2500,'第二句'),(5100,5500,'漏掉')]
    assert all(k['language'] is None and not k['vad_filter'] and k['beam_size']==6 for _,k in m.calls)


def test_exact_silence_and_cancel(tmp_path):
    import threading
    m=Model([])
    with wave.open(str(wav(tmp_path/'a.wav',True)),'rb') as f:
        assert recover_residual(m,f,[(1000,2000)],[],'zh',{'beam_size':3,'patience':1})==[]
        stop=threading.Event(); stop.set()
        with pytest.raises(InterruptedError): recover_residual(m,f,[(1000,2000)],[],'zh',{'beam_size':3,'patience':1},stop)
    assert not m.calls


def test_auto_empty_retries_and_requires_confirmation(tmp_path):
    p=wav(tmp_path/'a.wav')
    for last,expected in [('好',1),('不同',0)]:
        m=Model([[],[row(.1,.5)],[row(.1,.5,last)]])
        out,report=recover_selectively(m,p,[],'zh',10,{'beam_size':3},[(16000,32000)],high_recall=True)
        assert len(m.calls)==3 and len(out)==expected and report['empty_retries']==1


def test_worker_deep_path(tmp_path,monkeypatch):
    from vnvoice import decoded_audio_cache, model_manager, region_asr
    p=wav(tmp_path/'a.wav'); mp=tmp_path/'model'; mp.mkdir()
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda src,dst,**kw: dst.write_bytes(p.read_bytes()) and {})
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(mp)})
    m=Model([[row(0,.7,'一')],[row(.8,1.4,'二')]])
    m.close=lambda retain: None
    monkeypatch.setattr(region_asr,'_LazyRegionModel',lambda *a:m)
    progress=[]
    out=r.recognize_timeline_regions.__wrapped__(p,[(1000,3000)],'zh','small',packed=True,deep=True,progress=lambda a,b,c:progress.append(a/b))
    assert [c.text for c in out]==['一','二']
    assert progress==sorted(progress) and progress[-1]==1


def test_global_budget_high_recall_only():
    from vnvoice.inference_director import InferenceDirector
    old=InferenceDirector(180).report; new=InferenceDirector(180,high_recall=True).report
    assert old['call_limit']==18 and new['call_limit']==36
    assert new['audio_limit']==2*old['audio_limit'] and new['time_limit']==2*old['time_limit']
    assert InferenceDirector(180,False,high_recall=True).report['call_limit'] is None
