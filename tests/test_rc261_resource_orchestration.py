import sys
from types import SimpleNamespace
import numpy as np
import pytest
from vnvoice import voice_classifier as vc

@pytest.fixture
def fake_model(tmp_path, monkeypatch):
    path=tmp_path/'model.onnx'; path.write_bytes(b'model')
    monkeypatch.setattr(vc,'valid_model',lambda *a:True)
    calls=[]
    class Options:
        def add_session_config_entry(self,*a): pass
    class Session:
        def __init__(self,*a,**k): calls.append('load')
        def get_inputs(self): return [SimpleNamespace(name='audio')]
        def run(self,*a): calls.append('infer'); return [np.array([4.,0.])]
    monkeypatch.setitem(sys.modules,'onnxruntime',SimpleNamespace(SessionOptions=Options,InferenceSession=Session))
    return path,calls

def test_lazy_model_and_reuse(fake_model):
    path,calls=fake_model
    c=vc.Classifier(path=path)
    assert calls==[]
    c(np.ones(16000)); c(np.ones(16000))
    assert calls==['load','infer','infer']

def test_changed_model_before_load(fake_model):
    path,calls=fake_model
    c=vc.Classifier(path=path); path.write_bytes(b'changed')
    with pytest.raises(RuntimeError): c(np.ones(16000))
    assert calls==[]

def test_changed_model_after_load(fake_model):
    path,calls=fake_model
    c=vc.Classifier(path=path); c(np.ones(16000)); path.write_bytes(b'changed')
    with pytest.raises(RuntimeError): c(np.ones(16000))
    assert calls==['load','infer']

def test_shared_embedding_namespace(tmp_path, monkeypatch):
    import inspect
    from vnvoice import speaker_identity_verify, speaker_diarization, speaker_embedding_cache
    monkeypatch.setenv('VNVOICE_PORTABLE_ROOT', str(tmp_path))
    monkeypatch.delenv('VNVOICE_SPEAKER_CACHE', raising=False)
    assert speaker_embedding_cache.refinement_cache_root() == tmp_path/'data'/'speaker_cache'/'refinement'
    monkeypatch.setenv('VNVOICE_SPEAKER_CACHE',str(tmp_path/'custom'))
    assert speaker_embedding_cache.refinement_cache_root() == tmp_path/'custom'/'refinement'
    assert 'refinement_cache_root()' in inspect.getsource(speaker_identity_verify.verify_with_local_model)
    assert 'refinement_cache_root()' in inspect.getsource(speaker_diarization)


def test_stock_cache_hit_no_session(fake_model, tmp_path, monkeypatch):
    import shutil, subprocess
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg missing')
    path,calls=fake_model
    p=tmp_path/'audio.wav'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=200:duration=2',str(p)],check=True)
    monkeypatch.setattr(vc,'model_path',lambda variant=None:path)
    monkeypatch.setattr(vc,'SpeechGate',lambda:lambda x:[(0,len(x))])
    monkeypatch.setattr(vc,'_region_identity',lambda pcm,cancel: vc.hashlib.sha256(pcm.read_bytes()).hexdigest())
    vc._SHARED_REGIONS.clear()
    try:
        first=vc.analyze_cues(p,[(0,1000)])
        second=vc.analyze_cues(p,[(0,1000)])
        assert first==second and first.timing==second.timing
        assert calls==['load','infer']
    finally: vc._SHARED_REGIONS.clear()
