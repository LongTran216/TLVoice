import time
from vnvoice.job_manager import JobStore
from vnvoice.task_supervisor import TaskSupervisor
from vnvoice.timing_precision import compare_speech_intervals, shift_cues
from vnvoice.video_tools import Cue

def test_timing_early_and_non_destructive():
    cues = [Cue(850, 2100, 'Xin chào')]
    result = compare_speech_intervals(cues, [(1100, 2100)], tolerance_ms=100)
    assert result['findings'][0].kind == 'early'
    assert result['median_start_absolute_error_ms'] == 250
    changed = shift_cues(cues, 250)
    assert changed[0].start_ms == 1100 and cues[0].start_ms == 850

def test_supervisor_completion(tmp_path):
    store = JobStore(tmp_path / 'jobs.db')
    sup = TaskSupervisor(store)
    def work(ctx, payload):
        ctx.checkpoint({'part': 1}, 0.5)
    jid = sup.submit('test', {}, work)
    for _ in range(100):
        if store.get(jid)['state'] in ('completed', 'failed'):
            break
        time.sleep(0.01)
    row = store.get(jid)
    assert row['state'] == 'completed', row['error']
    assert row['progress'] == 1

def test_supervisor_failure(tmp_path):
    store = JobStore(tmp_path / 'jobs.db')
    sup = TaskSupervisor(store)
    def fail(ctx, payload):
        raise RuntimeError('expected')
    jid = sup.submit('test', {}, fail)
    for _ in range(100):
        if store.get(jid)['state'] == 'failed':
            break
        time.sleep(0.01)
    assert store.get(jid)['state'] == 'failed'
    assert store.get(jid)['progress'] < 1
