from test_rc121_coverage import pcm, Model, row
from vnvoice.coverage_asr import audit_coverage

def test_third_view_resolves_disagreement(pcm):
    m=Model(['甲','乙','乙'])
    out,r=audit_coverage(m,pcm,pcm,[],'zh',3,{'beam_size':6},bandpass=pcm)
    assert [s.text for s in out]==['乙'] and r['third_pass_recovered']==1

def test_third_view_lone_hypothesis_is_retained_for_review(pcm):
    out,r=audit_coverage(Model(['','','好']),pcm,pcm,[],'zh',3,{'beam_size':6},bandpass=pcm)
    assert not out and r['unresolved'][0]['bandpass']=='好'

def test_no_extra_decode_when_agree(pcm):
    m=Model(['好','好'])
    out,r=audit_coverage(m,pcm,pcm,[],'zh',3,{'beam_size':6},bandpass=pcm)
    assert m.calls==2 and r['third_pass']==0

def test_empty_is_not_proof_of_silence(pcm):
    out,r=audit_coverage(Model(['','','']),pcm,pcm,[],'zh',3,{'beam_size':6},bandpass=pcm)
    assert not out and r['empty_windows']==1 and r['third_pass']==1
