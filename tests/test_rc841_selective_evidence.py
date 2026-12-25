from types import SimpleNamespace as S
import pytest
from vnvoice.recognition_director import strong_row
from vnvoice.adaptive_asr import suspicious
from vnvoice.coverage_asr import audit_coverage
from test_rc121_coverage import Model
import wave

@pytest.fixture
def pcm(tmp_path):
    # Nonzero PCM: isolate word-evidence policy from exact-silence policy.
    p=tmp_path/"a.wav"
    with wave.open(str(p),"wb") as f:
        f.setparams((1,2,16000,0,"NONE","")); f.writeframes(b"\x01\x00"*48000)
    return p


def row():
    return S(start=0.,end=3.,text='ab',avg_logprob=-.1,no_speech_prob=.05,compression_ratio=1.,words=[S(start=.1,end=1.,word='a',probability=.95),S(start=1.,end=2.9,word='b',probability=.95)])

@pytest.mark.parametrize('kind',['overlap','outside','text','malformed','bool_probability'])
def test_no_false_confident_deferral(kind,pcm):
    r=row()
    if kind=='overlap': r.words[1].start=.8
    if kind=='outside': r.words[1].end=3.1
    if kind=='text': r.words[1].word='c'
    if kind=='malformed': r.words=17
    if kind=='bool_probability': r.words[1].probability=True
    assert not strong_row(r)
    m=Model(['','','',''])
    out,rep=audit_coverage(m,pcm,pcm,[r],'zh',3,{'beam_size':3},contextual=True,selective=True,adaptive=True)
    assert not rep['deferred_confident'] and rep['completeness_checked']==1 and m.calls>=2
    assert out==[r]

def test_good_evidence_still_deferred(pcm):
    r=row(); assert strong_row(r) and not suspicious(r)
    m=Model([])
    _,rep=audit_coverage(m,pcm,pcm,[r],'zh',3,{'beam_size':3},contextual=True,selective=True,adaptive=True)
    assert m.calls==0 and len(rep['deferred_confident'])==1
