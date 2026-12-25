from types import SimpleNamespace
from vnvoice.recovery_stop import save_stop, restore_stop, clear_stop

def test_complete_attempt(tmp_path):
    key='a'*64
    result=SimpleNamespace(recovery_attempt_complete=True)
    assert save_stop(tmp_path,key,result,'empty')
    assert restore_stop(tmp_path,key)=='empty'
    assert restore_stop(tmp_path,'b'*64) is None
    assert clear_stop(tmp_path,key)
    assert restore_stop(tmp_path,key) is None

def test_partial_or_missing_evidence(tmp_path):
    key='a'*64
    for result in ([],SimpleNamespace(recovery_attempt_complete=False),SimpleNamespace(recovery_attempt_complete=1)):
        assert not save_stop(tmp_path,key,result,'empty')
    assert restore_stop(tmp_path,key) is None

def test_invalid_key_and_reason(tmp_path):
    result=SimpleNamespace(recovery_attempt_complete=True)
    assert not save_stop(tmp_path,None,result,'empty')
    assert not save_stop(tmp_path,'a'*64,result,'cancelled')
