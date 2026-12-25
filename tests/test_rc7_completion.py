import pytest
from vnvoice.ocr_removal_bridge import suggest_schedule
from vnvoice.video_tools import Cue

def test_schedule():
    rows=[dict(start_ms=0,end_ms=1000,text='a',review=False),dict(start_ms=1000,end_ms=2000,text='b',review=False),dict(start_ms=2500,end_ms=3000,text='c',review=True)]
    assert suggest_schedule(rows,(0,50,100,50),100,100,3)==[(1,50,98,49,0,2)]

def test_schedule_empty():
    with pytest.raises(ValueError): suggest_schedule([], (1,1,10,10),100,100,3)

