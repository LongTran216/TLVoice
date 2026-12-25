import json
import numpy as np
import pytest
from vnvoice import video_ocr as m


def test_consensus_tie_preserves_first():
    rows=m.build_cues([(0,'hello world',.9),(1,'hello  world',.9)],4,1)
    assert rows[0]['text']=='hello world'


def test_checkpoint_reuse_builds_once(tmp_path,monkeypatch):
    source=tmp_path/'video';source.write_bytes(b'video')
    monkeypatch.setattr(m,'probe',lambda _: (100,100,1))
    monkeypatch.setattr(m,'frames',lambda *a,**k: ((i,np.ones((4,4),dtype=np.uint8)) for i in range(4)))
    args=dict(reader=lambda img:('hello',.99),checkpoint_dir=tmp_path/'cp')
    first=m.extract_video_ocr(source,**args)
    original=m.build_cues; calls=[]
    def counted(*a,**k):
        calls.append(1);return original(*a,**k)
    monkeypatch.setattr(m,'build_cues',counted)
    assert m.extract_video_ocr(source,**args)==first
    assert len(calls)==1
    from pathlib import Path
    Path(first['checkpoint']).write_text('['*2000+'0'+']'*2000)
    assert m.extract_video_ocr(source,**args)==first

@pytest.mark.parametrize('value',[True,10**400,float('inf')])
def test_bad_confidence(tmp_path,value):
    p=tmp_path/'checkpoint.json';p.write_text(json.dumps(dict(samples=[[0,'hello',value]],calls=1,complete=True)))
    with pytest.raises(ValueError):m.load_checkpoint(p,4)
