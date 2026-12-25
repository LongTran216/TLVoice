from vnvoice.recovery_cost import RecoveryCost
from test_rc556_partial_coverage import Engine
from test_rc149_pipeline_recovery import make_pcm, run
from test_rc121_coverage import row
from vnvoice.inference_director import InferenceDirector


def test_cost_cold_start_and_comparable_only():
    c=RecoveryCost(); c.observe(1,3,100)
    for _ in range(2): c.observe(1,3,4)
    assert c.lower_estimate(1,3) is None
    c.observe(1,3,2)
    assert c.lower_estimate(1,3)==1.5
    assert c.lower_estimate(.5,3)==.75
    assert c.lower_estimate(3,3) is None
    assert c.lower_estimate(1,4) is None


def test_measured_guard_defers_without_losing_regions(tmp_path, monkeypatch):
    from vnvoice import pipeline_recovery
    p=make_pcm(tmp_path,60)
    # Six calls for three gaps, then a seventh first-pass call. Three warm
    # confirmation samples are available; eighth call would exceed budget.
    clock=iter(range(0,1000,4))
    monkeypatch.setattr(pipeline_recovery,'perf_counter',lambda:next(clock))
    inf=InferenceDirector(60,high_recall=True)
    inf.report['time_limit']=29
    m=Engine([[row(0,1,'甲')]]*7)
    out,r=run(m,p,[],[(i*16000,(i+1)*16000) for i in [1,3,5,7]],60,
              high_recall=True,adaptive_gaps=True,inference=inf)
    assert len(out)==3 and m.calls==7
    assert r['predicted_budget_denials'][0]['remaining_seconds']==1
    assert r['unresolved'][-1]['reason']=='inference_budget'
    assert r['unresolved'][-1]['start']==7


def test_cache_precedes_prediction(tmp_path, monkeypatch):
    from vnvoice import pipeline_recovery
    p=make_pcm(tmp_path,60); cp=tmp_path/'cp'
    spans=[(16000,32000)]
    m=Engine([[row(0,1,'甲')]]*2)
    run(m,p,[],spans,60,high_recall=True,adaptive_gaps=True,checkpoint=cp)
    monkeypatch.setattr(RecoveryCost,'lower_estimate',lambda *a:10000)
    m=Engine([])
    out,r=run(m,p,[],spans,60,high_recall=True,adaptive_gaps=True,checkpoint=cp)
    assert len(out)==1 and m.calls==0 and r['cache_hits']==2


def test_baseline_without_guard_overshoots(tmp_path, monkeypatch):
    from vnvoice import pipeline_recovery
    p=make_pcm(tmp_path,60)
    clock=iter(range(0,1000,4))
    monkeypatch.setattr(pipeline_recovery,'perf_counter',lambda:next(clock))
    monkeypatch.setattr(RecoveryCost,'lower_estimate',lambda *a:None)
    inf=InferenceDirector(60,high_recall=True); inf.report['time_limit']=29
    m=Engine([[row(0,1,'甲')]]*8)
    out,r=run(m,p,[],[(i*16000,(i+1)*16000) for i in [1,3,5,7]],60,
              high_recall=True,adaptive_gaps=True,inference=inf)
    assert len(out)==4 and m.calls==8 and r['whisper_inference_seconds']==32
