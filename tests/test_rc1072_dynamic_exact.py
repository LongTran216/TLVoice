import numpy as np
from vnvoice.dynamic_visual import read_group
from vnvoice.video_ocr import ExactFrameCache

def test_dynamic_exact_comparison_once(monkeypatch):
    a=np.arange(64,dtype=np.uint8).reshape(8,8)
    images=[a,a.copy(),a+1]
    original=np.array_equal
    calls=[]
    def counted(x,y):
        calls.append(1)
        return original(x,y)
    monkeypatch.setattr(np,'array_equal',counted)
    reader=lambda img: ('text',.99)
    cache=ExactFrameCache(reader)
    assert read_group(list(enumerate(images)),reader,cache)==[(0,'text',.99,False),(1,'text',.99,False),(2,'text',.99,True)]
    assert len(calls)==1
    assert cache.calls==1
