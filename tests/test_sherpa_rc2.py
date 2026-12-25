import sys
from types import SimpleNamespace as S
import json
import numpy as np
import soundfile as sf
import pytest
from vnvoice.sherpa_speaker import run

def test_local_model_required(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules,'sherpa_onnx',S())
    with pytest.raises(RuntimeError,match='Thiếu model'):
        run({'model_dir':str(tmp_path)})

def test_full_audio_adapter(tmp_path, monkeypatch):
    for name in ('segmentation.onnx','embedding.onnx'):
        (tmp_path/name).write_bytes(b'mock')
    wav=tmp_path/'audio.wav'; sf.write(wav,np.zeros(16000),16000)
    class Engine:
        sample_rate=16000
        def __init__(self,config): pass
        def process(self,audio):
            assert len(audio)==16000
            return S(sort_by_start_time=lambda:[S(start=.5,end=2,speaker=8),S(start=0,end=.4,speaker=3)])
    factory=lambda **kw:S(**kw,validate=lambda:True)
    monkeypatch.setitem(sys.modules,'sherpa_onnx',S(OfflineSpeakerDiarization=Engine,**{k:factory for k in ('OfflineSpeakerDiarizationConfig','OfflineSpeakerSegmentationModelConfig','OfflineSpeakerSegmentationPyannoteModelConfig','SpeakerEmbeddingExtractorConfig','FastClusteringConfig')}))
    out=tmp_path/'out.json'
    run({'model_dir':str(tmp_path),'wav':str(wav),'output':str(out)})
    assert json.loads(out.read_text(encoding="utf-8"))['turns']==[[0,400,'Speaker 1',None],[500,1000,'Speaker 2',None]]

@pytest.mark.parametrize('count', [13, 25])
def test_auto_many_speakers_preserves_groups(tmp_path, monkeypatch, count):
    for name in ('segmentation.onnx','embedding.onnx'):
        (tmp_path/name).write_bytes(b'mock')
    wav=tmp_path/'audio.wav'; sf.write(wav,np.zeros(16000*count),16000)
    calls=[]
    class Engine:
        sample_rate=16000
        def __init__(self,config): calls.append(config.clustering.num_clusters)
        def process(self,audio):
            return S(sort_by_start_time=lambda:[S(start=i,end=i+.8,speaker=i) for i in range(count)])
    factory=lambda **kw:S(**kw,validate=lambda:True)
    monkeypatch.setitem(sys.modules,'sherpa_onnx',S(OfflineSpeakerDiarization=Engine,**{k:factory for k in ('OfflineSpeakerDiarizationConfig','OfflineSpeakerSegmentationModelConfig','OfflineSpeakerSegmentationPyannoteModelConfig','SpeakerEmbeddingExtractorConfig','FastClusteringConfig')}))
    out=tmp_path/'out.json'; progress=tmp_path/'progress.json'
    run({'model_dir':str(tmp_path),'wav':str(wav),'output':str(out),'progress':str(progress)})
    turns=json.loads(out.read_text(encoding="utf-8"))['turns']
    assert len({t[2] for t in turns}) == count
    assert calls == [-1]
    assert 'Cần kiểm tra' in json.loads(progress.read_text(encoding="utf-8"))['stage']
