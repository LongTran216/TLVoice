from test_rc928_raw_padding import source,run,Model,row,DecodeBudget
import numpy as np

def test_raw_replay_budget_changes(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x*(1+np.sin(np.arange(len(x)))),'band_gain'))
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    first=run(p,Model([[],[row(.4,.9,'raw')]]),[(1000,1500)],DecodeBudget(2,3),cp)
    for budget in (DecodeBudget(0,0),DecodeBudget(2,10)):
        m=Model([])
        out=run(p,m,[(1000,1500)],budget,cp)
        assert out==first and not m.calls
        assert out.deep_report['raw_trimmed_replay_gain_ms']==500
    next(cp.glob('*raw-trimmed-v1.json')).write_text('[[1000,1500]]')
    m=Model([])
    out=run(p,m,[(1000,1500)],DecodeBudget(0,0),cp)
    assert not out and out.deep_report['final_uncovered_ms']==500
