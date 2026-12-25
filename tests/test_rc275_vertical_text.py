from vnvoice.production_caption import vertical_caption, presentation_cues, presentation_style, validate_layout
from vnvoice.video_tools import Cue, write_ass, read_subtitles

POLICY=dict(width_percent=85,max_lines=2,mode='vertical',punctuation=True)

def test_vertical_vietnamese_and_chinese():
    assert vertical_caption('Tiếng Việt') == 'T\ni\nế\nn\ng\n\u00a0\nV\ni\nệ\nt'
    assert vertical_caption('你好') == '你\n好'
    assert vertical_caption('a\u0302\u0301b') == 'a\u0302\u0301\nb'
    assert vertical_caption('  \n') == ''

def test_vertical_presentation_preserves_source(tmp_path):
    cue=Cue(100,2100,'你好',x=400,y=600,karaoke=True)
    rows=presentation_cues([cue],validate_layout(POLICY),{})
    assert rows[0].text=='你\n好' and not rows[0].karaoke
    assert (rows[0].x,rows[0].y,rows[0].start_ms,rows[0].end_ms)==(400,600,100,2100)
    assert cue.text=='你好' and cue.karaoke
    p=write_ass(rows,tmp_path/'v.ass',**presentation_style(POLICY,{'karaoke':True}))
    assert r'你\N好' in p.read_text(encoding='utf-8-sig')
    assert read_subtitles(p)[0].text=='你\n好'

def test_style_no_mutation():
    style={'karaoke':True,'font_size':32}
    assert presentation_style(POLICY,style)=={'karaoke':False,'font_size':32}
    assert style['karaoke']
    assert presentation_style({},style)==style

def test_ffmpeg_vertical_ink_extent(tmp_path):
    import shutil, subprocess, pytest
    if not shutil.which('ffmpeg'):
        pytest.skip('FFmpeg unavailable')
    def bounds(cue):
        write_ass([cue],tmp_path/'v.ass',font_size=100,outline=0,shadow=0,font_name='DejaVu Sans')
        p=subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=640x360:d=1','-vf','ass=v.ass','-frames:v','1','-threads','1','-f','rawvideo','-pix_fmt','rgb24','-'],cwd=tmp_path,check=True,capture_output=True)
        pixels=[(i%640,i//640) for i,v in enumerate(p.stdout[::3]) if v>100]
        assert pixels
        return max(x for x,y in pixels)-min(x for x,y in pixels),max(y for x,y in pixels)-min(y for x,y in pixels)
    cue=Cue(0,2000,'ABC',960,540)
    w,h=bounds(cue)
    vw,vh=bounds(presentation_cues([cue],POLICY,{})[0])
    assert w>h and vh>vw and vh>h

def test_ui_and_batch_paths():
    from pathlib import Path
    root=Path(__file__).parents[1]/'src/vnvoice'
    main=(root/'main.py').read_text()
    assert "addItem('Chữ dọc · từ trên xuống dưới', 'vertical')" in main
    assert "plain=ext != '.ass'" in main and 'plain=True' in main
    assert 'presentation_style(caption_layout, config.subtitle_style)' in (root/'autonomous.py').read_text()
