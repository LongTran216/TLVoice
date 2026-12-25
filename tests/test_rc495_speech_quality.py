import numpy as np
import pytest
from vnvoice.speaker_speech_quality import speech_quality, LazySpeechGate
from vnvoice.speaker_acoustic_fusion import propose
from test_rc482_acoustic_fusion import fixture
from test_rc489_replacement import setup


def test_union_not_double_counted():
    q=speech_quality(np.zeros(16000),lambda _: [(1000,5000),(3000,7000)])
    assert q['speech_ms']==375 and q['speech_spans']==1 and q['usable']

@pytest.mark.parametrize('spans',[[],[(0,4799)],[(0,4800)]])
def test_insufficient_coverage(spans):
    assert not speech_quality(np.zeros(48000),lambda _:spans)['usable']

@pytest.mark.parametrize('spans',[[(-1,6000)],[(0,16001)],[(3,2)],[(0.5,6000)]])
def test_invalid_evidence(spans):
    with pytest.raises(ValueError):speech_quality(np.zeros(16000),lambda _:spans)


def test_vad_rejects_target_before_embedding():
    f=fixture()
    out=propose(*f,speech_gate=lambda x: [] if x[0]>.09 else [(0,len(x))])
    assert out['calls']==4 and out['speech_quality_checks']==5
    assert out['results'][0]['identity'] is None
    assert out['speech_quality'][5]['reason']=='insufficient_vad_speech'


def test_vad_pass_preserves_embedding_input():
    f=fixture();out=propose(*f,speech_gate=lambda x:[(0,len(x))])
    assert out['results'][0]['identity']=='A' and out['calls']==5


def test_pcm_rejection_precedes_vad():
    f=fixture()
    def unexpected(x):raise AssertionError('VAD called on invalid PCM')
    out=propose(*f[:3],lambda a,b:np.zeros((b-a)*16),f[4],speech_gate=unexpected)
    assert out['calls']==0 and out['speech_quality_checks']==0


def test_replacements_use_speech_evidence():
    f,read=setup()
    out=propose(*f[:3],read,f[4],speech_gate=lambda x: [] if .13<x[0]<.15 else [(0,len(x))])
    assert {v['row'] for v in out['replacement_candidates']['A']}=={8,9}
    assert out['calls']==3


def test_lazy_gate(monkeypatch):
    import vnvoice.voice_classifier as module
    calls=[]
    def factory():
        calls.append('init');return lambda x:[(0,len(x))]
    monkeypatch.setattr(module,'SpeechGate',factory)
    gate=LazySpeechGate();assert calls==[]
    gate(np.zeros(16000));gate(np.zeros(16000));assert calls==['init']


def test_exhausted_budget_skips_target_vad():
    f=fixture();out=propose(*f,budget=4,speech_gate=lambda x:[(0,len(x))])
    assert out['calls']==4 and out['speech_quality_checks']==4
    assert 5 not in out['speech_quality']
