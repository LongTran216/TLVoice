from types import SimpleNamespace as S
import pytest
from test_rc859_recovery_overlap import pcm, row, Model
from vnvoice.asr_recovery import recover_gaps

@pytest.mark.parametrize('side',['left','right'])
def test_initial_speech_island_retains_context(pcm,side):
    old=row(0,1) if side=='left' else row(.5,1.5)
    def result(n):
        assert n==12000
        words=[S(start=0,end=.25,word='cũ',probability=.9),S(start=.25,end=.75,word=' mới',probability=.9)] if side=='left' else [S(start=0,end=.5,word='mới',probability=.9),S(start=.5,end=.75,word=' cũ',probability=.9)]
        return [S(**(vars(row(0,.75))|{'text':''.join(w.word for w in words),'words':words}))]
    m=Model(result)
    out=recover_gaps(m,pcm,[old],'vi',10,{'beam_size':4},speech_spans=[(0,24000)],fraction=2)
    assert len(out)==2 and m.calls==2
    new=next(s for s in out if s is not old)
    assert new.text=='mới'
    assert new.start==pytest.approx(1 if side=='left' else 0)
    assert new.end==pytest.approx(1.5 if side=='left' else .5)

def test_covered_island_no_asr(pcm):
    m=Model(lambda n:pytest.fail('covered island'))
    old=row(0,2)
    assert recover_gaps(m,pcm,[old],'vi',10,{'beam_size':4},speech_spans=[(0,32000)])==[old]

def test_short_below_minimum_no_asr(pcm):
    m=Model(lambda n:pytest.fail('below minimum'))
    old=row(0,1)
    assert recover_gaps(m,pcm,[old],'vi',10,{'beam_size':4},speech_spans=[(0,17500)])==[old]
