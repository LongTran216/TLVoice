import sys
from types import SimpleNamespace
from pathlib import Path
import numpy as np
from vnvoice import character_memory as cm

def test_cache(monkeypatch,tmp_path):
    source=tmp_path/'audio'; source.write_bytes(b'a'); model=tmp_path/'embedding.onnx'; model.write_bytes(b'm')
    calls=[]
    class Stream:
        def accept_waveform(self,**kw): pass
        def input_finished(self): pass
    class Extractor:
        def __init__(self,*a): calls.append(1)
        def create_stream(self): return Stream()
        def is_ready(self,s): return True
        def compute(self,s): return [1.,0.]
    monkeypatch.setitem(sys.modules,'sherpa_onnx',SimpleNamespace(SpeakerEmbeddingExtractor=Extractor,SpeakerEmbeddingExtractorConfig=lambda **kw:kw))
    reads=[]
    def read(*a,**kw):
        reads.append(1)
        return np.full(32000,.1 if len(reads)%2 else .2),16000
    monkeypatch.setitem(sys.modules,'soundfile',SimpleNamespace(read=read))
    from vnvoice import sherpa_models,speaker_diarization,runtime_diagnostics
    monkeypatch.setattr(sherpa_models,'require_models',lambda:tmp_path)
    monkeypatch.setattr(speaker_diarization,'_run_guarded',lambda *a,**kw:None)
    monkeypatch.setattr(runtime_diagnostics,'require_executable',lambda x:x)
    f=cm.extract_profile.__wrapped__; spans=[(0,2000),(3000,5000)]
    cm._PROFILE_CACHE.clear()
    try:
        first=f(source,spans); first[1][0][0]=0
        assert f(source,spans)[1][0][0]==1 and len(calls)==1
        model.write_bytes(b'changed'); f(source,spans); assert len(calls)==2
        source.write_bytes(b'changed'); f(source,spans); assert len(calls)==3
    finally: cm._PROFILE_CACHE.clear()
