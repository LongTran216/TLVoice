from test_rc922_silent_padding import source
from test_rc894_recovery_director import run
from test_rc356_deep_recall import Model,row
from vnvoice.recovery_policy import DecodeBudget


def test_raw_padding_admission(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x * (1 + __import__('numpy').sin(__import__('numpy').arange(len(x)))),'band_gain'))
    p=source(tmp_path/'a.wav')
    m=Model([[],[row(.4,.9,'raw')]])
    out=run(p,m,[(1000,1500)],DecodeBudget(2,3.0))
    assert [n for n,_ in m.calls]==[27200,20800]
    assert [(c.start_ms,c.end_ms,c.text) for c in out]==[(1000,1500,'raw')]
    assert out.deep_report['raw_padding_saved_ms']==400
    assert out.deep_report['raw_padding_admissions']==1


def test_raw_padding_nonzero_not_cut(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x * (1 + __import__('numpy').sin(__import__('numpy').arange(len(x)))),'band_gain'))
    m=Model([[]])
    out=run(source(tmp_path/'a.wav',True),m,[(1000,1500)],DecodeBudget(2,3.0))
    assert len(m.calls)==1 and out.deep_report['final_uncovered_ms']==500
