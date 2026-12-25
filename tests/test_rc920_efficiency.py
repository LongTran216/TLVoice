from vnvoice.recovery_efficiency import RecoveryEfficiency


def test_efficiency_order_and_guards():
    e=RecoveryEfficiency()
    items=[(0,4000,[(100,500)]),(5000,7000,[(5500,5900)])]
    routes={(0,4000):'a',(5000,7000):'b'}
    def choose(fits=lambda _:True,residual=lambda g,minimum:g):
        return e.preferred_index(items,routes,residual,fits,lambda:None)
    e.observe('a',400,4000,200)
    assert choose()==0
    e.observe('b',400,2000,200)
    assert choose()==1
    assert choose(lambda x:x==items[0])==0
    assert choose(residual=lambda g,minimum:g if g==items[0][2] else [])==0
    assert e.report()['b']['gain_per_audio_second_ms']==100
    e.observe('b',400,2000,0)
    assert choose()==0
    assert e.report()['b']['no_gain_attempts']==1


def test_efficiency_integration(tmp_path,monkeypatch):
    import wave
    import numpy as np
    import vnvoice.acoustic_intelligence as acoustic
    import vnvoice.recovery_strategy as strategy
    from test_rc894_recovery_director import run
    from test_rc356_deep_recall import Model,row
    from vnvoice.recovery_policy import DecodeBudget
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x.copy(),'speech_band'))
    monkeypatch.setattr(strategy,'materially_distinct_view',lambda *a:True)
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(np.full(5*16000,1200,dtype='<i2').tobytes())
    m=Model([[],[row(.6,1.,'next')]])
    out=run(p,m,[(1000,1400)],DecodeBudget(2,30))
    r=out.deep_report['raw_decode_efficiency']['speech_band']
    assert r['attempts']==1 and r['context_ms']>0
    assert r['gain_ms']==out.deep_report['raw_coverage_gain_ms']
