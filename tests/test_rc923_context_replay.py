from test_rc922_silent_padding import source,run,Model,row
from vnvoice.recovery_policy import DecodeBudget


def test_replay_changed_budget(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x,'raw_fallback'))
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    first=run(p,Model([[row(.4,.9,'new')]]),[(1000,1500)],DecodeBudget(1,1.3),cp)
    for budget in (DecodeBudget(0,0),DecodeBudget(1,2)):
        m=Model([]); second=run(p,m,[(1000,1500)],budget,cp)
        assert second==first and not m.calls
        assert second.deep_report['trimmed_context_replay_hits']==1
        assert second.deep_report['audio_seconds']==0


def test_partial_not_promoted(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x,'raw_fallback'))
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    run(p,Model([[row(.4,.7,'partial')]]),[(1000,1500)],DecodeBudget(1,1.3),cp)
    assert not list(cp.glob('*trimmed-v1.json'))
    m=Model([[row(.6,1.1,'full')]])
    out=run(p,m,[(1000,1500)],DecodeBudget(1,2),cp)
    assert len(m.calls)==1 and out.deep_report['remaining_ms']==0


def test_corrupt_pointer_fails_open(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x,'raw_fallback'))
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    run(p,Model([[row(.4,.9,'new')]]),[(1000,1500)],DecodeBudget(1,1.3),cp)
    pointer=next(cp.glob('*trimmed-v1.json')); pointer.write_text('[1000,1500]')
    m=Model([[row(.6,1.1,'full')]])
    out=run(p,m,[(1000,1500)],DecodeBudget(1,2),cp)
    assert len(m.calls)==1 and out.deep_report['trimmed_context_replay_hits']==0
