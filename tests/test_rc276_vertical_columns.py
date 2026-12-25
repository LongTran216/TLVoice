import pytest
from vnvoice.production_caption import (vertical_columns, vertical_caption, vertical_pitch,
    vertical_preview_html, presentation_cues, validate_layout)
from vnvoice.video_tools import Cue, write_ass

POLICY = dict(width_percent=85, max_lines=2, mode='vertical', punctuation=True,
              vertical_max_columns=3, vertical_rows=4, vertical_direction='rtl', vertical_gap=20)

@pytest.mark.parametrize('n,count', [(1,1),(4,1),(5,2),(8,2),(9,3),(12,3),(33,3)])
def test_adaptive_count_and_no_loss(n,count):
    text=''.join(chr(0x4e00+i) for i in range(n))
    columns=vertical_columns(text,POLICY,{})
    assert len(columns)==count
    assert '\n'.join(reversed(columns))==vertical_caption(text)
    assert max(map(lambda x:len(x.splitlines()),columns))-min(map(lambda x:len(x.splitlines()),columns))<=1

def test_order_font_and_limit():
    text='一二三四五六七八九十'
    rtl=vertical_columns(text,POLICY,{})
    assert vertical_columns(text,POLICY|{'vertical_direction':'ltr'},{})==tuple(reversed(rtl))
    assert len(vertical_columns(text,POLICY|{'vertical_max_columns':2},{}))==2
    assert len(vertical_columns(text,POLICY|{'vertical_rows':40},{'font_size':120}))==2
    assert vertical_pitch({},POLICY|{'vertical_gap':60})>vertical_pitch({},POLICY)
    assert vertical_columns('  ',POLICY,{})==()

def test_unicode_and_html():
    text='Tiếng Việt a\u0302\u0301 <&>'
    cols=vertical_columns(text,POLICY,{})
    assert '\n'.join(reversed(cols))==vertical_caption(text)
    html=vertical_preview_html(cols,90)
    assert html.count('<td ')==3 and '&lt;' in html and '&amp;' in html
    assert 'a\u0302\u0301' in html

@pytest.mark.parametrize('bad',[{'vertical_max_columns':4},{'vertical_rows':0},{'vertical_direction':'bad'},{'vertical_gap':101},{'mode':'smart'}])
def test_validation(bad):
    with pytest.raises(ValueError): validate_layout(POLICY|bad)

def test_ass_columns_and_original_cue(tmp_path):
    cue=Cue(100,2200,'ABCDEFGHI',960,540,True,'Nam')
    rows=presentation_cues([cue],POLICY,{'font_size':54})
    assert len(rows)==1 and rows[0].text==cue.text and cue.karaoke
    assert rows[0].speaker=='Nam' and rows[0].start_ms==100 and rows[0].end_ms==2200
    ass=write_ass(rows,tmp_path/'v.ass',karaoke=True).read_text(encoding='utf-8-sig')
    events=[line for line in ass.splitlines() if line.startswith('Dialogue:')]
    assert len(events)==3 and all('0:00:00.10,0:00:02.20' in line for line in events)
    assert all('\\k' not in line for line in events)
    assert events[0].endswith(r'G\NH\NI') and events[-1].endswith(r'A\NB\NC')
    assert r'\pos(960,540)' in events[1]

def test_real_libass_three_columns(tmp_path):
    import shutil, subprocess
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    rows=presentation_cues([Cue(0,2000,'ABCDEFGHI',960,540)], POLICY|{'vertical_gap':100}, {'font_size':100,'outline':0})
    write_ass(rows,tmp_path/'v.ass',font_size=100,outline=0,shadow=0,font_name='DejaVu Sans')
    result=subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=640x360:d=1','-vf','ass=v.ass','-frames:v','1','-threads','1','-f','rawvideo','-pix_fmt','rgb24','-'],cwd=tmp_path,check=True,capture_output=True)
    xs=sorted({i%640 for i,v in enumerate(result.stdout[::3]) if v>100})
    assert xs
    groups=1+sum(b-a>4 for a,b in zip(xs,xs[1:]))
    assert groups==3

def test_ui_paths_and_cached_layout():
    from pathlib import Path
    from vnvoice.production_caption import _vertical_columns
    main=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text()
    assert 'columns=columns, column_pitch=pitch' in main
    assert 'vertical_max_columns=self.video_vertical_columns.currentData()' in main
    assert 'typography_layout.setRowVisible(self.video_vertical_summary, vertical)' in main
    assert "plain=ext != '.ass'" in main
    _vertical_columns.cache_clear()
    vertical_columns('ABCDEF',POLICY,{})
    vertical_columns('ABCDEF',POLICY,{})
    assert _vertical_columns.cache_info().hits==1
