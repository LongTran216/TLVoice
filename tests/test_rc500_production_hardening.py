from concurrent.futures import ThreadPoolExecutor
from threading import Event
import numpy as np
import pytest
from vnvoice import speech_evidence as cache
from test_rc496_shared_vad import Options
from test_rc153_acceptance_suite import make_suite
from vnvoice.acceptance_suite import compare_suites
import json


def test_cancel_waiter_does_not_cancel_owner():
    cache.clear()
    entered, release, cancel = Event(), Event(), Event()
    waiting = Event()
    class Token:
        def is_set(self):
            waiting.set()
            return cancel.is_set()
    calls=[]
    def detect(x, options, sampling_rate):
        calls.append(1); entered.set(); assert release.wait(5); return []
    x=np.ones(20,np.float32)
    with ThreadPoolExecutor(2) as pool:
        owner=pool.submit(cache.detect_spans,detect,x,Options())
        try:
            assert entered.wait(5)
            waiter=pool.submit(cache.detect_spans,detect,x,Options(),cancel=Token())
            assert waiting.wait(1)
            cancel.set()
            with pytest.raises(InterruptedError): waiter.result(timeout=1)
        finally: release.set()
        assert owner.result(timeout=5)==[]
    assert calls==[1]
    cache.clear()


def test_cancel_inference_not_cached():
    cache.clear(); cancel=Event()
    def detect(x,options,sampling_rate): cancel.set(); return []
    with pytest.raises(InterruptedError): cache.detect_spans(detect,np.ones(20,np.float32),Options(),cancel=cancel)
    assert not cache._cache


def test_cancel_cache_hit():
    cache.clear(); cancel=Event()
    def detect(x,options,sampling_rate): return []
    x=np.ones(20,np.float32)
    cache.detect_spans(detect,x,Options()); cancel.set()
    with pytest.raises(InterruptedError): cache.detect_spans(detect,x,Options(),cancel=cancel)
    cache.clear()


def test_duplicate_report_cannot_inflate_repeats(tmp_path):
    a=make_suite(tmp_path/'a',[1,2]); b=make_suite(tmp_path/'b',[1,2])
    data=json.loads(b.read_text()); data['jobs'][1]['report']=data['jobs'][0]['report']; b.write_text(json.dumps(data))
    with pytest.raises(ValueError,match='lặp lại'): compare_suites(a,b)


def test_default_suite_ignores_stale_target_environment(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from vnvoice import acceptance_suite
    root=tmp_path/'root'; root.mkdir()
    for name in ('a.mp4','a.srt'): (tmp_path/name).touch()
    manifest=tmp_path/'manifest.json'
    manifest.write_text(json.dumps({'repeats':1,'clips':[{'id':'a','source':'a.mp4','reference':'a.srt'}]}))
    monkeypatch.setenv('VNVOICE_BENCHMARK_ROOT',str(tmp_path/'old'))
    monkeypatch.setenv('VNVOICE_PORTABLE_ROOT',str(tmp_path/'old'))
    def run(cmd, **kwargs):
        assert kwargs['env']['VNVOICE_BENCHMARK_ROOT']==str(root)
        assert kwargs['env']['VNVOICE_PORTABLE_ROOT']==str(root)
        return SimpleNamespace(returncode=1)
    monkeypatch.setattr(acceptance_suite.subprocess,'run',run)
    report=acceptance_suite.run_suite(manifest,tmp_path/'out',root=root)
    assert report['target_root']==str(root)
