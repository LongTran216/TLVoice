from vnvoice.recovery_region_state import summarize_residual
from test_rc928_raw_padding import source, run, Model, DecodeBudget


def test_partition_overlap_and_resolved():
    state=summarize_residual([(100,200),(250,300)],{'decode_observed':[(0,180),(150,270)],'raw_budget_deferred':[(170,260)]})
    assert state['total_ms']==150
    assert state['duration_by_reason_set_ms']=={'decode_observed':80,'decode_observed + raw_budget_deferred':40,'unclassified':30}


def test_budget_deferred_exact(tmp_path):
    p=source(tmp_path/'a.wav')
    out=run(p,Model([]),[(1000,1500)],DecodeBudget(0,0),tmp_path/'cp')
    state=out.deep_report['residual_state']
    assert state['total_ms']==out.deep_report['final_uncovered_ms']==500
    assert 'primary_budget_deferred' in state['intervals'][0]['reasons']


def test_resolved_intervals_are_not_reported(tmp_path,monkeypatch):
    import numpy as np
    import vnvoice.acoustic_intelligence as acoustic
    from test_rc928_raw_padding import row
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x*(1+np.sin(np.arange(len(x)))),'band_gain'))
    p=source(tmp_path/'a.wav')
    out=run(p,Model([[],[row(.4,.9,'raw')]]),[(1000,1500)],DecodeBudget(2,3))
    assert out.deep_report['residual_state']==dict(intervals=[],duration_by_reason_set_ms={},total_ms=0)


def test_zero_pcm_remains_uncovered(tmp_path):
    import wave
    p=tmp_path/'zero.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(96000))
    m=Model([])
    out=run(p,m,[(1000,1500)],DecodeBudget(2,3))
    assert not m.calls
    assert out.deep_report['residual_state']['duration_by_reason_set_ms']=={'pcm_zero':500}
