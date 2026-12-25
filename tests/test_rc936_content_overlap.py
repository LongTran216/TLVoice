from test_rc356_deep_recall import row,Model,wav
from vnvoice.recovery_content_audit import select_rows,report_conflicts
from vnvoice.deep_gap_recovery import recover_residual
import wave


def test_conflict_no_concat_or_clip():
    conflicts=set()
    out=select_rows([row(1,1.5,'甲'),row(1.1,1.4,'乙'),row(1.3,1.8,'丙'),row(1.8,2,'丁')],1000,2000,conflicts)
    assert [(c.start_ms,c.end_ms,c.text) for c in out]==[(1000,1500,'甲'),(1800,2000,'丁')]
    assert report_conflicts(conflicts)['count']==2


def test_duplicate_not_conflict():
    conflicts=set()
    assert len(select_rows([row(1,1.5,'甲'),row(1,1.5,'甲')],1000,2000,conflicts))==1
    assert not conflicts


def test_integrated_full_coverage_still_review(tmp_path):
    m=Model([[row(.6,1.1,'甲'),row(.7,1.0,'乙')]])
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        out=recover_residual(m,f,[(1000,1500)],[],'zh',{'beam_size':3,'patience':1})
    assert len(out)==1 and out[0].text=='甲'
    assert out.deep_report['final_uncovered_ms']==0
    assert out.deep_report['content_overlap_audit']['review_required']
