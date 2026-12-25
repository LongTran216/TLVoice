from vnvoice.completeness_asr import grouped_windows
from vnvoice.coverage_asr import audit_coverage
from test_rc121_coverage import pcm, row, Model


def test_nested_window_covers_outer():
    targets=[(0,10),(1,2),(8,9)]
    assert list(grouped_windows(targets,12))==[(0,10.35,targets)]


def test_nested_window_limit():
    targets=[(0,10),(1,2),(11,14)]
    groups=list(grouped_windows(targets,15))
    assert len(groups)==2
    assert groups[0][:2]==(0,10.35)
    assert groups[1][2]==[(11,14)]


def test_duplicate_interval_audits_each_original(pcm):
    old=[row(0,3,'你走'),row(0,3,'你快走')]
    m=Model(['你快走','你快走'])
    out,r=audit_coverage(m,pcm,pcm,old,'zh',3,{'beam_size':6},contextual=True,adaptive=True)
    assert out==old and m.calls==2 and r['completeness_checked']==2
    assert [x['original'] for x in r['possible_omissions']]==['你走']


def test_duplicate_interval_empty_counts_all(pcm):
    old=[row(0,3,'甲'),row(0,3,'乙')]
    out,r=audit_coverage(Model(['','']),pcm,pcm,old,'zh',3,{'beam_size':6},contextual=True,adaptive=True)
    assert out==old and r['completeness_checked']==r['completeness_unverified']==2
