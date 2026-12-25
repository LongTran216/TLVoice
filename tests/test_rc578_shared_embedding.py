import json
import sys
from types import SimpleNamespace as S
import numpy as np
import soundfile as sf
import pytest
from vnvoice import sherpa_speaker, speaker_refinement, speaker_embedding_cache

@pytest.mark.parametrize('count,split,fail,expected', [(0,True,False,1),(0,False,False,1),(2,True,False,0),(0,True,True,1)])
def test_worker_reuses_primary(tmp_path, monkeypatch,count,split,fail,expected):
    for name in ('segmentation.onnx','embedding.onnx'):
        (tmp_path/name).write_bytes(b'mock')
    wav=tmp_path/'a.wav'; sf.write(wav,np.zeros(32000),16000)
    class Engine:
        sample_rate=16000
        def __init__(self,config): pass
        def process(self,audio):
            return S(sort_by_start_time=lambda:[S(start=0,end=.8,speaker=1),S(start=1,end=1.8,speaker=2)])
    factory=lambda **kw:S(**kw,validate=lambda:True)
    monkeypatch.setitem(sys.modules,'sherpa_onnx',S(OfflineSpeakerDiarization=Engine,**{k:factory for k in ('OfflineSpeakerDiarizationConfig','OfflineSpeakerSegmentationModelConfig','OfflineSpeakerSegmentationPyannoteModelConfig','SpeakerEmbeddingExtractorConfig','FastClusteringConfig')}))
    created=[]; used=[]; closed=[]
    class Cache:
        def __init__(self,*args): created.append(self)
        def close(self): closed.append(self)
    monkeypatch.setattr(speaker_embedding_cache,'EmbeddingCache',Cache)
    monkeypatch.setattr(speaker_refinement,'sample_regions',lambda *a:[1,2])
    def refine(turns,mono,sr,extract,**kw):
        used.append(extract); return turns,0
    def split_fn(turns,mono,sr,extract):
        used.append(extract)
        if fail: raise RuntimeError('test failure')
        return turns,0
    monkeypatch.setattr(speaker_refinement,'refine',refine)
    monkeypatch.setattr(speaker_refinement,'split_mixed_clusters',split_fn)
    monkeypatch.setenv('VNVOICE_EXPERIMENTAL_SPEAKER_SPLIT','1' if split else '0')
    request=dict(model_dir=str(tmp_path),wav=str(wav),output=str(tmp_path/'out.json'),num_speakers=count)
    if fail:
        with pytest.raises(RuntimeError,match='test failure'): sherpa_speaker.run(request)
    else:
        sherpa_speaker.run(request)
        assert len(json.loads((tmp_path/'out.json').read_text())['turns'])==2
    assert len(created)==expected
    assert closed==created
    assert all(x is created[0] for x in used)
    assert len(used)==(0 if count else 2 if split else 1)
