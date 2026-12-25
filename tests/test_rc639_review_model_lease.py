from contextlib import nullcontext
import threading
import pytest
from test_rc139_verification_cache import fake
from vnvoice import resource_runtime as rr, region_model_cache as lease, process_admission
from vnvoice.speech_verification import review_chunks

@pytest.fixture
def real_scope(fake,monkeypatch):
    lease.release()
    mem={'available':9*2**30,'total':16*2**30}
    monkeypatch.setattr(rr,'model_scope',rr._local_model_scope)
    monkeypatch.setattr(rr,'memory_snapshot',lambda:mem)
    monkeypatch.setattr(lease,'memory_snapshot',lambda:mem)
    monkeypatch.setattr(rr,'_profile','balanced')
    from vnvoice import production_runtime
    monkeypatch.setattr(production_runtime,'release_tts',lambda:None)
    yield fake,mem
    lease.release()

def test_consecutive_review_reuses_model(real_scope):
    (audio,_,counts),_=real_scope
    a=review_chunks(['Xin chào'],[audio]); b=review_chunks(['Xin chào'],[audio])
    assert not a['model_reused'] and b['model_reused']
    assert counts=={'load':1,'calls':2}
    with rr.model_scope(task='TTS'):
        assert not lease.status()['cached']
    review_chunks(['Xin chào'],[audio]); assert counts['load']==2

def test_low_ram_no_retention(real_scope):
    (audio,_,counts),mem=real_scope
    mem['available']=3*2**30
    review_chunks(['Xin chào'],[audio]); review_chunks(['Xin chào'],[audio])
    assert not lease.status()['cached'] and counts['load']==2

def test_cancel_clears_lease(real_scope):
    (audio,_,counts),_=real_scope
    stop=threading.Event()
    with pytest.raises(InterruptedError):
        review_chunks(['Xin chào'],[audio],cancel=stop,progress=lambda *a:stop.set())
    assert not lease.status()['cached']

def test_invalid_late_row_no_admission(fake):
    audio,_,counts=fake
    with pytest.raises(ValueError): review_chunks(['Xin chào','  '],[audio,audio])
    with pytest.raises(FileNotFoundError): review_chunks(['Xin chào']*2,[audio,audio.with_name('absent.wav')])
    assert counts=={'load':0,'calls':0}

def test_nested_review_not_retained(real_scope):
    (audio,_,counts),_=real_scope
    with rr.model_scope(task='outer'):
        review_chunks(['Xin chào'],[audio]); review_chunks(['Xin chào'],[audio])
        assert not lease.status()['cached']
    assert counts['load']==2

def test_reentrant_tts_blocked(real_scope):
    (audio,_,_),_=real_scope
    def progress(*a):
        with pytest.raises(RuntimeError,match='Whisper'):
            with rr.model_scope(task='TTS'): pass
    review_chunks(['Xin chào'],[audio],progress=progress)
