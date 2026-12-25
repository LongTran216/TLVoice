import pytest
from vnvoice.visual_speech_probe import plan,scan

def test_merge_and_bound():
    assert plan([(0,1000),(500,1500),(4000,4500)])==([250,750,1250,4250],4)
    times,total=plan([(0,1000000000)],limit=3)
    assert total==2000000 and len(times)==3 and times[-1]>600000000

def test_short_intervals_and_empty():
    assert plan([(100,110)])==([109],1)
    assert plan([])==([],0)
    with pytest.raises(ValueError): plan([(1,0)])

def test_presence_is_not_speaker():
    out=scan([(0,1500)],lambda ms:(object(),ms),lambda f:0)
    assert all(x['status']=='no_face_detected' and x['face_count']==0 for x in out['frames'])
    assert 'not active speaker' in out['scope']

def test_timestamp_and_missing():
    out=scan([(0,1500)],lambda ms:(None,None) if ms==250 else (object(),ms+200),lambda f:pytest.fail('must not detect'))
    assert [x['status'] for x in out['frames']]==['unavailable','timestamp_mismatch','timestamp_mismatch']

def test_cancel():
    calls=[]
    def detect(f): calls.append(1); return 1
    out=scan([(0,1500)],lambda ms:(object(),ms),detect,cancel=lambda:bool(calls))
    assert out['cancelled'] and out['completed']==0 and len(calls)==1

def test_invalid_count():
    with pytest.raises(ValueError): scan([(0,500)],lambda ms:(object(),ms),lambda f:-1)
