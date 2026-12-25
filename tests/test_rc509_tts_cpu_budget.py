from test_rc505_loaded_inventory import fake
from vnvoice import engine


def test_warm_sdk_respects_lower_budget(fake, monkeypatch):
    e,s,out=fake
    budget=[6]
    monkeypatch.setattr(engine,'cpu_budget',lambda limit:budget[0])
    e.synthesize('one',out)
    assert e._threads==6
    budget[0]=2
    e.synthesize('two',out)
    e.synthesize('three',out)
    assert e._threads==2 and s['loads']==2
    assert e.performance_status()['cpu_budget_reloads']==1


def test_budget_increase_does_not_reload(fake, monkeypatch):
    e,s,out=fake
    budget=[2]
    monkeypatch.setattr(engine,'cpu_budget',lambda limit:budget[0])
    e.synthesize('one',out)
    budget[0]=8
    e.synthesize('two',out)
    assert s['loads']==1 and e._threads==2


def test_budget_reload_preserves_inventory(fake, monkeypatch):
    e,s,out=fake
    budget=[4]
    monkeypatch.setattr(engine,'cpu_budget',lambda limit:budget[0])
    with engine.require_tts_inventory('A'):
        e.synthesize('one',out)
        budget[0]=1
        e.synthesize('two',out)
    assert e._loaded_inventory=='A' and s['loads']==2 and e._threads==1
