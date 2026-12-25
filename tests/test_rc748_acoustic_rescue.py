import numpy as np
from vnvoice import acoustic_intelligence as ai
from vnvoice import background_intelligence as bg


def setup(monkeypatch):
    # Two candidate views for each four-second gap, with coincident bounds.
    monkeypatch.setattr(ai,'describe',lambda x: {'kind':'dynamic','contrast_db':20})
    monkeypatch.setattr(ai,'quiet_islands',lambda x: [(0,len(x))])
    monkeypatch.setattr(bg,'profile',lambda x: {'kind':'variable_spectrum'})
    return np.full(12*16000,.01,dtype=np.float32)


def test_covered_candidate_releases_budget(monkeypatch):
    x=setup(monkeypatch)
    # First two high-priority candidates cover their whole windows. Third
    # candidate is shorter so overlapping lower-priority views rank later.
    # Force one high-priority island per first two windows only.
    monkeypatch.setattr(ai,'quiet_islands',lambda x: [(0,len(x))] if x[0]<.02 else [])
    x[:4*16000]=.03
    report={}
    spans,n=ai.rescue_regions(x,[],.5,lambda a,t:[(0,len(a))],background_report=report)
    assert spans==[(0,len(x))] and n==3
    # Lower-priority candidates in already covered windows are not repeated.
    # Sorting ties uses latest coordinates first.
    assert report['covered_rescue_skips']==2


def test_partial_or_failed_detection_keeps_alternate(monkeypatch):
    x=setup(monkeypatch)[:64000]
    seen=[]
    def detect(a,t):
        seen.append(len(a)); return [(0,100)] if len(seen)==1 else [(100,len(a))]
    report={}
    spans,n=ai.rescue_regions(x,[],.5,detect,background_report=report)
    assert n==2 and spans==[(0,len(x))] and not report.get('covered_rescue_skips')


def test_full_detection_skips_redundant_view(monkeypatch):
    x=setup(monkeypatch)[:64000]
    report={}
    spans,n=ai.rescue_regions(x,[],.5,lambda a,t:[(0,len(a))],background_report=report)
    assert spans==[(0,len(x))] and n==1 and report['covered_rescue_skips']==1


def test_exact_silence_avoids_percentiles(monkeypatch):
    def forbidden(*a,**k):
        raise AssertionError('unnecessary percentile')
    monkeypatch.setattr(np,'percentile',forbidden)
    assert ai.describe(np.zeros(64000,dtype=np.float32)) == dict(kind='digital_silence',floor_db=-100.,peak_db=-100.,contrast_db=0.)


def test_nonzero_low_signal_is_not_skipped():
    x=np.zeros(64000,dtype=np.float32)
    x[100]=1/32768
    assert ai.describe(x)['kind']!='digital_silence'
