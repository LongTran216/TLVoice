import threading
import pytest
from vnvoice.video_ocr import hybrid_match
from vnvoice.video_tools import Cue

def test_boundary_collision():
    speech=[Cue(0,1000,'hello world')]
    rows=[dict(start_ms=950,end_ms=1950,text='hello worlx',review=False)]
    assert hybrid_match(rows,speech)==(speech,{})

def test_cancel():
    event=threading.Event(); event.set()
    with pytest.raises(InterruptedError):
        hybrid_match([], [Cue(0,1000,'hello world')],cancel=event)

def test_overlap_and_metadata():
    speech=[Cue(0,1000,'hello worlx',speaker='A')]
    rows=[dict(start_ms=100,end_ms=900,text='hello world',review=False)]
    out,links=hybrid_match(rows,speech)
    assert links=={0:0} and out[0].speaker=='A' and out[0].start_ms==0 and out[0].end_ms==1000
