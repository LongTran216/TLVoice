from vnvoice import resource_runtime as rr
from vnvoice.job_manager import JobStore
from vnvoice.task_supervisor import TaskSupervisor
from vnvoice.video_ocr import cached_window, ExactFrameCache
import numpy as np

def test_memory_pressure(monkeypatch):
    monkeypatch.setattr(rr,'memory_snapshot',lambda:{'available': 1024**3})
    assert rr.cpu_budget()==1

def test_observer_does_not_interrupt(tmp_path):
    p=tmp_path/'jobs.db'; s=JobStore(p); j=s.create('test',{})
    s.transition(j,'validating'); s.transition(j,'running')
    assert JobStore(p,recover_on_open=False).get(j)['state']=='running'

def test_final_checkpoint_preserved(tmp_path):
    s=JobStore(tmp_path/'jobs.db'); runner=TaskSupervisor(s)
    def op(ctx,payload): ctx.checkpoint({'chunk': 3},.5); return True
    j=runner.submit('test',{},op,lambda *args:True)
    assert runner.wait(j,5)['checkpoint']=={'chunk':3,'output_verified':True}

def test_refinement_iterator():
    reader=lambda img: ('a',.9)
    assert list(cached_window(iter([(0,np.zeros((2,2)))]),reader,ExactFrameCache(reader)))==[(0,'a',.9)]
