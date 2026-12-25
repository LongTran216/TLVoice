from pathlib import Path
import shutil
import subprocess
import pytest
from vnvoice.caption_motion import ass_cue_bounds, ass_cue_duration, ass_motion
from vnvoice.video_tools import Cue, write_ass

@pytest.mark.parametrize('start,end,expected',[(1,309,(10,300)),(10,310,(10,310)),(101,2109,(110,2100)),(101,109,(110,100))])
def test_ass_clock(start,end,expected):
    assert ass_cue_bounds(start,end)==expected
    assert ass_cue_duration(start,end)==max(0,expected[1]-expected[0])

@pytest.mark.parametrize('portrait',[False,True])
def test_export_motion_quantized(tmp_path,portrait):
    path=write_ass([Cue(1,309,'Hello',960,540)],tmp_path/'a.ass',motion='spring',portrait=portrait)
    assert r'\t(' not in path.read_text(encoding='utf-8-sig')
    assert ass_motion('spring',ass_cue_duration(1,309))==''
    path=write_ass([Cue(1,319,'Hello',960,540)],path,motion='spring',portrait=portrait)
    assert ass_motion('spring',300) in path.read_text(encoding='utf-8-sig')

def test_regular_font_policy():
    root=Path(__file__).resolve().parents[1]/'src/vnvoice'
    for file in ('production_caption.py','frame_preview_dialog.py'):
        assert 'font.setBold(False)' in (root/file).read_text()
    s=(root/'main.py').read_text()
    assert 'font.setBold(False)  # Match the regular-weight ASS export style.' in s
    assert 'motion_start, motion_end = ass_cue_bounds(start, end)' in s

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg unavailable')
def test_ffmpeg_short_motion_matches_plain(tmp_path):
    cue=Cue(1,309,'Hello',960,540)
    for name,motion in [('motion','spring'),('plain','none')]:
        write_ass([cue],tmp_path/f'{name}.ass',motion=motion)
    def frame(name):
        return subprocess.check_output(['ffmpeg','-v','error','-f','lavfi','-i','color=black:s=320x180:r=100:d=0.5','-vf',f'ass={name}.ass','-ss','0.05','-frames:v','1','-threads','1','-pix_fmt','gray','-f','rawvideo','-'],cwd=tmp_path,timeout=20)
    a,b=frame('motion'),frame('plain')
    assert len(a)==320*180 and max(a)>100 and a==b
