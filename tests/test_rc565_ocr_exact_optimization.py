import numpy as np
import pytest
from vnvoice import video_ocr as m

@pytest.mark.parametrize('value',[0,1,127,254,255])
def test_flat_exact_only(value):
    a=np.full((64,128),value,np.uint8)
    assert m.ExactFrameCache.is_flat(a)
    a[32,64]=(value+1)%256
    assert not m.ExactFrameCache.is_flat(a)
    assert not m.ExactFrameCache.is_flat(a[:,::2])


def test_balanced_flat_skip_keeps_single_frame_and_counts(monkeypatch,tmp_path):
    source=tmp_path/'clip'; source.write_bytes(b'video')
    model=tmp_path/'tesseract';model.write_bytes(b'model')
    monkeypatch.setattr('vnvoice.ocr_setup.ready_runtime',lambda *a:(str(model),None))
    monkeypatch.setattr(m,'probe',lambda _: (128,64,2))
    images=[np.full((64,128),v,np.uint8) for v in range(8)]
    images[3][32,64]=200
    seen=[]
    class Reader:
        def batch(self,images,cancel=None):
            seen.extend(images)
            return [('SHORT',.99) if im.min()!=im.max() else ('',0.) for im in images]
        def __call__(self,im):return self.batch([im])[0]
    monkeypatch.setattr(m,'tesseract_reader',lambda *a:Reader())
    def frames(*args,**kwargs):yield from enumerate(images)
    monkeypatch.setattr(m,'frames',frames)
    result=m.extract_video_ocr(source,language='eng',checkpoint_dir=tmp_path/'cp')
    assert result['samples']==8 and result['calls']==1 and len(seen)==1
    assert [(x['start_ms'],x['end_ms'],x['text']) for x in result['rows']]==[(750,1000,'SHORT')]
    assert m.extract_video_ocr(source,language='eng',checkpoint_dir=tmp_path/'cp')==result
    assert len(seen)==1


def test_prefetch_reports_only_evaluated_keys():
    class Reader:
        def batch(self,images,cancel=None):return [('x',.99)]*len(images)
    c=m.ExactFrameCache(Reader(),capacity=4);c.skip_flat=True
    a=np.zeros((8,8),np.uint8);b=a.copy();b[0,0]=1
    evaluated=set()
    assert c.prefetch([a,b,b],evaluated_keys=evaluated)==1
    assert evaluated=={c.key(b)} and c.calls==1 and c.flat_skips==1
    evaluated.clear();assert c.prefetch([a,b],evaluated_keys=evaluated)==0 and not evaluated
