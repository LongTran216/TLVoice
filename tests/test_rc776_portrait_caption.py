import pytest
from vnvoice.portrait_caption import safe_horizontal_caption, LEFT, RIGHT, TOP, BOTTOM
from vnvoice.video_tools import Cue, write_ass

@pytest.mark.parametrize('motion',['none','drift','rise','spring'])
@pytest.mark.parametrize('x,y',[(0,0),(608,1080),(304,970)])
def test_anchor_inside_region(motion,x,y):
    xx,yy=safe_horizontal_caption('Một câu thoại',x,y,54,3,1,motion,100,1000)
    assert LEFT<xx<RIGHT and TOP<yy<BOTTOM

def test_portrait_and_landscape(tmp_path):
    cue=Cue(0,1000,'Một câu thoại',960,970)
    a=write_ass([cue],tmp_path/'a.ass',portrait=True).read_text(encoding='utf-8-sig')
    b=write_ass([cue],tmp_path/'b.ass').read_text(encoding='utf-8-sig')
    assert ',36,92,0,,' in a and ',0,0,0,,' in b
    assert r'\pos(960,970)' in b and cue.y==970
    assert cue.text in a.replace(r'\N', ' ') and cue.text in b

def test_long_text_kept(tmp_path):
    text='Một câu thoại dài '*20
    a=write_ass([Cue(0,1000,text)],tmp_path/'a.ass',portrait=True,karaoke=True).read_text(encoding='utf-8-sig')
    assert a.count('thoại')==20 and r'\k' in a

def test_render_caption_pixels(tmp_path):
    import shutil, subprocess
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    for i,(x,y) in enumerate([(0,0),(1920,1080),(960,970)]):
        p=write_ass([Cue(0,1000,'Hello world',x,y)],tmp_path/f'{i}.ass',portrait=True)
        raw=subprocess.check_output(['ffmpeg','-v','error','-f','lavfi','-i','color=black:s=608x1080:r=1','-vf',f'ass={p.name}','-frames:v','1','-pix_fmt','gray','-f','rawvideo','-'],cwd=tmp_path,timeout=20)
        points=[(j%608,j//608) for j,v in enumerate(raw) if v>100]
        assert points and min(x for x,y in points)>=LEFT and max(x for x,y in points)<=RIGHT
        assert min(y for x,y in points)>=TOP and max(y for x,y in points)<=BOTTOM
