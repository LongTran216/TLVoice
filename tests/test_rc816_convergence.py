import pytest
from types import SimpleNamespace
from vnvoice.recovery_stop import balanced_attempt_complete, save_stop, restore_stop
from vnvoice.auto_recovery_ledger import record_empty, restore_empty
from vnvoice.completion_pipeline import CompletionPipeline, reset_pipeline, save_pipeline, restore_pipeline

W=[(0,1000)]
@pytest.mark.parametrize('verifier,independent,expected',[
 ('none',None,True),('sensevoice',None,False),('sensevoice',{},False),
 ('sensevoice',{'deferred':0},True),('sensevoice',{'deferred':0,'warning':'failure'},False),
 ('sensevoice',{'deferred':1},False),('sensevoice',{'deferred':False},False),
])
def test_requested_verification(verifier,independent,expected):
    assert balanced_attempt_complete('balanced',W,W,{'deferred':0},{'deferred':0},independent,verifier=verifier) is expected

@pytest.mark.parametrize('deep',[{}, {'deferred':0,'raw_retry_deferred':1}, {'deferred':0,'alternate_deferred':1}, {'deferred':0,'warning':'failed'}])
def test_incomplete_deep(deep):
    assert not balanced_attempt_complete('balanced',W,W,{'deferred':0},deep)

def test_clipped_target_not_complete():
    assert not balanced_attempt_complete('balanced',[(0,900)],W,{'deferred':0},{'deferred':0})

def test_reset_clears_only_current_snapshot(tmp_path):
    class Result(list): recovery_attempt_complete=True
    for key in ('a'*64,'b'*64):
        assert save_pipeline(tmp_path,key,CompletionPipeline(['recover']))
        assert save_stop(tmp_path,key,Result(),'empty')
        assert record_empty(tmp_path,key,1000,W,Result())
    assert reset_pipeline(tmp_path,'a'*64).completed==[]
    assert restore_pipeline(tmp_path,'a'*64).completed==[]
    assert restore_stop(tmp_path,'a'*64) is None
    assert restore_empty(tmp_path,'a'*64,1000)==[]
    assert restore_stop(tmp_path,'b'*64)=='empty'
    assert restore_empty(tmp_path,'b'*64,1000)==W

def test_reset_write_failure(tmp_path,monkeypatch):
    monkeypatch.setattr('vnvoice.recovery_stop.clear_stop',lambda *a:False)
    with pytest.raises(OSError): reset_pipeline(tmp_path,'a'*64)

def test_legacy_stop_evidence_is_not_reused(tmp_path):
    from vnvoice.completion_checkpoint import _write
    key='a'*64
    assert _write(tmp_path,'recovery_stop_rc701',key,{'reason':'empty'})
    assert _write(tmp_path,'auto_recovery_rc702',key,{'windows':W})
    assert restore_stop(tmp_path,key) is None
    assert restore_empty(tmp_path,key,1000)==[]
