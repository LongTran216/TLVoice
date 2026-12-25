import sys
from types import SimpleNamespace
from contextlib import nullcontext
from pathlib import Path
import pytest
from vnvoice.speech_verification import review_chunks

@pytest.fixture
def fake(tmp_path,monkeypatch):
    import vnvoice.model_manager as mm, vnvoice.resource_runtime as rr, importlib.metadata as md
    model=tmp_path/'model'; model.mkdir(); (model/'model.bin').write_bytes(b'model')
    audio=tmp_path/'voice.wav'; audio.write_bytes(b'audio')
    counts={'load':0,'calls':0}
    class Model:
        def __init__(self,*a,**kw): counts['load']+=1
        def transcribe(self,*a,**kw):
            counts['calls']+=1
            return iter([SimpleNamespace(text='Xin chào')]),None
    monkeypatch.setattr(mm,'inspect_model',lambda n:dict(ready=True,path=str(model),name=n))
    monkeypatch.setattr(rr,'model_scope',lambda **kw:nullcontext())
    monkeypatch.setattr(rr,'cpu_budget',lambda n:n)
    monkeypatch.setattr(md,'version',lambda n:'1')
    monkeypatch.setitem(sys.modules,'faster_whisper',SimpleNamespace(WhisperModel=Model))
    return audio,model,counts

def test_cache_rechecks_text_and_avoids_model(tmp_path,fake):
    audio,model,c=fake
    a=review_chunks(['Xin chào'],[audio],checkpoint_dir=tmp_path)
    b=review_chunks(['Tạm biệt'],[audio],checkpoint_dir=tmp_path)
    assert not a['chunks'][0]['review'] and b['chunks'][0]['review']
    assert b['cache_hits']==1 and c=={'load':1,'calls':1}

def test_invalidations(tmp_path,fake):
    audio,model,c=fake
    def run(): return review_chunks(['Xin chào'],[audio],checkpoint_dir=tmp_path)
    run(); audio.write_bytes(b'new'); run(); (model/'model.bin').write_bytes(b'new model'); run()
    assert c['calls']==3
    for p in (tmp_path/'tts_verification').glob('*.json'): p.write_text('{}')
    run(); assert c['calls']==4

def test_disabled_cache_and_cancel(tmp_path,fake):
    import threading
    audio,model,c=fake
    review_chunks(['Xin chào'],[audio]); review_chunks(['Xin chào'],[audio]); assert c['calls']==2
    stop=threading.Event(); stop.set()
    with pytest.raises(InterruptedError): review_chunks(['Xin chào'],[audio],cancel=stop,checkpoint_dir=tmp_path)
    assert c['calls']==2

def test_batch_fingerprint():
    from vnvoice.autonomous import Production
    from vnvoice.batch_production import config_signature
    from dataclasses import replace
    a=Production('a','b'); assert config_signature(a)!=config_signature(replace(a,dub_quality_check=True))
    assert Production(**{'source':'a','workspace':'b'}).dub_quality_check is False
