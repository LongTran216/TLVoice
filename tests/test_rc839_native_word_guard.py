from types import SimpleNamespace as S
import pytest
from vnvoice.precision_asr import word_bounds, split_word_segments
from vnvoice.semantic_speech import reconstruct
from vnvoice.subtitle_ai import clean_transcription_segments


def row(**kw):
    w=S(start=.4,end=.8,word='Xin!',probability=.9)
    v=S(start=1.4,end=1.8,word=' chào',probability=.8)
    w.__dict__.update(kw)
    return S(start=0.,end=2.,text='Xin! chào',words=[w,v])

@pytest.mark.parametrize('bad',[{'probability':float('nan')},{'probability':1.1},{'probability':-1},{'start':False},{'word':' '},{'end':None}])
def test_bad_evidence_preserves_segment(bad):
    r=row(**bad)
    assert word_bounds(r)==(0.,2.)
    assert list(split_word_segments([r]))==[r]
    assert reconstruct([r])[0]==[r]
    c=clean_transcription_segments([r])[0]
    assert (c.start_ms,c.end_ms,c.text)==(0,2000,r.text)


def test_valid_words_still_split():
    r=row()
    assert word_bounds(r)==(.4,1.8)
    assert len(list(split_word_segments([r])))==2
    assert len(reconstruct([r])[0])==2


def test_unlabelled_and_malformed_container():
    for words in [[S(start=.4,end=1.8)],42]:
        r=row(); r.words=words
        assert word_bounds(r)==(0.,2.)
        assert list(split_word_segments([r]))==[r]
        assert reconstruct([r])[0]==[r]
