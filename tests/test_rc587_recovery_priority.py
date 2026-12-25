from types import SimpleNamespace as S
from test_rc121_coverage import row, Model
from test_rc149_pipeline_recovery import make_pcm, run


def cue(start, end, score):
    old = row(start,end,'你走',score)
    old.words=[S(start=start,end=start+.25,word='你',probability=.95),S(start=end-.25,end=end,word='走',probability=.95)]
    return old


def test_short_audit_gets_confirmation_before_long(tmp_path):
    long, short = cue(0,3,-.6), cue(3,4,-.1)
    m=Model(['你快走','你快走'])
    out,r=run(m,make_pcm(tmp_path,4),[long,short],[(0,64000)],4,internal_audit=True)
    assert out==[long,short] and m.calls==2
    assert r['possible_omissions'][0]['start']==3
    assert r['completeness_deferred']==1
    assert r['decoded_seconds']==2 and r['audio_seconds_limit']==4


def test_adaptive_standard_keeps_weak_row_priority(tmp_path):
    old, weak=cue(0,3,-.9),row(3,4,'原文',-.1)
    weak.compression_ratio=3.0
    m=Model(['','你快走','你快走'])
    out,r=run(m,make_pcm(tmp_path,4),[old,weak],[(0,64000)],4,internal_audit=True,adaptive_gaps=True)
    assert out==[old,weak]
    assert r['uncertain_existing'][0]['original']=='原文'
    assert len(r['possible_omissions'])==1
