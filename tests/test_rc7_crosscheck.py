import numpy as np
from vnvoice.video_ocr import verify_reader, cached_window, ExactFrameCache

def test_crosscheck_only_uncertain():
    calls=[]
    secondary=lambda img:(calls.append(1) or ('hello',.99))
    assert verify_reader(lambda x:('yes',.95),secondary)(None)==('yes',.95)
    assert not calls
    assert verify_reader(lambda x:('',0),secondary)(None)==('hello',.84)
    assert verify_reader(lambda x:('wrong',.8),secondary)(None)==('wrong',.79)
    assert verify_reader(lambda x:('hello',.7),secondary)(None)==('hello',.7)

def test_refinement_batch_order():
    class Reader:
        def __call__(self,img): raise AssertionError('unexpected single call')
        def batch(self,images,cancel=None): return [(str(int(x[0,0])),.99) for x in images]
    reader=Reader(); cache=ExactFrameCache(reader)
    stream=((i,np.full((2,2),i%3,dtype=np.uint8)) for i in range(19))
    assert list(cached_window(stream,reader,cache))==[(i,str(i%3),.99) for i in range(19)]
    assert cache.calls==3
