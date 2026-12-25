from vnvoice.visual_character_preview import candidates, thumbnails
from test_rc528_av_fusion import fixture
from vnvoice.visual_speaker_fusion import fuse


def test_only_accepted_track():
    a,v=fixture()
    for f in v['bursts'][0]['frames']:
        f['faces'][0]['box']=[.1,.1,.2,.2]; f['faces'][1]['box']=[.2,.2,.7,.7]
    c=candidates(fuse(a,v),v)
    assert len(c)==1 and c[0]['box']==[.1,.1,.2,.2]
    assert c[0]['row']==1


def test_ambiguous_no_preview():
    a,v=fixture((3.,2.8)); assert candidates(fuse(a,v),v)==[]


def test_invalid_box_no_preview():
    a,v=fixture()
    for f in v['bursts'][0]['frames']: f['faces'][0]['box']=[.9,0,.5,.5]
    assert candidates(fuse(a,v),v)==[]


def test_empty_no_decoder():
    assert thumbnails('missing',[])=={}


def test_thumbnail_timestamp(monkeypatch):
    import pytest
    cv2=pytest.importorskip('cv2'); import numpy as np
    class Cap:
        def isOpened(self): return True
        def set(self,prop,ms): self.ms=ms; return True
        def read(self): return True,np.zeros((200,200,3),dtype=np.uint8)
        def get(self,prop): return self.ms+(20 if self.ms==80 else 0)
        def release(self): pass
    monkeypatch.setattr(cv2,'VideoCapture',lambda _:Cap())
    items=[dict(label='A',row=1,ms=40,box=[0,0,.5,.5]),dict(label='B',row=2,ms=80,box=[0,0,.5,.5])]
    out=thumbnails('video',items)
    assert set(out)=={'A'} and out['A']['jpeg'].startswith(b'\xff\xd8')
