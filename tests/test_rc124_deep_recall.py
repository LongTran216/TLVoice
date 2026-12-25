from test_rc121_coverage import pcm, Model, row
from test_rc123_recall_verifier import Verifier
from vnvoice.coverage_asr import audit_coverage
from vnvoice.recall_verifier import confirm_pending

def test_empty_whisper_sent_to_independent(pcm):
    pending=[]
    out,r=audit_coverage(Model(['','','']),pcm,pcm,[],'zh',3,{'beam_size':6},bandpass=pcm,pending=pending)
    assert pending==[(0,3,[])] and r['unresolved'][0]['reason']=='whisper_empty'
    r.update(independent_checked=0,independent_recovered=0)
    assert confirm_pending(out,pending,pcm,Verifier('快走'),r)==[]
    assert r['independent_only']==1 and r['unresolved'][0]['independent']=='快走'
    assert r['unresolved'][0]['reason']=='independent_only_no_verified_timecode'

def test_independent_empty_stays_unresolved(pcm):
    pending=[]
    out,r=audit_coverage(Model(['','']),pcm,pcm,[],'zh',3,{'beam_size':6},pending=pending)
    r.update(independent_checked=0,independent_recovered=0)
    assert confirm_pending(out,pending,pcm,Verifier(''),r)==[]
    assert r['independent_empty_checked']==1 and r['independent_only']==0
    assert r['unresolved'][0]['independent_checked'] is True
