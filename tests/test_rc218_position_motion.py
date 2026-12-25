import shutil
import subprocess
import pytest
from vnvoice.caption_motion import position_keyframes, position_at, ass_position
from vnvoice.video_tools import Cue, write_ass, read_subtitles

@pytest.mark.parametrize('mode', ['rise','drift'])
@pytest.mark.parametrize('xy', [(0,0),(960,540),(1920,1080)])
def test_position_keys(mode,xy):
    keys=position_keyframes(mode,2000,*xy)
    assert keys[-1][1:]==xy
    for t,x,y in keys:
        assert 0<=x<=1920 and 0<=y<=1080
        assert position_at(mode,2000,t,*xy)==pytest.approx((x,y))
    assert position_at(mode,2000,1000,*xy)==xy
    assert ass_position(mode,200,*xy)==f'\\pos({xy[0]},{xy[1]})'
    assert ass_position(mode,2000,*xy,0)==f'\\pos({xy[0]},{xy[1]})'

@pytest.mark.parametrize('mode',['rise','drift'])
def test_roundtrip_and_render(tmp_path,mode):
    cue=Cue(0,2000,'VNVoice',960,540,False,'Nam')
    p=write_ass([cue],tmp_path/'motion.ass',motion=mode,surface='depth')
    assert read_subtitles(p)==[cue]
    assert r'\move(' in p.read_text(encoding='utf-8-sig')
    assert r'\pos(' not in p.read_text(encoding='utf-8-sig')
    if not shutil.which('ffmpeg'): pytest.skip('ffmpeg unavailable')
    write_ass([cue],tmp_path/'plain.ass',surface='depth')
    def frame(name,t):
        return subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=320x180:r=100:d=2','-vf',f'ass={name}.ass','-ss',str(t),'-frames:v','1','-threads','1','-f','rawvideo','-pix_fmt','rgb24','-'],cwd=tmp_path,check=True,capture_output=True).stdout
    assert frame('motion',.2)!=frame('plain',.2)
    assert frame('motion',.8)==frame('plain',.8)
