import numpy as np
from vnvoice.visual_motion_evidence import scan_motion
from vnvoice.speaker_risk_plan import make_plan
from test_rc545_risk_plan import report


def scan(priority=(), budget=1):
    calls=[]
    result=scan_motion([(0,1600),(3000,4600),(6000,7600)],
        lambda ms:(np.full((120,120,3),ms//3000,np.uint8),ms),
        lambda frame:[(.1,.1,.8,.8)],lambda *a:None,
        lambda a,b:np.full(25600,a/10000,np.float32),
        step_ms=40,scene_cut=lambda *a:False,asd=lambda crops,pcm:(calls.append(round(float(pcm[0])*10000)) or np.ones(40)),
        asd_limit=budget,priority_windows=priority)
    return calls,result


def test_late_risk_gets_budget():
    calls,r=scan([(6000,7600)])
    assert calls==[6000]
    assert [b['start_ms'] for b in r['bursts']]==[0,3000,6000]
    assert r['bursts'][-1]['asd']['status']=='experimental_scores'
    assert r['completed']==120


def test_alternates_representative():
    calls,r=scan([(3000,4600),(6000,7600)],2)
    assert calls==[3000,0]
    assert sum(b['asd']['calls'] for b in r['bursts'])==2


def test_default_order():
    assert scan()[0]==[0]


def test_priority_only_selected():
    r=report(['A']*20);r['rows'][-1]['reason']='ambiguous'
    p=make_plan(r,'quick')
    assert p['priority_windows']==[(38000,39600)]
    assert set(p['priority_windows'])<=set(p['windows'])


def test_priority_cache_invalidation(tmp_path,monkeypatch):
    from test_rc542_session_evidence import prepared
    from vnvoice import unified_av_workspace as w
    args,events,_=prepared(tmp_path,monkeypatch)
    cache=w.SessionEvidence()
    w.review_unified_project(*args,evidence=cache)
    assert w.review_unified_project(*args,evidence=cache)['visual_reused']
    args[2]['rows'][0]['reason']='ambiguous'
    assert not w.review_unified_project(*args,evidence=cache)['visual_reused']
