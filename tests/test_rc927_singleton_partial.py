from test_rc926_partial_trimmed import source,run,Model,row
from vnvoice.recovery_policy import DecodeBudget


def prepare(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x,'raw_fallback'))
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    first=run(p,Model([[row(.4,.7,'partial')]]),[(1000,1500)],DecodeBudget(1,1.3),cp)
    return p,cp,first


def test_singleton_partial_zero_budget(tmp_path,monkeypatch):
    p,cp,first=prepare(tmp_path,monkeypatch)
    m=Model([])
    out=run(p,m,[(1000,1500)],DecodeBudget(0,0),cp)
    assert out==first and not m.calls
    assert out.deep_report['singleton_partial_trimmed_gain_ms']==300
    assert out.deep_report['final_uncovered_ms']==200


def test_singleton_partial_fresh_residual(tmp_path,monkeypatch):
    p,cp,first=prepare(tmp_path,monkeypatch)
    m=Model([[row(.9,1.1,'tail')]])
    out=run(p,m,[(1000,1500)],DecodeBudget(1,2),cp)
    assert sorted((c.start_ms,c.end_ms,c.text) for c in out)==[(1000,1300,'partial'),(1300,1500,'tail')]
    assert len(m.calls)==1 and out.deep_report['final_uncovered_ms']==0
    replay=Model([])
    again=run(p,replay,[(1000,1500)],DecodeBudget(0,0),cp)
    assert sorted((c.start_ms,c.end_ms,c.text) for c in again)==[(1000,1300,'partial'),(1300,1500,'tail')]
    assert not replay.calls and again.deep_report['final_uncovered_ms']==0


def test_singleton_invalid_partial_pointer(tmp_path,monkeypatch):
    p,cp,_=prepare(tmp_path,monkeypatch)
    next(cp.glob('*trimmed-partial-v1.json')).write_text('[900,1900]')
    m=Model([])
    out=run(p,m,[(1000,1500)],DecodeBudget(0,0),cp)
    assert not out and not m.calls and out.deep_report['final_uncovered_ms']==500


def test_full_context_takes_precedence(tmp_path,monkeypatch):
    p,cp,_=prepare(tmp_path,monkeypatch)
    out=run(p,Model([[row(.6,1.1,'full')]]),[(1000,1500)],DecodeBudget(1,2),cp)
    assert [(c.start_ms,c.end_ms,c.text) for c in out]==[(1000,1500,'full')]
    m=Model([])
    again=run(p,m,[(1000,1500)],DecodeBudget(0,0),cp)
    assert again==out and not m.calls
