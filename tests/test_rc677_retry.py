from vnvoice.mixed_review import MixedReview
from vnvoice.mixed_review_store import save_mixed, restore_mixed
from vnvoice.video_tools import Cue
from vnvoice.review_workspace import ReviewRow
from test_rc668_mixed_store import key

def test_retry_only_uncovered_resume(tmp_path):
    k=key(); r=MixedReview(k)
    original=(((0,1000,'isolated'),(2000,3000,'isolated')),)
    r.prepare_recovery(original)
    c=Cue(0,1000,'a')
    r.finish_recovery_batch(k,0,[c],[ReviewRow(0,1000,'—','a')])
    assert r.prepare_retry()
    assert r.recovery_batches[1:]==(((2000,3000,'edge'),),)
    assert save_mixed(tmp_path,r)
    r=restore_mixed(tmp_path,k,[],4000)
    assert r.recovery_retry_start==1
    r.prepare_recovery(original)
    assert not r.prepare_retry()
    r.finish_recovery_batch(k,1,[],[])
    assert not r.prepare_retry()
    assert len(r.recovery_ledger())==2

def test_full_coverage_no_retry():
    k=key(); r=MixedReview(k)
    r.prepare_recovery((((0,1000,'isolated'),),))
    r.finish_recovery_batch(k,0,[Cue(0,1000,'a')],[ReviewRow(0,1000,'—','a')])
    assert not r.prepare_retry()
    assert r.recovery_retry_start==1
    assert not r.prepare_retry()
