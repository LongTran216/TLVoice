import json
import numpy as np
import pytest
from vnvoice import speaker_embedding_cache as ec
from vnvoice.speaker_refinement import refine

@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setattr(ec, 'version', lambda _: 'test-engine')
    monkeypatch.delenv('VNVOICE_DISABLE_SPEAKER_CACHE', raising=False)
    model=tmp_path/'model.onnx'; model.write_bytes(b'model')
    calls=[]
    def factory(path):
        calls.append('load')
        def run(x):
            calls.append('infer'); return np.array([.125,.75],dtype=np.float32)
        return run
    def cache(threads=1): return ec.EmbeddingCache(tmp_path/'cache',model,16000,threads,factory)
    return cache, model, calls

def test_exact_reuse_without_loading_model(setup):
    cache,_,calls=setup; x=np.ones(24000,dtype=np.float32)*.1
    a=cache(); expected=a(x); a.close()
    b=cache(); assert np.array_equal(b(x),expected); b.close()
    assert calls==['load','infer'] and b.hits==1

def test_changed_model_waveform_and_threads(setup):
    cache,model,calls=setup; x=np.ones(24000,dtype=np.float32)*.1
    a=cache(); a(x); a(x*2); a.close()
    b=cache(2); b(x); b.close()
    model.write_bytes(b'new model'); c=cache(); c(x); c.close()
    assert calls.count('infer')==4

def test_corrupt_cache_recomputed(setup):
    cache,model,calls=setup; x=np.ones(24000,dtype=np.float32)*.1
    a=cache(); a(x); a.close()
    p=next(model.parent.glob('cache/*/evidence.json')); p.write_text(json.dumps({'vector':[1,2],'checksum':'wrong'}))
    b=cache(); b(x); b.close(); assert calls.count('infer')==2

def test_disabled_cache(setup,monkeypatch):
    cache,_,calls=setup; monkeypatch.setenv('VNVOICE_DISABLE_SPEAKER_CACHE','1')
    a=cache(); a(np.ones(24000)); a.close(); assert a.active is None and a.hits==0

def test_refine_identical(setup):
    cache,_,calls=setup; x=np.linspace(.08,.18,160000,dtype=np.float32)
    turns=[[i*2200,i*2200+2000,label,None] for i,label in enumerate('ABAB')]
    expected=refine(turns,x,16000,lambda _:np.array([.125,.75],dtype=np.float32))
    a=cache(); assert refine(turns,x,16000,a)==expected; a.close()
    b=cache(); assert refine(turns,x,16000,b)==expected; b.close()
    assert calls.count('infer')==4 and b.hits==4

def test_changed_during_session(setup):
    cache,model,_=setup; a=cache(); model.write_bytes(b'changed')
    with pytest.raises(RuntimeError): a(np.ones(24000))
