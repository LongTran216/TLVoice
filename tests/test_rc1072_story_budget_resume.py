from test_rc1066_narrative_v2 import run, fixture
from test_rc1066_author_continuity import rows

def test_zero_budget_still_preflights():
    r=rows('“Đi thôi.”','“Được.”')
    def forbidden(*a,**kw):raise AssertionError('unexpected AI call')
    out,s=run(r,forbidden,budget=0,skip_empty_verification=True)
    assert out==r and s['calls']==0 and s['completed_targets']==2

def test_deferred_not_counted_complete():
    r=fixture()
    out,s=run(r,budget=0,skip_empty_verification=True,batch_size=1)
    assert out==r and s['calls']==0 and s['budget_exhausted']
    assert s['budget_deferred_groups']==2 and s['remaining_targets']==2
    assert s['completed_targets']==0

def test_zero_budget_no_service_probe(monkeypatch):
    from vnvoice import story_narrative_v2 as engine
    def forbidden(*a,**kw):raise AssertionError('unexpected service access')
    monkeypatch.setattr(engine,'service_status',forbidden)
    r=rows('“Đi thôi.”','“Được.”')
    out,s=engine.review(''.join(x.text for x in r),r,endpoint='x',model='x',budget=0,request=forbidden,skip_empty_verification=True)
    assert out==r and s['completed_targets']==2 and not s['failed']

def test_deferred_target_accounting():
    r=fixture()
    out,s=run(r,budget=0,skip_empty_verification=True,batch_size=1)
    assert s['budget_deferred_targets']==s['remaining_targets']==2

def test_positive_budget_without_evidence_never_probes(monkeypatch):
    from vnvoice import story_narrative_v2 as engine
    def forbidden(*a,**kw):raise AssertionError('unexpected service access')
    monkeypatch.setattr(engine,'service_status',forbidden)
    r=rows('“Đi thôi.”','“Được.”')
    out,s=engine.review(''.join(x.text for x in r),r,endpoint='x',model='x',budget=10,request=forbidden,skip_empty_verification=True)
    assert out==r and s['completed_targets']==2 and not s['failed']

def test_probe_once_only_when_inference_needed(monkeypatch):
    from vnvoice import story_narrative_v2 as engine
    from test_rc1066_narrative_v2 import provider
    calls=[]
    def ready(*a,**kw):
        calls.append(1);return {'ready':True,'models':['x']}
    monkeypatch.setattr(engine,'service_status',ready)
    r=fixture()
    out,s=engine.review(''.join(x.text for x in r),r,endpoint='x',model='x',budget=10,request=provider,skip_empty_verification=True,batch_size=1)
    assert len(calls)==1 and s['verified_agreements']==2

def test_unavailable_service_defers_without_repeated_probe(monkeypatch):
    from vnvoice import story_narrative_v2 as engine
    calls=[]
    def unavailable(*a,**kw):
        calls.append(1);return {'ready':False,'message':'offline','models':[]}
    def forbidden(*a,**kw):raise AssertionError('unexpected inference')
    monkeypatch.setattr(engine,'service_status',unavailable)
    r=fixture()
    out,s=engine.review(''.join(x.text for x in r),r,endpoint='x',model='x',budget=10,request=forbidden,skip_empty_verification=True,batch_size=1)
    assert out==r and s['failed'] and len(calls)==1 and s['calls']==0
    assert s['service_deferred_groups']==2 and s['service_deferred_targets']==s['remaining_targets']==2
