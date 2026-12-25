from vnvoice.mixed_review import MixedReview
from vnvoice.mixed_review_store import save_mixed, restore_mixed
from vnvoice.video_tools import Cue
from vnvoice.review_workspace import ReviewRow
from test_rc668_mixed_store import key

def test_union_coverage_and_pending():
    r=MixedReview(key())
    r.prepare_recovery((((0,1000,'isolated'),(2000,3000,'isolated'),(4000,5000,'edge')),((6000,7000,'isolated'),)))
    cues=[Cue(0,600,'a'),Cue(400,1000,'b'),Cue(2200,2600,'c')]
    r.finish_recovery_batch(key(),0,cues,[ReviewRow(c.start_ms,c.end_ms,'—',c.text) for c in cues],True)
    rows=r.recovery_ledger()
    assert [x.status for x in rows]==['covered_proposal','partial_proposal','no_proposal','pending']
    assert rows[1].uncovered==((2000,2200),(2600,3000))
    assert rows[0].uncovered==()
    assert rows[0].batch_partial is True
    assert rows[3].batch_partial is None
    assert 'chưa được xác minh' in r.recovery_progress()

def test_persistence_and_empty(tmp_path):
    r=MixedReview(key())
    r.prepare_recovery((((0,1000,'isolated'),),((1000,2000,'isolated'),)))
    r.finish_recovery_batch(key(),0,[],[],True)
    r.finish_recovery_batch(key(),1,[],[],False)
    assert save_mixed(tmp_path,r)
    loaded=restore_mixed(tmp_path,key(),[],3000)
    assert loaded.recovery_ledger()==r.recovery_ledger()
    assert [x.batch_partial for x in loaded.recovery_ledger()]==[True,False]
    assert all(x.status=='no_proposal' for x in loaded.recovery_ledger())
    assert 'Chưa có đề xuất' in loaded.recovery_detail()
