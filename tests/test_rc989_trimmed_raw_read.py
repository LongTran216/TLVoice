from test_rc922_silent_padding import source
from test_rc894_recovery_director import run
from test_rc356_deep_recall import Model,row
from vnvoice.recovery_policy import DecodeBudget


def test_trimmed_raw_reads_only_admitted_pcm(tmp_path,monkeypatch):
    import numpy as np
    import vnvoice.acoustic_intelligence as acoustic
    import vnvoice.deep_gap_recovery as deep
    views=[]
    def view(x):
        views.append(len(x))
        return x*(1+np.sin(np.arange(len(x)))),'band_gain'
    monkeypatch.setattr(acoustic,'recovery_view',view)
    original=deep._pcm
    reads=[]
    def tracked(stream,a,b):
        reads.append((a,b))
        return original(stream,a,b)
    monkeypatch.setattr(deep,'_pcm',tracked)
    m=Model([[],[row(.4,.9,'raw')]])
    out=run(source(tmp_path/'a.wav'),m,[(1000,1500)],DecodeBudget(2,3.0))
    assert [(c.start_ms,c.end_ms,c.text) for c in out]==[(1000,1500,'raw')]
    assert [n for n,_ in m.calls]==[27200,20800]
    assert reads[-1][1]-reads[-1][0]==20800
    assert out.deep_report['raw_trimmed_pcm_bytes_avoided']==12800
    assert views==[27200]


def test_equivalent_view_needs_no_trimmed_retry(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    views=[]
    def view(x):
        views.append(len(x))
        return x.copy(),'band_gain'
    monkeypatch.setattr(acoustic,'recovery_view',view)
    m=Model([[]])
    out=run(source(tmp_path/'a.wav'),m,[(1000,1500)],DecodeBudget(2,3.0))
    assert views==[27200]
    assert len(m.calls)==1
    assert out.deep_report['final_uncovered_ms']==500
    assert out.deep_report['raw_retry_equivalent']==1

