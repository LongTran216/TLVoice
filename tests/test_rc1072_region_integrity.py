import pytest
from vnvoice.recognition_performance import EvidenceCache
from vnvoice.evidence_lock import evidence_lock

def test_cross_instance_reuse(tmp_path):
    key=['window', 0, 16000]
    assert EvidenceCache(tmp_path,'independent',{}).run(key,lambda:'hello')=='hello'
    def unexpected():
        pytest.fail('duplicate inference')
    assert EvidenceCache(tmp_path,'independent',{}).run(key,unexpected)=='hello'

def test_redirected_parent(tmp_path):
    real=tmp_path/'real'; real.mkdir()
    alias=tmp_path/'alias'; alias.symlink_to(real,target_is_directory=True)
    cache=EvidenceCache(alias/'region','independent',{})
    assert cache.run(['window'],lambda:'fresh')=='fresh'
    assert not list(real.iterdir())

def test_bypass_preserves_body_exception(tmp_path):
    real=tmp_path/'real'; real.mkdir()
    alias=tmp_path/'alias'; alias.symlink_to(real,target_is_directory=True)
    with pytest.raises(OSError,match='compute failed'):
        with evidence_lock(alias,'ab'*32) as acquired:
            assert not acquired
            raise OSError('compute failed')
