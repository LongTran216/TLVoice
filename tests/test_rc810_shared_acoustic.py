import threading
import wave
from concurrent.futures import ThreadPoolExecutor
import pytest
from vnvoice import speech_map_cache as c

@pytest.fixture
def audio(tmp_path, monkeypatch):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x01\x00'*32000)
    monkeypatch.setattr(c,'runtime_identity',lambda:['test'])
    return p,tmp_path/'cache'

def test_concurrent_requests(audio):
    p,root=audio; calls=[]; entered=threading.Event(); release=threading.Event()
    def scan(*a):
        calls.append(1); entered.set(); assert release.wait(3); return [(10,100)],32000
    def run(): return c.scan_cached(scan,p,{},checkpoint_dir=root)
    with ThreadPoolExecutor(6) as pool:
        first=pool.submit(run); assert entered.wait(3)
        rest=[pool.submit(run) for _ in range(5)]; release.set()
        assert all(f.result()==([(10,100)],32000) for f in [first,*rest])
    assert len(calls)==1 and not c._flights

def test_waiter_cancel(audio):
    p,root=audio; entered=threading.Event(); release=threading.Event(); cancel=threading.Event()
    def scan(*a):
        entered.set(); assert release.wait(3); return [],32000
    with ThreadPoolExecutor(2) as pool:
        first=pool.submit(c.scan_cached,scan,p,{},checkpoint_dir=root)
        assert entered.wait(3)
        second=pool.submit(c.scan_cached,scan,p,{},cancel,checkpoint_dir=root)
        cancel.set()
        with pytest.raises(InterruptedError): second.result(timeout=2)
        release.set(); assert first.result()==([],32000)
    assert not c._flights

def test_failure_releases_slot(audio):
    p,root=audio
    def fail(*a): raise RuntimeError('failure')
    with pytest.raises(RuntimeError): c.scan_cached(fail,p,{},checkpoint_dir=root)
    assert not c._flights
    assert c.scan_cached(lambda *a:([],32000),p,{},checkpoint_dir=root)==([],32000)

def test_different_options_do_not_wait(audio):
    p,root=audio; barrier=threading.Barrier(2)
    def scan(*a):
        barrier.wait(timeout=3); return [],32000
    with ThreadPoolExecutor(2) as pool:
        a=pool.submit(c.scan_cached,scan,p,{'threshold':.4},checkpoint_dir=root)
        b=pool.submit(c.scan_cached,scan,p,{'threshold':.6},checkpoint_dir=root)
        assert a.result()==b.result()==([],32000)
    assert not c._flights


def test_cancelled_owner_not_reused(audio):
    p,root=audio; cancel=threading.Event()
    def scan(*a): cancel.set(); return [],32000
    with pytest.raises(InterruptedError): c.scan_cached(scan,p,{},cancel,checkpoint_dir=root)
    assert not c._flights and not list(root.rglob('evidence.json'))
    assert c.scan_cached(lambda *a: ([(20,50)],32000),p,{},checkpoint_dir=root)==([(20,50)],32000)
