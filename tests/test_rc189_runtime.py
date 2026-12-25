from vnvoice import resource_runtime as r

def test_small_machine_reclaims_idle_even_when_available_high():
    assert r.hardware_memory_tier({'total':int(7.9*2**30)}) == '8GB'
    assert r.should_release_idle_tts({'total':8*2**30,'available':5*2**30},'balanced')
    assert not r.should_release_idle_tts({'total':16*2**30,'available':5*2**30},'balanced')
    assert r.hardware_memory_tier(None)=='unknown'
    assert r.hardware_memory_tier({'available':4*2**30})=='unknown'

def test_plan_reports_memory_tier(monkeypatch):
    monkeypatch.setattr(r,'memory_snapshot',lambda:{'total':8*2**30,'available':3*2**30})
    plan=r.resource_plan()
    assert plan['memory_tier']=='8GB' and plan['cpu_threads']<=2
