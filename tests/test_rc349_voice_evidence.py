import numpy as np
import pytest
from vnvoice import voice_sample_quality as q, voice_reference_quality as r


def test_duplicate_windows(monkeypatch):
    x=np.random.default_rng(349).uniform(-.12,.12,64000).astype('float32')
    expected=q.select_context_samples(x,[(0,len(x))])
    original=q.sample_quality; calls=[]
    def quality(a,rate):
        calls.append(1); return original(a,rate)
    monkeypatch.setattr(q,'sample_quality',quality)
    actual=q.select_context_samples(x,[(0,len(x))]*5)
    count=len(calls); calls.clear()
    q.select_context_samples(x,[(0,len(x))])
    assert count==len(calls) and len(actual)==len(expected)==2
    assert all(np.array_equal(a,b) for a,b in zip(actual,expected))

@pytest.mark.parametrize('fast',[True,False])
def test_changed_during_inspection(tmp_path,monkeypatch,fast):
    import soundfile as sf
    p=tmp_path/'voice.wav'; sf.write(p,np.full(16000,.1),16000)
    monkeypatch.setattr(r,'reference_unchanged',lambda *a:False)
    with pytest.raises(ValueError,match='thay đổi'): r.inspect_reference(p,signal_only=fast)


def test_prepare_source_replaced(tmp_path,monkeypatch):
    import soundfile as sf
    p=tmp_path/'voice.wav'; sf.write(p,np.full(16000,.1),16000)
    original=r.inspect_reference
    def inspect(*a,**kw):
        result=original(*a,**kw)
        sf.write(p,np.full(16000,.2),16000)
        return result
    monkeypatch.setattr(r,'inspect_reference',inspect)
    out=tmp_path/'new.wav'
    with pytest.raises(ValueError,match='thay đổi'): r.prepare_reference(p,out)
    assert not out.exists()


def test_deep_source_changed(tmp_path,monkeypatch):
    import soundfile as sf
    from vnvoice import subtitle_ai, model_manager
    from vnvoice.video_tools import Cue
    p=tmp_path/'voice.wav'; sf.write(p,np.full(16000,.1),16000)
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True})
    def recognize(*a,**kw):
        sf.write(p,np.full(16000,.2),16000)
        return [Cue(0,1000,'hello')]
    monkeypatch.setattr(subtitle_ai,'transcribe_video',recognize)
    with pytest.raises(ValueError,match='thay đổi'): r.inspect_reference_deep(p,transcript='hello')
