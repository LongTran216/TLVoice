import pytest
from vnvoice.live_mix import preview_gains,needs_seek
from vnvoice.roi_tracking import boxes_from_tsv
from vnvoice.quality_acceptance import evaluate
from vnvoice.gui_task_runtime import gui_task_scope
from vnvoice.job_manager import JobStore

def test_mix_relative_gain():
    assert preview_gains({'a':2,'b':1,'c':0})==pytest.approx({'a':2/3,'b':1/3,'c':0})
    assert not needs_seek(1000,1150) and needs_seek(1000,1200)

def test_ocr_boxes():
    rows=b'5\t1\t1\t1\t1\t1\t10\t20\t30\t10\t90\tfirst\n5\t1\t1\t1\t1\t2\t45\t20\t20\t10\t80\tsecond\n5\t1\t1\t1\t2\t1\t0\t0\t100\t50\t10\tnoise'
    assert boxes_from_tsv(rows,100,100)==(10,20,55,10)
    assert boxes_from_tsv(b'',100,100) is None

def test_quality_missing_extra():
    r=dict(start_ms=100,end_ms=500,text='abc',speaker='A')
    p=dict(start_ms=50,end_ms=500,text='abd',speaker='A')
    out=evaluate([{'reference':r,'prediction':p},{'reference':r,'prediction':None},{'reference':None,'prediction':p}])
    assert out['cer_including_unpaired']==pytest.approx(7/6)
    assert out['missed']==out['extra']==1 and out['max_early_ms']==50

def test_gui_audit(tmp_path):
    with gui_task_scope('test',tmp_path):pass
    with pytest.raises(InterruptedError):
        with gui_task_scope('cancel',tmp_path):raise InterruptedError('cancel')
    with pytest.raises(ValueError):
        with gui_task_scope('fail',tmp_path):raise ValueError('secret')
    rows=JobStore(tmp_path/'gui_tasks.sqlite3').list()
    assert {r['state'] for r in rows}=={'completed','cancelled','failed'}
    assert all('secret' not in r['error'] for r in rows)
