import pytest
from vnvoice.production_caption import vertical_plan, presentation_cues, vertical_preview_html, vertical_columns, validate_layout
from vnvoice.typography_preset import save_preset, load_preset
from vnvoice.video_tools import Cue, write_ass
P=dict(width_percent=85,max_lines=2,mode='vertical',punctuation=True,vertical_max_columns=3,vertical_rows=4,vertical_direction='rtl',vertical_gap=20,vertical_auto_fit=False,vertical_height_percent=88,vertical_unit='auto',vertical_align='top',vertical_row_gap=50,vertical_break='punctuation')
S=dict(font_size=54,outline=3,shadow=1,motion_strength=100,color='#FFFFFF',outline_color='#000000',highlight_color='#FFD700',surface_color='#55CCFF',motion='none',surface='none',karaoke_effect='step',karaoke=False,font_name='Arial')

def test_punctuation_preserves_units():
    text='Công cha, như núi Thái Sơn nghĩa mẹ như nước'
    cols=vertical_columns(text,P,S)
    assert ' '.join(' '.join(c.splitlines()) for c in reversed(cols))==text
    assert cols[-1].endswith('cha,')

@pytest.mark.parametrize('align',['top','middle','bottom'])
def test_gap_render(tmp_path,align):
    layout=P|{'vertical_align':align,'vertical_max_columns':1}
    plan=vertical_plan('Công Cha Như',layout,S)
    assert plan.row_step==108
    assert plan.height>vertical_plan('Công Cha Như',layout|{'vertical_row_gap':0},S).height
    cue=presentation_cues([Cue(100,2000,'Công Cha Như',960,540)],layout,S)[0]
    assert cue.text=='Công Cha Như' and cue.y==540
    ass=write_ass([cue],tmp_path/'test.ass',**S).read_text(encoding='utf-8-sig')
    assert all(f'\\pos(960,{y})' in ass for y in (432,540,648))
    assert 'line-height:108px' in vertical_preview_html(cue.columns,cue.pitch,align,cue.row_step)

@pytest.mark.parametrize('key,val',[('vertical_row_gap',101),('vertical_row_gap',True),('vertical_break','bad')])
def test_invalid(key,val):
    with pytest.raises(ValueError): validate_layout(P|{key:val})

def test_preset_roundtrip_and_invalid(tmp_path):
    path=tmp_path/'mẫu.json'; data={'schema':1,'style':S,'layout':P}
    save_preset(path,data); assert load_preset(path)==data
    with pytest.raises(ValueError): save_preset(path,data|{'style':S|{'font_size':500}})
    assert load_preset(path)==data
    path.write_bytes(b'x'*65537)
    with pytest.raises(ValueError): load_preset(path)

def test_real_gap(tmp_path):
    import shutil,subprocess
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    style=S|{'font_name':'DejaVu Sans','font_size':80,'outline':0,'shadow':0}
    spans=[]
    for gap in (20,100):
        cue=presentation_cues([Cue(0,2000,'A A A',960,540)],P|{'vertical_max_columns':1,'vertical_row_gap':gap},style)[0]
        write_ass([cue],tmp_path/'gap.ass',**style)
        raw=subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=640x360:d=1','-vf','ass=gap.ass','-frames:v','1','-threads','1','-f','rawvideo','-pix_fmt','rgb24','-'],cwd=tmp_path,check=True,capture_output=True).stdout
        ys=[i//640 for i,v in enumerate(raw[::3]) if v>100]
        assert ys; spans.append(max(ys)-min(ys))
    assert spans[1]>spans[0]+25
