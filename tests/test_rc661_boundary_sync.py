from vnvoice.boundary_sync import boundary_summary, valid_boundary
from vnvoice.video_tools import Cue
from vnvoice.cue_alignment import TimingProposal
from vnvoice.vietnamese_alignment import AlignedWord
from vnvoice.subtitle_completion import completion_dashboard
from vnvoice.completion_checkpoint import save_timing, restore_timing
from vnvoice.acoustic_acceptance import timing_evidence
from vnvoice.subtitle_evidence_store import digest


def sample(near=()):
    return boundary_summary([(700,1000),(2000,2300),(4000,4500)],
        [Cue(1000,2000,'hello world')],[TimingProposal(0,700,2300)],
        {'near_rows':near},[AlignedWord('hello',700,1200),AlignedWord('world',1800,2150)])


def test_exact_word_coverage_not_silence():
    assert sample()==dict(full=1,partial=1,covered_ms=450,total=3,total_ms=1100)


def test_near_not_counted():
    assert sample([0])['covered_ms']==0


def test_dashboard_recommends_timing_only_with_matching_summary():
    status=dict(stage='recover',gaps=[(0,100),(200,300)],missing_ms=200)
    actions=[('recover','recover',''),('timing','timing','')]
    b=dict(full=1,partial=0,covered_ms=100,total=2,total_ms=200)
    def run(b): return completion_dashboard(status,{}, {}, {}, {}, {'boundary':b},actions)['recommended_action']
    assert run(b)=='timing'
    assert run(dict(b,total_ms=201))=='recover'
    assert run(dict(b,covered_ms=0,full=0))=='recover'


def test_persistence_and_invalid_summary(tmp_path):
    k=digest('a'); d=timing_evidence(k,[],{},0); d['boundary']=sample()
    assert save_timing(tmp_path,k,d) and restore_timing(tmp_path,k)==d
    assert not save_timing(tmp_path,k,dict(d,boundary=dict(sample(),covered_ms=99999)))
    assert not valid_boundary(dict(sample(),full=True))
