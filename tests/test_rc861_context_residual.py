from types import SimpleNamespace as S
from test_rc859_recovery_overlap import pcm, row, Model
from vnvoice.asr_recovery import recover_gaps
import pytest

@pytest.mark.parametrize('crossing',[False,True])
def test_short_residual_context_projection(pcm,crossing):
    def result(n):
        if n==48000: return [row(0,3)]
        assert n==12000
        a=.20 if crossing else .25
        return [S(**(vars(row(0,.75))|{'text':'cũ mới','words':[S(start=0,end=a,word='cũ',probability=.9),S(start=a,end=.75,word=' mới',probability=.9)]}))]
    m=Model(result)
    out=recover_gaps(m,pcm,[],'vi',10,{'beam_size':4},gate=lambda x:[(0,48000),(16000,56000)],fraction=2)
    if crossing:
        assert len(out)==1 and m.calls==3
    else:
        assert len(out)==2 and m.calls==4
        assert out[1].text=='mới' and out[1].start==pytest.approx(3) and out[1].end==pytest.approx(3.5)

def test_context_budget_falls_back_to_exact_residual(pcm):
    m=Model(lambda n:[row(0,n/16000)])
    out=recover_gaps(m,pcm,[],'vi',10,{'beam_size':4},gate=lambda x:[(0,48000),(16000,56000)],fraction=.7)
    assert m.lengths==[48000,48000,8000,8000]
    assert len(out)==2

def test_no_word_evidence_cannot_project_crossing_segment(pcm):
    m=Model(lambda n:[row(0,n/16000)])
    out=recover_gaps(m,pcm,[],'vi',10,{'beam_size':4},gate=lambda x:[(0,48000),(16000,56000)],fraction=2)
    assert m.lengths==[48000,48000,12000] and len(out)==1
