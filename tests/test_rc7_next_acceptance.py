import pytest
from vnvoice.speaker_acceptance import diarization_error
from vnvoice.roi_tracking import boxes_from_tsv
from vnvoice.live_mix import LiveMix

def seg(a,b,s): return dict(start_ms=a,end_ms=b,speaker=s)

def test_der_overlap():
    r=[seg(0,1000,'a'),seg(500,1000,'b')]
    p=[seg(0,750,'a'),seg(750,1250,'c')]
    out=diarization_error(r,p)
    assert out['reference_speaker_ms']==1500
    assert out['missed_ms']==500
    assert out['false_alarm_ms']==250
    assert out['confusion_ms']==250
    assert out['der']==pytest.approx(2/3)

def test_der_duplicates_and_invalid():
    assert diarization_error([seg(0,100,'a'),seg(0,100,'a')],[seg(0,100,'a')])['der']==0
    assert diarization_error([], [seg(0,100,'a')])['der'] is None
    with pytest.raises(ValueError): diarization_error([seg(0,float('inf'),'a')],[])

def test_multiline():
    raw=b'5\t1\t1\t1\t1\t1\t10\t20\t50\t10\t90\tfirst\n5\t1\t1\t1\t2\t1\t15\t32\t40\t10\t80\tsecond\n5\t1\t1\t1\t3\t1\t10\t80\t50\t10\t90\tnoise'
    assert boxes_from_tsv(raw,100,100)==(10,20,50,22)

def test_sync_reentrant_and_reset():
    mix=LiveMix.__new__(LiveMix); mix.enabled=True; mix._syncing=False
    calls=[]
    def sync(force):
        calls.append(force); mix.sync(); raise RuntimeError('test')
    mix._sync_impl=sync
    with pytest.raises(RuntimeError): mix.sync(force_seek=True)
    assert calls==[True] and not mix._syncing

def test_shared_admission(tmp_path):
    from vnvoice.gui_task_runtime import gui_task_scope, TaskBusy
    with gui_task_scope('GUI',tmp_path):
        with pytest.raises(TaskBusy):
            with gui_task_scope('API',tmp_path): pytest.fail('overlap')
    with gui_task_scope('API',tmp_path): pass
