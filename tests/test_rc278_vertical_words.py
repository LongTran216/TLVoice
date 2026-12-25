from pathlib import Path
import pytest
from vnvoice.production_caption import vertical_units, vertical_plan, presentation_cues, validate_layout, vertical_preview_html
from vnvoice.video_tools import Cue, write_ass
P=dict(width_percent=85,max_lines=2,mode='vertical',punctuation=True,vertical_max_columns=3,vertical_rows=4,vertical_direction='rtl',vertical_gap=20,vertical_auto_fit=True,vertical_height_percent=88,vertical_unit='auto')
@pytest.mark.parametrize('text,expected',[('Công Cha Như Núi Thái Sơn',('Công','Cha','Như','Núi','Thái','Sơn')),('天地玄黃',tuple('天地玄黃')),('你好 Việt Nam',('你','好','Việt','Nam')),('a\u0302\u0301b  cha,',('a\u0302\u0301b','cha,')),('  ',())])
def test_units(text,expected):
    assert vertical_units(text)==expected

def test_columns_and_width(tmp_path):
    text='Công cha như núi Thái Sơn nghĩa mẹ như nước trong nguồn chảy ra'
    plan=vertical_plan(text,P,{'font_size':54})
    assert len(plan.columns)==3
    assert ' '.join(' '.join(c.splitlines()) for c in reversed(plan.columns))==text
    assert 54*3 < plan.pitch < 54*5
    cue=Cue(100,2200,text,960,540)
    row=presentation_cues([cue],P,{'font_size':54})[0]
    assert row.text==text and row.columns==plan.columns and row.x==960
    ass=write_ass([row],tmp_path/'v.ass').read_text(encoding='utf-8-sig')
    assert 'Công\\Ncha' in ass and 'C\\Nô' not in ass
    assert 'Công<br/>cha' in vertical_preview_html(row.columns,row.pitch)

def test_legacy_and_validation():
    assert vertical_units('Cha','character')==tuple('Cha')
    assert vertical_units('你好 Việt','word')==('你好','Việt')
    assert validate_layout(P)==P
    with pytest.raises(ValueError): validate_layout(P|{'vertical_unit':'bad'})

def test_gui_structure():
    s=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text()
    assert 'fields.addWidget(position_toggle); fields.addWidget(position_panel)' in s
    assert 'subtitle_layout.addWidget(position_toggle)' not in s
    assert 'typography_layout.addRow(vertical_hint)' not in s
    assert 'vertical_unit=self.video_vertical_unit.currentData()' in s
    assert 'self.video_vertical_summary.setToolTip(detail)' in s

def test_real_render_words(tmp_path):
    import shutil, subprocess
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    style=dict(font_size=100,outline=0,shadow=0,font_name='DejaVu Sans')
    row=presentation_cues([Cue(0,2000,'Công Cha Như Núi',960,540)],P|{'vertical_max_columns':1},style)[0]
    assert row.columns==('Công\nCha\nNhư\nNúi',)
    write_ass([row],tmp_path/'word.ass',**style)
    r=subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=640x360:d=1','-vf','ass=word.ass','-frames:v','1','-threads','1','-f','rawvideo','-pix_fmt','rgb24','-'],cwd=tmp_path,check=True,capture_output=True)
    pts=[(i%640,i//640) for i,v in enumerate(r.stdout[::3]) if v>100]
    assert pts and max(x for x,y in pts)-min(x for x,y in pts)>60
