from vnvoice.job_manager import JobStore
from vnvoice.task_supervisor import TaskSupervisor

def test_completed_is_atomic(tmp_path):
    store=JobStore(tmp_path/'jobs.sqlite')
    sup=TaskSupervisor(store)
    job=sup.submit('test', {}, lambda ctx,payload: ctx.checkpoint({'step':1},0.5))
    row=sup.wait(job, 5)
    assert row['state']=='completed'
    assert row['progress']==1.0

def test_atomic_transition_without_supervisor(tmp_path):
    store=JobStore(tmp_path/'jobs.sqlite')
    job=store.create('test', {})
    for state in ('validating','running','finalizing','completed'):
        store.transition(job,state)
    assert store.get(job)['progress']==1.0
