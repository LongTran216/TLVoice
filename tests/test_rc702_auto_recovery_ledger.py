from vnvoice.auto_recovery_ledger import restore_empty, record_empty, clear_empty, KIND
from vnvoice.completion_checkpoint import _write
from vnvoice.subtitle_completion import CompletionRun
from vnvoice.recovery_stop import covers_current_gaps

class Result(list):
    recovery_attempt_complete = True

KEY='a'*64

def test_cross_session_budget(tmp_path):
    spans=[(0,100000)]
    run=CompletionRun()
    for _ in range(2):
        windows,_=run.plan(spans,[],100000,prior_empty=restore_empty(tmp_path,KEY,100000))
        assert record_empty(tmp_path,KEY,100000,windows,Result())
    assert restore_empty(tmp_path,KEY,100000)==[(0,90000)]
    next_run=CompletionRun()
    windows,_=next_run.plan(spans,[],100000,prior_empty=restore_empty(tmp_path,KEY,100000))
    assert windows[0][0]==90000 and windows[-1][1]==100000
    assert record_empty(tmp_path,KEY,100000,windows,Result())
    assert covers_current_gaps(restore_empty(tmp_path,KEY,100000),spans)
    assert CompletionRun().plan(spans,[],100000,prior_empty=restore_empty(tmp_path,KEY,100000))==((),'attempted')
    assert clear_empty(tmp_path,KEY)
    assert restore_empty(tmp_path,KEY,100000)==[]

def test_incomplete_or_proposal_never_persisted(tmp_path):
    assert not record_empty(tmp_path,KEY,1000,[(0,1000)],[])
    assert not record_empty(tmp_path,KEY,1000,[(0,1000)],Result(['proposal']))
    assert not record_empty(tmp_path,KEY,1000,[(0,1001)],Result())
    assert restore_empty(tmp_path,KEY,1000)==[]

def test_snapshot_and_corruption(tmp_path):
    assert record_empty(tmp_path,KEY,1000,[(0,500),(500,1000)],Result())
    assert restore_empty(tmp_path,'b'*64,1000)==[]
    assert restore_empty(tmp_path,KEY,999)==[]
    assert _write(tmp_path,KIND,KEY,{'windows':[[False,1000]]})
    assert restore_empty(tmp_path,KEY,1000)==[]
