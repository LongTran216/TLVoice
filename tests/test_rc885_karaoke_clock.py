import re
import pytest
from vnvoice.karaoke_clock import karaoke_phase, sweep_cursor_end
from vnvoice.video_tools import Cue, write_ass, karaoke_word_durations
from vnvoice.caption_motion import ass_cue_duration

@pytest.mark.parametrize('portrait',[False,True])
def test_quantized_export(tmp_path,portrait):
    text='a international'
    out=write_ass([Cue(1,309,text)],tmp_path/'a.ass',karaoke=True,portrait=portrait)
    d=list(map(int,re.findall(r'\\k(\d+)',out.read_text(encoding='utf-8-sig'))))
    assert sum(d)==29 and d==karaoke_word_durations(text,290)
    assert karaoke_phase(text,290,d[0]*10)==1
    assert karaoke_phase(text,290,d[0]*5)==0.5
    assert karaoke_phase(text,290,290)==2

def test_too_short_plain(tmp_path):
    out=write_ass([Cue(1,39,'a b c')],tmp_path/'a.ass',karaoke=True)
    assert r'\k' not in out.read_text(encoding='utf-8-sig')
    assert karaoke_phase('a b c',20,0) is None

def test_weighted_not_equal():
    d=karaoke_word_durations('a international',1000)
    assert d[0]<50 and karaoke_phase('a international',1000,500)>1
    assert karaoke_phase('a international',1000,-1) is None

def test_utf16():
    assert sweep_cursor_end('x 😀a',2,5,.5)==4
    assert sweep_cursor_end('x 😀a',2,5,.1)==2
    assert sweep_cursor_end('x 😀a',2,5,1)==5

def test_ass_colors(tmp_path):
    text=write_ass([Cue(0,1000,'a b'),Cue(1000,2000,'plain',karaoke=False)],tmp_path/'a.ass',karaoke=True,color='#FFFFFF',highlight_color='#FFD700').read_text(encoding='utf-8-sig')
    assert r'\1c&H00D7FF&\2c&HFFFFFF&' in text

def test_ffmpeg_karaoke_colors(tmp_path):
    import shutil, subprocess
    if not shutil.which('ffmpeg'):
        pytest.skip('FFmpeg unavailable')
    write_ass([Cue(0,2000,'aaaa bbbb',960,540)],tmp_path/'a.ass',karaoke=True,color='#FFFFFF',highlight_color='#FF0000',outline=0,shadow=0,font_size=100)
    def pixels(t):
        data=subprocess.check_output(['ffmpeg','-v','error','-f','lavfi','-i','color=black:s=320x180:r=100:d=2','-vf','ass=a.ass','-ss',str(t),'-frames:v','1','-threads','1','-pix_fmt','rgb24','-f','rawvideo','-'],cwd=tmp_path,timeout=20)
        assert len(data)==320*180*3
        return (sum(r>150 and g<60 and b<60 for r,g,b in zip(data[::3],data[1::3],data[2::3])),sum(min(r,g,b)>150 for r,g,b in zip(data[::3],data[1::3],data[2::3])))
    early=pixels(.2); late=pixels(1.5)
    assert early[0]>0 and early[1]>0 and late[0]>early[0] and late[1]==0
