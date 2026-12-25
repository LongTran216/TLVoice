import numpy as np
from vnvoice import video_ocr as m

def test_script_verification_even_high_confidence():
    reader=m.verify_reader(lambda _:('RANDOM',.99),lambda _:('你好世界',.92),language='chi_sim')
    assert reader(0)==('你好世界',.79)
    assert reader.batch([0])==[('你好世界',.79)]

def test_nonfinite_primary():
    reader=m.verify_reader(lambda _:('你好',float('nan')),lambda _:('你好',.9))
    assert reader(0)==('你好',0.)

def test_preview_crosscheck_batched(monkeypatch):
    monkeypatch.setattr(m,'probe',lambda _: (10,10,1))
    monkeypatch.setattr(m,'frames',lambda *a,**k: ((i,np.full((2,2),i,dtype=np.uint8)) for i in range(3)))
    monkeypatch.setattr(m,'rapid_reader',lambda _:lambda img:('RANDOM',.99))
    class Secondary:
        def batch(self,images,cancel=None):
            assert len(images)==3
            return [('你好世界',.92)]*3
    monkeypatch.setattr(m,'tesseract_reader',lambda *a:Secondary())
    result=m.preview_ocr('x',0,fractions=(0,0,1,1),language='chi_sim',engine='rapid',crosscheck=True)
    assert [r['text'] for r in result]==['你好世界']*3
    assert [r['time_ms'] for r in result]==[0,250,500]


def test_wrong_script_unconfirmed_is_reviewable():
    reader=m.verify_reader(lambda _: ("RANDOM",.99),lambda _: ("RANDOM",.99),language="chi_sim")
    assert reader(0)==("RANDOM",.49)
    assert m.ocr_quality_warning([dict(text="RANDOM",confidence=.99)],"chi_sim")
