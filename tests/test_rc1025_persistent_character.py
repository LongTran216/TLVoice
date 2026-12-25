import os
import sys
from threading import Event
from types import SimpleNamespace as C
import numpy as np
import pytest
from vnvoice import character_memory as cm


def cue(a,b,role='A'):
    return C(start_ms=a,end_ms=b,speaker=role)


def test_same_role_overlap_not_independent():
    cues=[cue(0,2000),cue(1500,3500),cue(4000,6000),cue(7000,9000)]
    assert cm.regions(cues,'A')==[(4100,5900),(7100,8900)]
    assert cm.regions(cues,'A',{0,2,3})==[(4100,5900),(7100,8900)]


def test_chronological_sampling():
    cues=[cue(6000,8000),cue(0,2000),cue(3000,5000)]
    assert cm.regions(cues,'A')==[(100,1900),(3100,4900),(6100,7900)]


@pytest.fixture
def fake_profile(monkeypatch,tmp_path):
    source=tmp_path/'source'; source.write_bytes(b'a')
    (tmp_path/'embedding.onnx').write_bytes(b'm')
    from vnvoice import sherpa_models,speaker_diarization,runtime_diagnostics
    calls=[]; pcm=[]
    class Stream:
        def accept_waveform(self,**kw): pass
        def input_finished(self): pass
    class Extractor:
        def __init__(self,*a): pass
        def create_stream(self): return Stream()
        def is_ready(self,s): return True
        def compute(self,s): calls.append(1); return [1.,0.]
    monkeypatch.setitem(sys.modules,'sherpa_onnx',C(SpeakerEmbeddingExtractor=Extractor,SpeakerEmbeddingExtractorConfig=lambda **kw:kw))
    monkeypatch.setitem(sys.modules,'soundfile',C(read=lambda *a,**kw:(np.full(32000,pcm.pop(0),dtype='float32'),16000)))
    monkeypatch.setattr(sherpa_models,'require_models',lambda:tmp_path)
    monkeypatch.setattr(speaker_diarization,'_run_guarded',lambda *a,**kw:None)
    monkeypatch.setattr(runtime_diagnostics,'require_executable',lambda x:x)
    cm._PROFILE_CACHE.clear()
    yield cm.extract_profile.__wrapped__,source,pcm,calls
    cm._PROFILE_CACHE.clear()


def test_duplicate_pcm_rejected(fake_profile):
    f,p,pcm,calls=fake_profile; pcm.extend([.1,.1])
    with pytest.raises(ValueError): f(p,[(0,2000),(3000,5000)])
    assert len(calls)==1 and not cm._PROFILE_CACHE


def test_duplicate_pcm_not_counted_when_third_unique(fake_profile):
    f,p,pcm,calls=fake_profile; pcm.extend([.1,.1,.2])
    assert len(f(p,[(0,2000),(3000,5000),(6000,8000)])[1])==2
    assert len(calls)==2


def test_repeated_span_rejected_before_inference(fake_profile):
    f,p,pcm,calls=fake_profile; pcm.extend([.1,.2])
    with pytest.raises(ValueError): f(p,[(0,2000),(0,2000)])
    assert not calls


def test_cache_hit_callback_source_mutation(fake_profile):
    f,p,pcm,calls=fake_profile; pcm.extend([.1,.2]); spans=[(0,2000),(3000,5000)]
    f(p,spans)
    def mutate(*_):
        stamp=p.stat(); p.write_bytes(b'b'); os.utime(p,ns=(stamp.st_atime_ns,stamp.st_mtime_ns))
    with pytest.raises(ValueError): f(p,spans,progress=mutate)
    assert len(calls)==2


def test_cache_hit_callback_cancel(fake_profile):
    f,p,pcm,calls=fake_profile; pcm.extend([.1,.2]); spans=[(0,2000),(3000,5000)]
    f(p,spans); cancel=Event()
    with pytest.raises(InterruptedError): f(p,spans,cancel=cancel,progress=lambda *_:cancel.set())
    assert len(calls)==2


def test_cache_hit_callback_model_mutation(fake_profile):
    f,p,pcm,calls=fake_profile; pcm.extend([.1,.2]); spans=[(0,2000),(3000,5000)]
    f(p,spans)
    with pytest.raises(ValueError): f(p,spans,progress=lambda *_:(p.parent/'embedding.onnx').write_bytes(b'changed'))
    assert len(calls)==2


def test_optimistic_save_conflict(tmp_path):
    p=tmp_path/'series.json'; samples=[[1,0],[1,.01]]
    cm.save(p,'A','old','m',samples); bank=cm.load(p)
    cm.save(p,'A','new','m',samples)
    with pytest.raises(ValueError): cm.save(p,'A','stale','m',samples,expected_bank=bank)
    assert cm.load(p)['A']['voice']=='new'


def test_generic_identity_refused(tmp_path):
    with pytest.raises(ValueError): cm.save(tmp_path/'x.json','Nam (ước lượng)','','m',[[1,0],[1,.01]])
    assert cm.match([[1,0],[1,.01]],{'Nam (ước lượng)':dict(model='m',voice='',vectors=[[1,0],[1,.01]])},'m') is None


def test_atomic_failure_preserves_library(tmp_path,monkeypatch):
    p=tmp_path/'series.json'; samples=[[1,0],[1,.01]]
    cm.save(p,'A','old','m',samples); before=p.read_bytes()
    def fail(*a,**kw): raise OSError('write failure')
    monkeypatch.setattr(os,'replace',fail)
    with pytest.raises(OSError): cm.save(p,'A','new','m',samples)
    assert p.read_bytes()==before
    assert not list(tmp_path.glob('*.tmp'))


def test_successful_confirmed_update(tmp_path):
    p=tmp_path/'series.json'; samples=[[1,0],[1,.01]]
    cm.save(p,'A','old','m',samples)
    cm.save(p,'A','new','m',samples,expected_bank=cm.load(p))
    assert cm.match(samples,cm.load(p),'m')[1:] == ('A','new')


def test_library_locked_by_other_writer(tmp_path):
    from vnvoice.production_runtime import ProjectLock
    p=tmp_path/'series.json'; samples=[[1,0],[1,.01]]
    cm.save(p,'A','old','m',samples)
    lock=ProjectLock(p.with_name(p.name+'.lock')); lock.acquire()
    try:
        with pytest.raises(RuntimeError): cm.save(p,'A','new','m',samples)
        assert cm.load(p)['A']['voice']=='old'
    finally: lock.release()
