from test_rc149_pipeline_recovery import make_pcm, run, Model
from vnvoice.inference_director import InferenceDirector


def test_pair_cannot_fit(tmp_path):
    p=make_pcm(tmp_path); d=InferenceDirector(10)
    with d.attempt('prior',3): pass
    m=Model(['好'])
    out,r=run(m,p,[],[(16000,32000)],inference=d)
    assert not out and m.calls==0 and r['pair_budget_deferred']==1


def test_cached_pair_even_when_exhausted(tmp_path):
    p=make_pcm(tmp_path); cp=tmp_path/'cp'
    out,_=run(Model(['好','好']),p,[],[(16000,32000)],checkpoint=cp)
    d=InferenceDirector(10)
    with d.attempt('prior',4): pass
    m=Model([])
    again,r=run(m,p,[],[(16000,32000)],checkpoint=cp,inference=d)
    assert len(out)==len(again)==1 and m.calls==0 and r['cache_hits']==2


def test_pair_fits(tmp_path):
    p=make_pcm(tmp_path); d=InferenceDirector(10); m=Model(['好','好'])
    out,r=run(m,p,[],[(16000,32000)],inference=d)
    assert len(out)==1 and m.calls==2 and d.report['calls']==2
