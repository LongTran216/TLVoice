from threading import Event
from contextlib import contextmanager
import numpy as np
import pytest
from vnvoice.voice_classifier import call_speech_gate, SpeechGate
from vnvoice.speaker_speech_quality import LazySpeechGate


def test_stock_gate_forwards_token(monkeypatch):
    from vnvoice import speech_evidence
    token = Event(); gate = SpeechGate.__new__(SpeechGate)
    gate.detect = object(); gate.options = object()
    def detect(*args, **kw):
        assert kw['cancel'] is token
        return [(0, 2)]
    monkeypatch.setattr(speech_evidence, 'detect_spans', detect)
    assert call_speech_gate(gate, np.zeros(2), token) == [(0, 2)]


def test_custom_gate_cancel_after_result():
    token = Event()
    def gate(x):
        token.set(); return [(0, 2)]
    with pytest.raises(InterruptedError): call_speech_gate(gate, np.zeros(2), token)


def test_lazy_gate_skips_initialization_when_cancelled(monkeypatch):
    from vnvoice import voice_classifier
    token = Event(); token.set()
    monkeypatch.setattr(voice_classifier, 'SpeechGate', lambda: pytest.fail('unexpected load'))
    with pytest.raises(InterruptedError): LazySpeechGate(token)(np.zeros(2))


def test_acoustic_review_admission_before_model_access(tmp_path, monkeypatch):
    from vnvoice import speaker_acoustic_workspace, resource_runtime, sherpa_models
    from vnvoice.media_integrity import source_signature
    source=tmp_path/'source'; source.write_bytes(b'a')
    token=Event(); calls=[]
    @contextmanager
    def scope(**kw):
        assert kw['cancel'] is token and kw['release_tts']
        calls.append('enter')
        try: yield
        finally: calls.append('exit')
    def root():
        assert calls==['enter']; return tmp_path
    monkeypatch.setattr(resource_runtime,'model_scope',scope)
    monkeypatch.setattr(sherpa_models,'model_root',root)
    with pytest.raises(FileNotFoundError):
        speaker_acoustic_workspace.review_project_audio(source,source_signature(source),{}, {'suggestions':[1]},[],cancel=token)
    assert calls==['enter','exit']


def test_no_target_no_admission(tmp_path,monkeypatch):
    from vnvoice import speaker_acoustic_workspace, resource_runtime
    from vnvoice.media_integrity import source_signature
    source=tmp_path/'source';source.write_bytes(b'a')
    monkeypatch.setattr(resource_runtime,'model_scope',lambda **kw:pytest.fail('unexpected admission'))
    assert speaker_acoustic_workspace.review_project_audio(source,source_signature(source),{}, {},[])['calls']==0
