import pytest
from vnvoice.speaker_acoustic_workspace import build_anchors

def report():
    return {'rows':[dict(row=i,text=str(i),start_ms=i*2000,end_ms=i*2000+1500) for i in range(1,5)]}

def test_anchors():
    a=build_anchors(report(),[(1,'A'),(2,'A'),(3,'B'),(4,'B')]); assert a[0]['text']=='1' and a[3]['identity']=='B'

@pytest.mark.parametrize('selection',[[(1,'A'),(1,'A'),(3,'B'),(4,'B')],[(1,'Nam'),(2,'Nam'),(3,'B'),(4,'B')],[(1,'A'),(2,'A')],[(1,'A'),(2,'A'),(3,'B'),(5,'B')]])
def test_invalid(selection):
    with pytest.raises(ValueError):build_anchors(report(),selection)

def test_empty_review_avoids_decode(tmp_path):
    from vnvoice.speaker_acoustic_workspace import review_project_audio
    from vnvoice.media_integrity import source_signature
    p=tmp_path/'source.mp4'; p.write_bytes(b'test')
    assert review_project_audio(p,source_signature(p),report(),{'suggestions':[]},[])['calls']==0

def test_changed_source(tmp_path):
    from vnvoice.speaker_acoustic_workspace import review_project_audio
    from vnvoice.media_integrity import source_signature
    p=tmp_path/'source.mp4'; p.write_bytes(b'test'); sig=source_signature(p); p.write_bytes(b'changed')
    with pytest.raises(ValueError):review_project_audio(p,sig,report(),{'suggestions':[]},[])
