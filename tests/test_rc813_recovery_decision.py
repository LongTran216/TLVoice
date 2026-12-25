import random
from threading import Event
import pytest
from vnvoice import recovery_policy as policy


def reference(group,end,gap,budget):
    cut=0
    for n in range(1,len(group)):
        pieces=list(policy.context_groups(group[:n],end,gap))
        if len(pieces)!=1 or not budget.can_claim((pieces[0][1]-pieces[0][0])/1000): break
        cut=n
    return max(1,cut)


def test_prefix_equivalent_randomized():
    rng=random.Random(813)
    for _ in range(1000):
        group=[]; pos=rng.randrange(0,1000)
        for i in range(rng.randrange(2,100)):
            stop=pos+rng.randrange(100,900); group.append((pos,stop)); pos=stop+rng.randrange(0,1500)
        end=pos+rng.randrange(0,1000); gap=rng.choice([0,300,1200,2000]); budget=policy.DecodeBudget(rng.randrange(0,3),rng.uniform(0,30))
        assert policy.affordable_prefix(group,end,gap,budget)==reference(group,end,gap,budget)
        assert budget.calls==0 and budget.seconds==0


def test_prefix_operation_count(monkeypatch):
    group=[(i*200,i*200+100) for i in range(100)]
    budget=policy.DecodeBudget(1,19)
    expected=reference(group,21000,1200,budget)
    original=policy.context_groups; sizes=[]
    def counted(targets,*args):
        sizes.append(len(targets)); return original(targets,*args)
    monkeypatch.setattr(policy,'context_groups',counted)
    assert policy.affordable_prefix(group,21000,1200,budget)==expected
    assert len(sizes)<=7 and sum(sizes)<700


def test_prefix_cancellation():
    cancel=Event(); cancel.set()
    with pytest.raises(InterruptedError):
        policy.affordable_prefix([(0,100),(200,300)],500,1200,policy.DecodeBudget(1,1),cancel)


def test_deep_projection_not_repeated(tmp_path,monkeypatch):
    from vnvoice import deep_gap_recovery as deep
    from test_rc660_boundary_recovery import run
    from test_rc659_strategy_dashboard import source
    from test_rc356_deep_recall import Model,row
    original=deep.select_rows; calls=[]
    def counted(rows,a,b,conflicts=None):
        calls.append((a,b)); return original(rows,a,b,conflicts)
    monkeypatch.setattr(deep,'select_rows',counted)
    out=run(source(tmp_path/'a.wav'),Model([[row(.6,1.45,'keep')]]),policy.DecodeBudget(2,10))
    assert [c.text for c in out]==['keep']
    assert calls==[(1000,2000)]
