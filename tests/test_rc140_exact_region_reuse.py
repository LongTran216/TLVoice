from test_rc121_coverage import pcm, row, Model
from vnvoice.coverage_asr import audit_coverage


def test_exact_filtered_region_reused(pcm):
    # Contextual completeness and suspicious-cue audit both decode the
    # entire same filtered PCM interval. Raw and filtered remain separate.
    old=row(0,3,'原文',score=-1.4)
    args=(pcm,pcm,[old],'zh',3,{'beam_size':6})
    a=Model(['新文','新文','新文'])
    b=Model(['新文','新文'])
    out1,r1=audit_coverage(a,*args,contextual=True)
    out2,r2=audit_coverage(b,*args,contextual=True,adaptive=True)
    assert out1==out2==[old]
    assert r1['uncertain_existing']==r2['uncertain_existing']
    assert r1['possible_omissions']==r2['possible_omissions']
    assert a.calls==3 and b.calls==2 and r2['memory_hits']==1


def test_different_ranges_not_reused(pcm):
    old=row(.5,2.5,'原文',score=-1.4)
    m=Model(['']*11)
    _,r=audit_coverage(m,pcm,pcm,[old],'zh',3,{'beam_size':6},contextual=True,adaptive=True)
    assert r['memory_hits']==0 and m.calls==11


def test_mono_bandpass_retained(pcm):
    m=Model(['好','','好'])
    out,r=audit_coverage(m,pcm,pcm,[],'zh',3,{'beam_size':6},bandpass=pcm,adaptive=True)
    assert m.calls==3 and r['third_pass']==1 and out[0].text=='好'
