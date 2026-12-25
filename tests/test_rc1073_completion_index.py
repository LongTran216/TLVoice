from types import SimpleNamespace as S
from random import Random
from vnvoice.subtitle_completion import CompletionRun
from vnvoice.speech_first import union


def test_index_equivalent_random():
    rng=Random(1073)
    for _ in range(300):
        targets=tuple((i*1000,i*1000+500) for i in range(rng.randint(1,12)))
        blocked=[]
        for _ in range(rng.randint(0,40)):
            a=rng.randrange(0,targets[-1][1]+100); blocked.append((a,a+rng.randint(1,600)))
        expected=[(a,b) for a,b in targets if not any(a<y and x<b for x,y in blocked)]
        if any(not any(a<=x and y<=b for a,b in targets) for x,y in blocked): expected=[]
        run=CompletionRun(); run.last_windows=targets
        run.record_result(S(recovery_attempt_complete=True),unresolved=[S(start_ms=a,end_ms=b) for a,b in blocked])
        assert run.confirmed_attempted==union(expected)
        assert run.incomplete_batches==int(len(expected)!=len(targets))


def test_touching_and_invalid():
    run=CompletionRun(); run.last_windows=((0,100),(100,200))
    run.record_result(S(recovery_attempt_complete=True),unresolved=[S(start_ms=100,end_ms=150)])
    assert run.confirmed_attempted==[(0,100)]
    run.record_result(S(recovery_attempt_complete=True),unresolved=[S(start_ms=1,end_ms=1)])
    assert run.confirmed_attempted==[(0,100)]
    assert run.incomplete_batches==2
