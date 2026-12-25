import shutil, subprocess
from pathlib import Path
import pytest
from vnvoice.caption_motion import MOTIONS, ANCHORS, keyframes, motion_at, ass_motion, anchor_position
from vnvoice.video_tools import Cue, write_ass, read_subtitles

@pytest.mark.parametrize('mode', MOTIONS)
@pytest.mark.parametrize('duration', [150,300,1100,2500])
def test_motion_bounded(mode,duration):
    frames=keyframes(mode,duration,80)
    assert frames[0][0]==0 and frames[-1][0]<=duration
    assert all(a[0]<b[0] for a,b in zip(frames,frames[1:]))
    for t,s,o in frames:
        assert 0.78<=s/100<=1.12 and 0<=o<=100
        assert motion_at(mode,duration,t,80)==pytest.approx((s/100,o/100))
    assert ass_motion(mode,duration,0)==''
    if duration<300: assert ass_motion(mode,duration)==''

@pytest.mark.parametrize('height',[1080,3413.33,810])
@pytest.mark.parametrize('anchor',[k for k in ANCHORS if k!='manual'])
def test_anchor_safe(anchor,height):
    x,y=anchor_position(anchor,600,100,height,6)
    y=y*height/1080
    assert x-336 >= 1920*.06-1 and x+336<=1920*.94+1
    assert y-56>=height*.06-2 and y+56<=height*.94+2

def test_export_preserves_source_and_combines_karaoke(tmp_path):
    cue=Cue(100,2100,'Xin chào Việt Nam',900,850,True,'Nam')
    p=write_ass([cue],tmp_path/'a.ass',motion='spring',motion_strength=80,karaoke_effect='sweep')
    assert read_subtitles(p)==[cue]
    text=p.read_text(encoding='utf-8-sig')
    assert r'\pos(900,850)' in text and r'\t(' in text and r'\kf' in text
    with pytest.raises(ValueError): write_ass([cue],p,motion='bad')
    assert read_subtitles(p)==[cue]

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='ffmpeg unavailable')
def test_real_libass_motion(tmp_path):
    cue=Cue(0,2000,'VNVoice',960,540)
    write_ass([cue],tmp_path/'motion.ass',motion='spring')
    write_ass([cue],tmp_path/'plain.ass')
    def frame(name,t):
        p=subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=320x180:r=100:d=2','-vf',f'ass={name}.ass','-ss',str(t),'-frames:v','1','-threads','1','-f','rawvideo','-pix_fmt','rgb24','-'],cwd=tmp_path,check=True,capture_output=True)
        assert len(p.stdout)==320*180*3
        return p.stdout
    assert frame('motion',.1)!=frame('plain',.1)
    assert frame('motion',.8)==frame('plain',.8)

def test_ui_wires_preview_and_export():
    s=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    assert 'motion_at(self.video_motion.currentData()' in s
    assert 'motion=self.video_motion.currentData()' in s
    assert 'self._video_apply_position(safe_only=True)' in s
    assert 'self.video_position_anchor' not in s
