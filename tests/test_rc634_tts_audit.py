import sys
from contextlib import contextmanager
from types import SimpleNamespace
import pytest
from test_rc373_tts_performance import sdk
from test_rc139_verification_cache import fake
from vnvoice import engine, tts_benchmark as bench, resource_runtime as resources
from vnvoice.speech_verification import review_chunks

@pytest.mark.parametrize('text', ['', ' \n ', None, 12])
def test_invalid_input_keeps_warm_model(sdk, text):
    e=engine.VieNeuEngine(); e.load(); native=e._tts
    before=resources.resource_status()['admissions']
    with pytest.raises(ValueError): e.synthesize(text=text, output_path='a.wav')
    assert e._tts is native and resources.resource_status()['admissions']==before
    e.synthesize('Xin chào','b.wav')
    assert e.performance_status()['loads']==1

def test_review_releases_before_unlock(fake, monkeypatch):
    import weakref
    audio,_,_=fake
    refs=[]; released=[]
    class Model:
        def __init__(self,*a,**kw): refs.append(weakref.ref(self))
        def transcribe(self,*a,**kw): return iter([SimpleNamespace(text='Xin chào')]),None
    @contextmanager
    def scope(**kw):
        yield
        released.append(refs[0]() is None)
    monkeypatch.setitem(sys.modules,'faster_whisper',SimpleNamespace(WhisperModel=Model))
    monkeypatch.setattr(resources,'model_scope',scope)
    review_chunks(['Xin chào'],[audio])
    assert released==[True]

def test_no_warm_samples(sdk,monkeypatch):
    from vnvoice import tts_idle
    monkeypatch.setattr(tts_idle,'touch',lambda e:tts_idle.release(e))
    r=bench.benchmark(repeats=2)
    assert r['warm_runs']==0 and r['cold_runs']==2 and r['median_warm_rtf'] is None
    assert r['aggregate_rtf']>0

@pytest.mark.parametrize('supported,threads,warm,expected', [(True,2,True,True),(False,2,True,False),(True,4,True,False),(True,2,False,False)])
def test_comparison_requires_matched_warm_runs(monkeypatch,supported,threads,warm,expected):
    def run(**kw):
        exp=kw['reference_reuse']; n=threads if exp else 2; w=warm or not exp
        return dict(reference_reuse_supported=supported if exp else False,actual_threads=[n],warm_runs=int(w),median_warm_rtf=.5 if w else None,runs=[dict(loads=0 if w else 1,text_case=0,cpu_threads=n)])
    monkeypatch.setattr(bench,'benchmark',run)
    report=bench.compare_reference(reference='x')
    assert report['warm_comparable'] is expected
    assert (report['measured_warm_rtf_delta'] is not None)==expected
