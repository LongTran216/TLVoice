import subprocess, sys
from pathlib import Path
from vnvoice.recognition_performance import EvidenceCache


def test_cached_negative_without_model_lease(tmp_path, monkeypatch):
    from vnvoice import resource_runtime as r
    monkeypatch.setattr(r,'memory_snapshot',lambda:None)
    assert EvidenceCache(tmp_path,'ctc',{}).run(['key'],lambda:None) is None
    def fail(**kw): raise AssertionError('cache hit requested model')
    monkeypatch.setattr(r,'model_scope',fail)
    report={}
    assert EvidenceCache(tmp_path,'ctc',report).run(['key'],lambda:1) is None
    assert report['ctc_cache_hits']==1


def test_regional_ctc_two_processes(tmp_path):
    script='''
import sys,time
from pathlib import Path
from vnvoice import resource_runtime as r
from vnvoice.recognition_performance import EvidenceCache
r.memory_snapshot=lambda:None
p=Path(sys.argv[1])
def compute():
    with (p/'calls').open('a') as f: f.write('call\\n')
    time.sleep(.5)
    return [100,800]
assert list(EvidenceCache(p/'cache','ctc',{}).run(['same'],compute))==[100,800]
'''
    procs=[subprocess.Popen([sys.executable,'-c',script,str(tmp_path)],stdout=subprocess.PIPE,stderr=subprocess.PIPE) for _ in range(2)]
    try:
        for p in procs:
            out,err=p.communicate(timeout=20)
            assert p.returncode==0,(out,err)
        assert (tmp_path/'calls').read_text()=='call\n'
    finally:
        for p in procs:
            if p.poll() is None: p.kill(); p.wait()


def test_unavailable_lock_does_not_publish(tmp_path, monkeypatch):
    from contextlib import contextmanager
    from vnvoice import resource_runtime as r, evidence_lock as e
    monkeypatch.setattr(r,'memory_snapshot',lambda:None)
    @contextmanager
    def unavailable(*a,**kw): yield False
    monkeypatch.setattr(e,'evidence_lock',unavailable)
    assert EvidenceCache(tmp_path,'independent',{}).run(['key'],lambda:'speech')=='speech'
    assert not list(tmp_path.glob('evidence-*.json'))


def test_budget_exhaustion_does_not_publish(tmp_path, monkeypatch):
    import pytest
    from vnvoice import resource_runtime as r
    from vnvoice.inference_director import BudgetExhausted
    monkeypatch.setattr(r,'memory_snapshot',lambda:None)
    def compute(): raise BudgetExhausted('test')
    report={}
    with pytest.raises(BudgetExhausted):
        EvidenceCache(tmp_path,'ctc',report).run(['key'],compute)
    assert report['ctc_calls']==0
    assert not list(tmp_path.glob('evidence-*.json'))
