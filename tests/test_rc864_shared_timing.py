from types import SimpleNamespace as S
from test_rc556_partial_coverage import Engine
from test_rc149_pipeline_recovery import make_pcm, run
from test_rc121_coverage import row
from vnvoice.asr_recovery import _timing_agreement
import pytest

def words(split):
    r=row(0,2,'甲乙')
    r.words=[S(start=0,end=split,word='甲',probability=.9),S(start=split,end=2,word='乙',probability=.9)]
    return r

@pytest.mark.parametrize('adaptive',[False,True])
def test_word_conflict_rejected(tmp_path,adaptive):
    m=Engine([[words(.4)],[words(1.4)]])
    out,r=run(m,make_pcm(tmp_path),[],[(16000,48000)],adaptive_gaps=adaptive)
    assert not out and r['internal_timing_conflicts']==1 and m.calls==2

@pytest.mark.parametrize('adaptive',[False,True])
def test_word_consensus_retained(tmp_path,adaptive):
    m=Engine([[words(.4)],[words(.5)]])
    out,r=run(m,make_pcm(tmp_path),[],[(16000,48000)],adaptive_gaps=adaptive)
    assert len(out)==1 and m.calls==2

def test_different_content_not_comparable():
    assert not _timing_agreement([row(0,1,'甲')],[row(0,1,'乙')])

def test_malformed_word_evidence_does_not_crash():
    bad=words(.4); bad.words[1].start=.2
    assert not _timing_agreement([bad],[words(.4)])
