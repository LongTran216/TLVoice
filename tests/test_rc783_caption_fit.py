import re
import pytest
from vnvoice.portrait_caption import portrait_fit
from vnvoice.video_tools import Cue, write_ass, karaoke_word_durations
from vnvoice.frame_preview_geometry import project_caption_position

@pytest.mark.parametrize('surface',['none','neon','depth'])
def test_fit_shared(tmp_path,surface):
    text='Một câu thoại dài cần hiển thị đầy đủ. '*12
    style=dict(font_size=100,surface=surface)
    wrapped,size,overflow=portrait_fit(text,style,2000)
    assert 16<=size<100 and not overflow
    assert wrapped.split()==text.split()
    ass=write_ass([Cue(0,2000,text,960,970)],tmp_path/'a.ass',portrait=True,**style).read_text(encoding='utf-8-sig')
    assert rf'\fs{size}' in ass
    x,y=project_caption_position(960,970,(720,1280),text,style,2000)
    assert rf'\pos({round(x*608)},{round(y*1080)})' in ass

def test_short_unchanged():
    assert portrait_fit('Hello',dict(font_size=54))==('Hello',54,False)

def test_unfit_token_preserved():
    text='超'*200
    assert portrait_fit(text)==(text,16,True)

def test_karaoke(tmp_path):
    text='Một câu thoại dài '*30
    ass=write_ass([Cue(0,2000,text)],tmp_path/'a.ass',portrait=True,karaoke=True,font_size=100).read_text(encoding='utf-8-sig')
    assert list(map(int,re.findall(r'\\k(\d+)',ass)))==karaoke_word_durations(text,2000)

def test_render_fitted_pixels(tmp_path):
    import shutil, subprocess
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    from vnvoice.portrait_caption import LEFT, RIGHT, TOP, BOTTOM
    text='Hello world this is a long caption for a vertical video. '*5
    p=write_ass([Cue(0,2000,text,960,970)],tmp_path/'fit.ass',portrait=True,font_size=100)
    assert r'\fs' in p.read_text(encoding='utf-8-sig')
    raw=subprocess.check_output(['ffmpeg','-v','error','-f','lavfi','-i','color=black:s=608x1080:r=1','-vf','ass=fit.ass','-frames:v','1','-pix_fmt','gray','-f','rawvideo','-'],cwd=tmp_path,timeout=20)
    points=[(j%608,j//608) for j,v in enumerate(raw) if v>100]
    assert points and min(x for x,y in points)>=LEFT and max(x for x,y in points)<=RIGHT
    assert min(y for x,y in points)>=TOP and max(y for x,y in points)<=BOTTOM
