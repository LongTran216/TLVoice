from types import SimpleNamespace as S
import wave
from test_rc937_confidence_conflict import hypothesis
from test_rc356_deep_recall import row, Model, wav
from vnvoice.recovery_content_audit import select_rows, report_conflicts, content_identity
from vnvoice.deep_gap_recovery import recover_residual


def test_semantic_identity_preserves_word_boundaries_punctuation_and_case():
    for a,b in [('now here','nowhere'),('1.5','15'),('US','us'),('Không, đi','Không đi')]:
        conflicts=set()
        assert content_identity(a)!=content_identity(b)
        assert select_rows([hypothesis(1,1.5,a,.5),hypothesis(1,1.5,b,.96)],1000,1500,conflicts)[0].text==b
        assert report_conflicts(conflicts)['count']==1


def test_unicode_and_spacing_copies_not_independent():
    assert content_identity('  ca\u0301   voi ') == content_identity('cá voi')
    conflicts=set()
    out=select_rows([row(1,1.5,'cá voi'),row(1,1.5,'ca\u0301  voi')],1000,1500,conflicts)
    assert len(out)==1 and not conflicts


def test_display_time_order_uses_valid_word_bounds():
    late=row(1,2,'late',[S(start=1.6,end=1.9,word='late',probability=.95)])
    early=hypothesis(1.2,1.5,'early',.95)
    assert [(r.start_ms,r.end_ms,r.text) for r in select_rows([late,early],1000,2000)]==[(1200,1500,'early'),(1600,1900,'late')]


def test_invalid_word_evidence_does_not_narrow_interval():
    outside=row(1,1.5,'word',[S(start=.9,end=1.4,word='word',probability=.99)])
    out=select_rows([outside],800,1600)
    assert [(r.start_ms,r.end_ms) for r in out]==[(1000,1500)]


def test_integrated_punctuation_conflict(tmp_path):
    m=Model([[hypothesis(.6,1.1,'1.5',.5),hypothesis(.6,1.1,'15',.96)]])
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        out=recover_residual(m,f,[(1000,1500)],[],'zh',{'beam_size':3,'patience':1})
    assert len(m.calls)==1 and out[0].text=='15'
    assert out.deep_report['content_overlap_audit']['review_required']


def test_shifted_strong_competitor_blocks_replacement():
    a=hypothesis(1,1.5,'甲',.5)
    b=hypothesis(1,1.5,'乙',.96)
    c=hypothesis(1.1,1.5,'丙',.98)
    for rows in ([a,b,c],[a,c,b]):
        conflicts=set()
        assert select_rows(rows,1000,1500,conflicts)[0].text=='甲'
        assert report_conflicts(conflicts)['count']==2


def test_shifted_same_content_or_nonoverlap_does_not_block():
    a=hypothesis(1,1.5,'甲',.5)
    b=hypothesis(1,1.5,'乙',.96)
    for c in (hypothesis(1.1,1.5,'乙',.98),hypothesis(1.5,1.8,'丙',.98),hypothesis(1.1,1.5,'丙',.8)):
        assert select_rows([a,b,c],1000,2000)[0].text=='乙'


def test_integrated_shifted_competing_hypothesis(tmp_path):
    m=Model([[hypothesis(.6,1.1,'甲',.5),hypothesis(.6,1.1,'乙',.96),hypothesis(.7,1.1,'丙',.98)]])
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        out=recover_residual(m,f,[(1000,1500)],[],'zh',{'beam_size':3,'patience':1})
    assert len(m.calls)==1 and out[0].text=='甲'
    assert out.deep_report['content_overlap_audit']['count']==2
