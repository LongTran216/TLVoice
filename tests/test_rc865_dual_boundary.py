from types import SimpleNamespace as S
import unicodedata
import pytest
from vnvoice.asr_recovery import _timing_agreement, _norm

def row(a,b,text,wa=None,wb=None):
    return S(start=a,end=b,text=text,words=None if wa is None else [S(start=wa,end=wb,word=text,probability=.9)])

def test_segment_conflict_hidden_by_word_agreement():
    a=[row(0,1.1,'xin',.2,.8),row(1.1,3,'chào',1.8,2.8)]
    b=[row(0,1.7,'xin',.2,.8),row(1.7,3,'chào',1.8,2.8)]
    assert not _timing_agreement(a,b)

def test_word_conflict_hidden_by_segment_agreement():
    assert not _timing_agreement([row(0,3,'xin',.1,1)],[row(0,3,'xin',.7,1)])

def test_canonical_vietnamese():
    t='Tiếng Việt'
    assert _norm(t)==_norm(unicodedata.normalize('NFD',t))
    assert _timing_agreement([row(0,1,t)],[row(0,1,unicodedata.normalize('NFD',t))])

@pytest.mark.parametrize('a',[[row(0,2,'xin'),row(1,3,'chào')],[row(-1,1,'xin')],[row(0,1,'!!!')],[row(0,1,None)]])
def test_invalid_groups(a):
    assert not _timing_agreement(a,a)
