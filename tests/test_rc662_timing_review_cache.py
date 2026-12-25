from vnvoice.timing_review_cache import save_review, restore_review
from vnvoice.cue_alignment import TimingProposal
from vnvoice.video_tools import Cue
from vnvoice.acoustic_acceptance import timing_evidence
from vnvoice.subtitle_evidence_store import digest


def example():
    cues=[Cue(100,900,'hello'),Cue(1100,2000,'world')]
    p=[TimingProposal(0,50,950)]
    key=digest('snapshot')
    metrics=dict(unchanged=1,no_evidence=0,ambiguous=0,conflict=0,protected=0,exact=1,near=0,near_rows=[],guided_rows=[],boundary_rows=[])
    return key,cues,p,metrics,timing_evidence(key,p,metrics,0.1)


def test_roundtrip(tmp_path):
    k,c,p,m,s=example()
    assert save_review(tmp_path,k,c,set(),2000,p,m,s)
    assert restore_review(tmp_path,k,c,set(),2000)==(p,m,s)
    assert restore_review(tmp_path,digest('different'),c,set(),2000) is None


def test_protected_and_duration(tmp_path):
    k,c,p,m,s=example()
    assert save_review(tmp_path,k,c,set(),2000,p,m,s)
    assert restore_review(tmp_path,k,c,{0},2000) is None
    assert restore_review(tmp_path,k,c,set(),800) is None


def test_overlap_and_bad_metrics(tmp_path):
    k,c,p,m,s=example()
    assert not save_review(tmp_path,k,c,set(),2000,[TimingProposal(0,50,1200)],m,s)
    assert not save_review(tmp_path,k,c,set(),2000,p,dict(m,near_rows=[99]),s)


def test_corruption(tmp_path):
    k,c,p,m,s=example()
    assert save_review(tmp_path,k,c,set(),2000,p,m,s)
    next(tmp_path.rglob('*.json')).write_text('bad')
    assert restore_review(tmp_path,k,c,set(),2000) is None
