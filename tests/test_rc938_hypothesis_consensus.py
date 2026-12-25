from test_rc937_confidence_conflict import hypothesis
from vnvoice.recovery_content_audit import select_rows, report_conflicts
from test_rc356_deep_recall import Model, wav
from vnvoice.deep_gap_recovery import recover_residual
import wave


def test_duplicate_strong_support_not_multiple_votes():
    a=hypothesis(1,1.5,'甲',.5); b=hypothesis(1,1.5,'乙',.96)
    c=set(); assert select_rows([a,b,b,b],1000,1500,c)[0].text=='乙'
    assert report_conflicts(c)['count']==1


def test_competing_strong_alternatives_abstain():
    a=hypothesis(1,1.5,'甲',.5); b=hypothesis(1,1.5,'乙',.96); c=hypothesis(1,1.5,'丙',.98)
    for rows in ([a,b,c],[a,c,b],[a,b,b,c]):
        conflicts=set(); assert select_rows(rows,1000,1500,conflicts)[0].text=='甲'
        assert len(conflicts)==2


def test_duplicate_updates_baseline_confidence():
    a=hypothesis(1,1.5,'甲',.5); b=hypothesis(1,1.5,'乙',.96); a2=hypothesis(1,1.5,'甲',.95)
    assert select_rows([a,b,a2],1000,1500)[0].text=='甲'


def test_integrated_ambiguous_conflict(tmp_path):
    m=Model([[hypothesis(.6,1.1,'甲',.5),hypothesis(.6,1.1,'乙',.96),hypothesis(.6,1.1,'丙',.98)]])
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        out=recover_residual(m,f,[(1000,1500)],[],'zh',{'beam_size':3,'patience':1})
    assert out[0].text=='甲' and len(m.calls)==1
    assert out.deep_report['content_overlap_audit']['count']==2
