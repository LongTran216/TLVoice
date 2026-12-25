from test_rc894_recovery_director import run,source,Model,row
from vnvoice.recovery_policy import DecodeBudget


def test_partial_singleton_reused_when_grouped(tmp_path):
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    first=run(p,Model([[row(.6,.8,'first')]]),[(1000,1500)],DecodeBudget(1,10),cp)
    m=Model([])
    out=run(p,m,[(1000,1500),(2200,2700)],DecodeBudget(0,0),cp)
    assert out==first and not m.calls
    assert out.deep_report['grouped_partial_evidence_gain_ms']==200
    assert out.deep_report['final_uncovered_ms']==800


def test_partial_two_views_combined(tmp_path):
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    first=run(p,Model([[row(.6,.8,'first')],[row(.8,1.0,'second')]]),[(1000,1500)],DecodeBudget(2,10),cp)
    m=Model([])
    out=run(p,m,[(1000,1500),(2200,2700)],DecodeBudget(0,0),cp)
    assert out==first and len(out)==2 and not m.calls
    assert out.deep_report['grouped_partial_evidence_gain_ms']==400
    assert out.deep_report['final_uncovered_ms']==600


def test_conflicting_cached_row_not_clipped(tmp_path):
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    run(p,Model([[row(.6,.8,'first')],[row(.7,1.0,'conflict')]]),[(1000,1500)],DecodeBudget(2,10),cp)
    m=Model([])
    out=run(p,m,[(1000,1500),(2200,2700)],DecodeBudget(0,0),cp)
    assert [(c.start_ms,c.end_ms,c.text) for c in out]==[(1000,1200,'first')]
    assert out.deep_report['grouped_partial_conflicts']==1
    assert out.deep_report['final_uncovered_ms']==800


def test_fresh_group_projects_only_residual(tmp_path):
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    run(p,Model([[row(.6,.8,'first')]]),[(1000,1500)],DecodeBudget(1,10),cp)
    m=Model([[row(.6,.9,'tail'),row(1.6,2.1,'other')]])
    out=run(p,m,[(1000,1500),(2200,2700)],DecodeBudget(1,10),cp)
    assert [(c.start_ms,c.end_ms,c.text) for c in out]==[(1000,1200,'first'),(1200,1500,'tail'),(2200,2700,'other')]
    assert out.deep_report['final_uncovered_ms']==0
