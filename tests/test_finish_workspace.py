import pytest
from vnvoice.timed_regions import parse_regions, region_filter
from vnvoice.video_tools import Cue
from vnvoice import video_mixer

def test_step_keyframes():
    rows=parse_regions('key,0,10,10,30,20\nkey,1,50,40,20,20\nkey,2,60,40,20,20')
    assert rows==[(10,10,30,20,0,1),(50,40,20,20,1,2)]
    assert 'gte(t,0.000000)*lt(t,1.000000)' in region_filter(rows,160,120,2)

@pytest.mark.parametrize('text',['key,0,1,1,2,2','key,1,1,1,2,2\nkey,0,1,1,2,2','key,nan,1,1,2,2\nkey,2,1,1,2,2','key,1,1,1,2,2\n1,1,2,2,1,2'])
def test_invalid_keyframes(text):
    with pytest.raises(ValueError): parse_regions(text)

def test_preview_snapshot_and_cleanup(tmp_path,monkeypatch):
    from pathlib import Path
    seen=[]
    def fake(v,o,**kw):
        p=Path(kw['subtitle_ass']); assert 'Edited caption' in p.read_text(encoding='utf-8-sig'); assert kw['burn_subtitles']; seen.append(p); return str(o)
    monkeypatch.setattr(video_mixer,'render_mixed_video',fake)
    out=tmp_path/'out.mp4'
    assert video_mixer.render_mixed_preview('video',out,cues=[Cue(0,1000,'Edited caption')],narration='voice')==str(out)
    assert not seen[0].exists()
