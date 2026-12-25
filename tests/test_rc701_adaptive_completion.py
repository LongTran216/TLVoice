from vnvoice.subtitle_completion import CompletionRun
from vnvoice.recovery_stop import covers_current_gaps, restore_stop
from vnvoice.completion_checkpoint import _write

def test_empty_first_batch_does_not_skip_unvisited_regions():
    run=CompletionRun(max_target_ms=1000)
    spans=[(0,1000),(2000,3000),(4000,5000)]
    assert run.plan(spans,[],5000)==(((0,1000),),'recover')
    assert run.plan(spans,[],5000)==(((2000,3000),),'recover')
    assert run.plan(spans,[],5000)==((),'budget')

def test_no_global_stop_for_partial_schedule():
    assert not covers_current_gaps([(0,1000)],[(0,1000),(2000,3000)])
    assert not covers_current_gaps([(0,999)],[(0,1000)])
    assert covers_current_gaps([(0,500),(500,1000),(2000,3000)],[(0,1000),(2000,3000)])
    assert not covers_current_gaps([],[(0,1000)])
    assert not covers_current_gaps([(0,1000)],None)

def test_legacy_stop_not_reused(tmp_path):
    key='a'*64
    assert _write(tmp_path,'recovery_stop',key,{'reason':'empty'})
    assert restore_stop(tmp_path,key) is None

def test_continuation_prioritizes_unvisited_after_no_progress():
    run=CompletionRun(max_target_ms=45000)
    first,_=run.plan([(0,100000)],[],100000)
    second,_=run.plan([(0,100000)],[],100000)
    assert sum(b-a for a,b in first)==45000 and first[0][0]==0 and first[-1][1]==45000
    assert sum(b-a for a,b in second)==45000 and second[0][0]==45000 and second[-1][1]==90000
    assert run.plan([(0,100000)],[],100000)==((),'budget')
