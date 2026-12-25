from vnvoice.adaptive_recovery_plan import select_targets
from vnvoice.subtitle_completion import CompletionRun
from vnvoice.video_tools import Cue


def test_reserve_short_boundary_under_pressure():
    windows=[(0,25000),(26000,46000),(50000,50500)]
    result=select_targets(windows,[Cue(50500,52000,'text')],45000)
    assert (50000,50500) in result
    assert sum(b-a for a,b in result)<=45000
    assert len(result)<=12


def test_no_tiny_tail():
    assert select_targets([(0,1050)],[],1000)==((0,950),)
    run=CompletionRun(max_target_ms=1000)
    assert run.plan([(0,1050)],[],1050)[0]==((0,950),)
    assert run.plan([(0,1050)],[],1050)[0]==((950,1050),)


def test_all_fit_no_change():
    windows=[(0,200),(300,800)]
    assert select_targets(windows,[],1000)==tuple(windows)


def test_budget_invariants():
    import random
    r=random.Random(703)
    for _ in range(200):
        windows=[(i*30000,i*30000+r.randint(100,25000)) for i in range(r.randint(1,30))]
        limit=r.randint(100,45000)
        result=select_targets(windows,[],limit)
        assert sum(b-a for a,b in result)<=limit
        assert len(result)<=12
        assert all(b-a>=100 and any(x<=a<b<=y and (b==y or y-b>=100) for x,y in windows) for a,b in result)
