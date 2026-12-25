import shutil, subprocess
from pathlib import Path
import pytest
from vnvoice.caption_surface import SURFACES, ass_surface, surface_padding
from vnvoice.video_tools import Cue, write_ass, read_subtitles

@pytest.mark.parametrize('mode',SURFACES)
def test_roundtrip(tmp_path,mode):
    cue=Cue(100,2100,'Xin chào Việt Nam',900,850,True,'Nam')
    p=write_ass([cue],tmp_path/'a.ass',surface=mode,motion='spring',karaoke_effect='sweep')
    assert read_subtitles(p)==[cue]
    assert p.read_text(encoding='utf-8-sig').count('Dialogue:')==1
    assert surface_padding(mode,3,1)>=20
    assert ass_surface(mode,3,1,'#55CCFF') in p.read_text(encoding='utf-8-sig')

def test_invalid_preserves_output(tmp_path):
    p=write_ass([Cue(0,1000,'hello')],tmp_path/'a.ass'); old=p.read_bytes()
    for kwargs in ({'surface':'bad'},{'surface':'neon','surface_color':'bad'}):
        with pytest.raises(ValueError): write_ass([],p,**kwargs)
        assert p.read_bytes()==old

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='ffmpeg unavailable')
def test_render_surfaces(tmp_path):
    frames=[]
    for mode in SURFACES:
        write_ass([Cue(0,2000,'VNVoice',960,540)],tmp_path/'a.ass',font_size=100,surface=mode)
        p=subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=gray:s=640x360:d=1','-vf','ass=a.ass','-frames:v','1','-threads','1','-f','rawvideo','-pix_fmt','rgb24','-'],cwd=tmp_path,check=True,capture_output=True)
        assert len(p.stdout)==640*360*3
        frames.append(p.stdout)
    assert len(set(frames))==len(SURFACES)

def test_ui_wiring():
    s=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    assert 'surface=self.video_surface.currentData()' in s
    assert "self.video_surface.currentData(), caption_color(self.video_surface_color.text(), '#55CCFF')," in s
    assert 'surface_padding(self.video_surface.currentData()' in s
