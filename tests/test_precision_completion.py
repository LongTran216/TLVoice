from types import SimpleNamespace
import numpy as np
import pytest
from vnvoice.chinese_asr import inspect_asr, decode_wav
from vnvoice.speech_verification import compare_transcript
from vnvoice.video_tools import Cue

def test_local_model_inventory(tmp_path):
    info=inspect_asr('paraformer-zh',tmp_path)
    assert not info['ready']
    from pathlib import Path
    root=Path(info['path']);root.mkdir(parents=True)
    for name in info['missing']: (root/name).write_bytes(b'x')
    assert inspect_asr('paraformer-zh',tmp_path)['ready']

def test_sherpa_vad_offsets(tmp_path):
    import soundfile as sf
    path=tmp_path/'speech.wav';sf.write(path,np.zeros(16000*31,dtype=np.float32),16000)
    class Recognizer:
        def create_stream(self): return SimpleNamespace(accept_waveform=lambda *a:None,result=SimpleNamespace(text='你好'))
        def decode_stream(self,s): pass
    result=decode_wav(path,Recognizer(),lambda x:[(1600,3200)])
    assert [(c.start_ms,c.end_ms,c.text) for c in result]==[(100,200,'你好'),(30100,30200,'你好')]

def test_transcript_review():
    assert not compare_transcript('Xin chào!','xin chào')['review']
    assert compare_transcript('Xin chào','')['review']
    assert compare_transcript('Xin chào','Tạm biệt')['review']


def test_sherpa_route_language(tmp_path):
    from vnvoice.chinese_asr import transcribe_local
    with pytest.raises(ValueError): transcribe_local(tmp_path/'a.wav','paraformer-zh','vi')
