import pytest
from vnvoice.portrait_caption import portrait_fit,safe_bounds
from vnvoice.frame_preview_geometry import caption_guide,project_caption_position
from vnvoice.video_tools import Cue,write_ass

@pytest.mark.parametrize('preset',['social','balanced','wide'])
@pytest.mark.parametrize('auto',[True,False])
def test_shared_policy(tmp_path,preset,auto):
    text='Một câu thoại dài cần hiển thị đầy đủ. '*12
    style=dict(font_size=100,portrait_auto_fit=auto,portrait_safe_preset=preset)
    wrapped,size,overflow=portrait_fit(text,style)
    assert wrapped.split()==text.split()
    assert (size<100 and not overflow) if auto else (size==100 and overflow)
    ass=write_ass([Cue(0,2000,text,960,970)],tmp_path/'a.ass',portrait=True,**style).read_text(encoding='utf-8-sig')
    left,right,top,bottom=safe_bounds(preset)
    assert f',{left},{608-right},0,,' in ass
    assert (rf'\fs{size}' in ass) == auto
    x,y=project_caption_position(960,970,(720,1280),text,style)
    assert rf'\pos({round(x*608)},{round(y*1080)})' in ass
    assert caption_guide(preset)==(left/608,top/1080,(right-left)/608,(bottom-top)/1080)

def test_default_compatible():
    text='Hello world '*20
    assert portrait_fit(text)==portrait_fit(text,dict(portrait_auto_fit=True,portrait_safe_preset='social'))

def test_bad_preset():
    with pytest.raises(ValueError): portrait_fit('hello',dict(portrait_safe_preset='bad'))

def test_landscape_unchanged(tmp_path):
    cue=[Cue(0,2000,'Hello',960,970)]
    a=write_ass(cue,tmp_path/'a.ass').read_bytes()
    b=write_ass(cue,tmp_path/'b.ass',portrait_auto_fit=False,portrait_safe_preset='wide').read_bytes()
    assert a==b

@pytest.mark.parametrize('preset',['balanced','wide'])
def test_render_safe_pixels(tmp_path,preset):
    import shutil, subprocess
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    write_ass([Cue(0,2000,'Hello world',960,1080)],tmp_path/'a.ass',portrait=True,portrait_safe_preset=preset,portrait_auto_fit=False)
    raw=subprocess.check_output(['ffmpeg','-v','error','-f','lavfi','-i','color=black:s=608x1080:r=1','-vf','ass=a.ass','-frames:v','1','-pix_fmt','gray','-f','rawvideo','-'],cwd=tmp_path,timeout=20)
    points=[(j%608,j//608) for j,v in enumerate(raw) if v>100]
    left,right,top,bottom=safe_bounds(preset)
    assert points and min(x for x,y in points)>=left and max(x for x,y in points)<=right
    assert min(y for x,y in points)>=top and max(y for x,y in points)<=bottom
