import pytest
from vnvoice import video_ocr as m
from vnvoice.ocr_timing import refine_rows


def row(a,b,text='hello'):
    return dict(start_ms=a,end_ms=b,text=text,confidence=.98,count=2,review=False)


def test_completed_timing_checkpoint_skips_reader_and_decode(tmp_path,monkeypatch):
    cp=str(tmp_path/'coarse.json')
    rows=[row(500,1500)]
    def window(start,length,rate):
        for t in range(round(start*1000),round((start+length)*1000),20):
            yield t,'hello' if 420<=t<1420 else '',.99
    expected,_=refine_rows(rows,2,4,window,native_pts=True,checkpoint=cp+'.timing.json')
    monkeypatch.setattr(m,'extract_video_ocr',lambda *a,**k:dict(rows=rows,duration=2,fps=4,roi=(0,0,4,4),checkpoint=cp))
    def unexpected(*a,**k): raise AssertionError('unexpected model or decode')
    monkeypatch.setattr(m,'rapid_reader',unexpected)
    monkeypatch.setattr(m,'frames',unexpected)
    result=m.recognize_visual('unused',engine='rapid',refine_timing=True)
    assert result['rows']==expected
    assert result['timing_refinement']['resumed']==2
    assert result['timing_refinement']['calls']==0
    assert not result['timing_refinement']['reader_loaded_for_refinement']


def test_no_internal_boundary_skips_reader(monkeypatch):
    monkeypatch.setattr(m,'extract_video_ocr',lambda *a,**k:dict(rows=[row(0,2000)],duration=2,fps=4,roi=(0,0,4,4),checkpoint=None))
    monkeypatch.setattr(m,'tesseract_reader',lambda *a,**k:pytest.fail('unneeded OCR reader'))
    result=m.recognize_visual('unused',refine_timing=True)
    assert result['timing_refinement']['boundaries']==0
    assert result['timing_refinement']['calls']==0


def test_uncached_boundary_loads_once(monkeypatch):
    import numpy as np
    calls=[]
    monkeypatch.setattr(m,'extract_video_ocr',lambda *a,**k:dict(rows=[row(500,1500)],duration=2,fps=4,roi=(0,0,4,4),checkpoint=None))
    def reader(*a,**k):
        calls.append(1)
        return lambda img: ('hello',.99) if img.max() else ('',0.)
    monkeypatch.setattr(m,'rapid_reader',reader)
    def frames(*a,**k):
        for t in range(round(k['start']*1000),round((k['start']+k['length'])*1000),20):
            yield t,np.full((4,4),255 if 420<=t<1420 else 0,dtype=np.uint8)
    monkeypatch.setattr(m,'frames',frames)
    result=m.recognize_visual('unused',engine='rapid',refine_timing=True)
    assert len(calls)==1
    assert result['timing_refinement']['refined']==2
    assert result['timing_refinement']['reader_loaded_for_refinement']
