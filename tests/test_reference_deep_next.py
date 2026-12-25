from types import SimpleNamespace
import numpy as np
import pytest
from vnvoice.voice_reference_quality import inspect_reference_deep

@pytest.fixture
def sample(tmp_path):
    import soundfile as sf
    p=tmp_path/'voice.wav'; sf.write(p,.2*np.sin(np.arange(64000)*.13),16000); return p

def test_deep_reference(sample,monkeypatch):
    from vnvoice import subtitle_ai, model_manager, speaker_diarization
    from vnvoice.video_tools import Cue
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a: {'ready':True})
    monkeypatch.setattr(subtitle_ai,'transcribe_video',lambda *a,**kw:[Cue(0,1000,'你好')])
    monkeypatch.setattr(speaker_diarization,'diarize_video',lambda *a,**kw:[SimpleNamespace(start_ms=0,end_ms=1000,speaker='A'),SimpleNamespace(start_ms=1000,end_ms=1500,speaker='B'),SimpleNamespace(start_ms=2000,end_ms=2100,speaker='C')])
    r=inspect_reference_deep(sample,transcript='你好',check_speakers=True)
    assert r['transcript_cer']==0 and r['speaker_candidates']==2 and r['warnings']

def test_missing_model(sample,monkeypatch):
    from vnvoice import model_manager
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':False})
    with pytest.raises(RuntimeError,match='Whisper'): inspect_reference_deep(sample,transcript='你好')

def test_cancel(sample):
    import threading
    e=threading.Event(); e.set()
    with pytest.raises(InterruptedError): inspect_reference_deep(sample,cancel=e)

def test_overlap_not_double_counted(sample,monkeypatch):
    from vnvoice import speaker_diarization
    monkeypatch.setattr(speaker_diarization,'diarize_video',lambda *a,**kw:[SimpleNamespace(start_ms=0,end_ms=300,speaker='A')]*3)
    assert inspect_reference_deep(sample,check_speakers=True)['speaker_candidates']==0
