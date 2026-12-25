import pytest
from vnvoice.production_caption import presentation_cues, vertical_preview_html, validate_layout
from vnvoice.video_tools import Cue, write_ass
P=dict(width_percent=85,max_lines=2,mode='vertical',punctuation=True,vertical_max_columns=3,vertical_rows=4,vertical_direction='rtl',vertical_gap=20,vertical_auto_fit=True,vertical_height_percent=88,vertical_unit='auto')
@pytest.mark.parametrize('align,tag', [('top',8),('middle',5),('bottom',2)])
def test_alignment(tmp_path,align,tag):
    cue=Cue(100,2000,'Công cha như núi Thái Sơn nghĩa mẹ như',960,540)
    row=presentation_cues([cue],P|{'vertical_align':align},{'font_size':54})[0]
    assert row.text==cue.text and row.y==540 and row.start_ms==100
    assert row.column_align==align
    assert f'valign="{align}"' in vertical_preview_html(row.columns,row.pitch,align)
    ass=write_ass([row],tmp_path/'test.ass').read_text(encoding='utf-8-sig')
    assert ass.count(r'\an'+str(tag))==len(row.columns)
    y=540+({'top':-1,'middle':0,'bottom':1}[align])*round(row.column_height/2)
    assert f',{y})' in ass

def test_legacy():
    assert validate_layout(P)==P
    assert presentation_cues([Cue(0,1000,'abc')],P,{})[0].column_align=='middle'
    with pytest.raises(ValueError): validate_layout(P|{'vertical_align':'bad'})

@pytest.mark.parametrize('align', ['top','bottom'])
def test_real_render_alignment(tmp_path,align):
    import shutil, subprocess
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    style=dict(font_size=100,outline=0,shadow=0,font_name='DejaVu Sans')
    row=presentation_cues([Cue(0,2000,'A A A A A',960,540)],P|{'vertical_align':align},style)[0]
    assert len(row.columns)==2
    write_ass([row],tmp_path/'a.ass',**style)
    p=subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=640x360:d=1','-vf','ass=a.ass','-frames:v','1','-threads','1','-f','rawvideo','-pix_fmt','rgb24','-'],cwd=tmp_path,check=True,capture_output=True)
    left=[i//640 for i,v in enumerate(p.stdout[::3]) if v>100 and i%640<320]
    right=[i//640 for i,v in enumerate(p.stdout[::3]) if v>100 and i%640>=320]
    assert left and right
    edge=min if align=='top' else max
    assert abs(edge(left)-edge(right))<=3
