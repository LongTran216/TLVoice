import sys
import types
import pytest
from vnvoice import engine, resource_runtime as r, tts_idle

@pytest.fixture
def sdk(monkeypatch, tmp_path):
    import numpy as np
    import soundfile as sf
    monkeypatch.chdir(tmp_path)
    calls=[]
    class SDK:
        def __init__(self, **kwargs): calls.append(('load', kwargs))
        def infer(self, text, **kwargs): calls.append(('infer', text, kwargs)); return np.ones(800,dtype='float32')*.1
        def save(self, audio, path):
            calls.append(('save', audio, path)); sf.write(path,audio,8000)
    monkeypatch.setitem(sys.modules,'vieneu',types.SimpleNamespace(Vieneu=SDK))
    monkeypatch.setattr(r,'memory_snapshot',lambda:{'available':10*2**30,'total':16*2**30})
    monkeypatch.setattr(r,'_profile','balanced')
    yield calls
    with r.MODEL_LOCK: tts_idle.release()


def test_budget_and_reuse(sdk):
    import numpy as np
    import soundfile as sf
    sf.write("sample.wav", np.full(800, .1, dtype="float32"), 8000)
    e=engine.VieNeuEngine()
    with r.task_cpu_ceiling(1):
        e.synthesize('Xin chào','a.wav',voice='Mặc định')
        e.synthesize('Chào bạn','b.wav',reference_audio='sample.wav')
    assert sdk[0]==('load',{'backend':'onnx','device':'cpu','threads':1})
    assert sdk[1]==('infer','Xin chào',{'denoise':True})
    assert sdk[3]==('infer','Chào bạn',{'denoise':True,'ref_audio':'sample.wav'})
    status=e.performance_status()
    assert status['loads']==1 and status['infer_calls']==status['completed']==2
    assert status['cpu_threads']==1 and status['ready']
    assert all(status[k]>=0 for k in ('load_seconds','infer_seconds','save_seconds'))
    with r.MODEL_LOCK: tts_idle.release(e)
    assert e.performance_status()['cpu_threads'] is None
    e.synthesize('Tiếp tục','c.wav')
    assert e.performance_status()['loads']==2


def test_failure_not_completed(sdk,monkeypatch):
    e=engine.VieNeuEngine(); e.load()
    def fail(*a,**k): raise ValueError('bad inference')
    monkeypatch.setattr(e._tts,'infer',fail)
    with pytest.raises(ValueError): e.synthesize('Xin chào','a.wav')
    status=e.performance_status()
    assert status['infer_calls']==1 and status['completed']==0 and not status['ready']


def test_benchmark_real_wav_fake_model(sdk,monkeypatch):
    import soundfile as sf
    import numpy as np
    from vnvoice.tts_benchmark import benchmark
    cls=sys.modules['vieneu'].Vieneu
    monkeypatch.setattr(cls,'save',lambda self,a,p:sf.write(p,np.zeros(800),8000))
    result=benchmark(profile='eco',repeats=2)
    assert len(result['runs'])==2
    assert result['runs'][0]['loads']==1
    assert result['runs'][0]['audio_seconds']==pytest.approx(.1)
    assert r._profile=='balanced'
