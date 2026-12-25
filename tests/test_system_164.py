import pytest
from vnvoice.autonomous import validate_cues
from vnvoice.video_tools import Cue
from vnvoice.subtitle_ai import translate_cues
from vnvoice.production_runtime import ProjectLock

def test_translation_preserves_metadata():
    c=Cue(11,199,'你好',100,200,True,'Lan')
    assert translate_cues([c],'zh','zh') == [c]

@pytest.mark.parametrize('cue',[Cue(-1,100,'a'),Cue(100,100,'a'),Cue(100,1200,'a')])
def test_invalid_timing(cue):
    with pytest.raises(ValueError): validate_cues([cue],1000)

def test_lock_does_not_grow(tmp_path):
    p=tmp_path/'lock'
    for _ in range(10):
        lock=ProjectLock(p); lock.acquire(); lock.release()
    assert p.stat().st_size==1

def test_auto_soft_preview(monkeypatch):
    from vnvoice import subtitle_removal as r
    from types import SimpleNamespace
    monkeypatch.setattr(r,'analyze_subtitle_source',lambda _: {'recommended_mode':'soft'})
    monkeypatch.setattr(r,'require_executable',lambda _: 'ffmpeg')
    monkeypatch.setattr(r.subprocess,'run',lambda *a,**k: SimpleNamespace(returncode=0,stdout=b'png'))
    assert r.preview_ffmpeg_comparison('source',mode='auto')==(b'png',b'png')
