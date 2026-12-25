import threading
import pytest
from vnvoice.video_ocr import hybrid_match
from vnvoice.video_tools import Cue

def test_dense_ambiguity():
    rows=[dict(start_ms=0,end_ms=1000,text='hello world',review=False) for _ in range(200)]
    speech=[Cue(0,1000,'hello world') for _ in range(200)]
    assert hybrid_match(rows,speech)==(speech,{})

def test_right_ambiguity():
    rows=[dict(start_ms=0,end_ms=1000,text='hello world',review=False)]
    speech=[Cue(0,1000,'hello worlx'),Cue(0,1000,'hello world')]
    assert hybrid_match(rows,speech)==(speech,{})

def test_empty_cancel():
    event=threading.Event(); event.set()
    with pytest.raises(InterruptedError): hybrid_match([],[],cancel=event)
