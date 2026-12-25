from types import SimpleNamespace as S
from test_rc356_deep_recall import row, Model, wav
from vnvoice.recovery_content_audit import select_rows, report_conflicts
from vnvoice.deep_gap_recovery import recover_residual
import wave


def hypothesis(a,b,text,p):
    return row(a,b,text,[S(start=a,end=b,word=text,probability=p)])


def test_strong_exact_interval_preferred_but_review_retained():
    c=set()
    result=select_rows([hypothesis(1,1.5,'甲',.5),hypothesis(1,1.5,'乙',.96)],1000,1500,c)
    assert [(r.start_ms,r.end_ms,r.text) for r in result]==[(1000,1500,'乙')]
    assert report_conflicts(c)['review_required']
    assert report_conflicts(c)['examples'][0]['alternative_text']=='甲'


def test_no_replacement_with_missing_close_or_shifted_evidence():
    for first,second in [(row(1,1.5,'甲'),hypothesis(1,1.5,'乙',.99)),(hypothesis(1,1.5,'甲',.8),hypothesis(1,1.5,'乙',.99)),(hypothesis(1,1.5,'甲',.4),hypothesis(1.1,1.5,'乙',.99))]:
        assert select_rows([first,second],1000,1500)[0].text=='甲'


def test_integrated_confidence(tmp_path):
    m=Model([[hypothesis(.6,1.1,'甲',.5),hypothesis(.6,1.1,'乙',.96)]])
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        out=recover_residual(m,f,[(1000,1500)],[],'zh',{'beam_size':3,'patience':1})
    assert out[0].text=='乙'
    assert len(m.calls)==1
    assert out.deep_report['content_overlap_audit']['review_required']
