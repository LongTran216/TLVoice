from pathlib import Path
import pytest
from vnvoice.production_caption import vertical_plan, validate_layout, presentation_cues, vertical_caption
from vnvoice.video_tools import Cue, write_ass

POLICY = dict(width_percent=85,max_lines=2,mode='vertical',punctuation=True,vertical_max_columns=3,vertical_rows=12,vertical_direction='rtl',vertical_gap=20,vertical_auto_fit=True,vertical_height_percent=80)

@pytest.mark.parametrize('change',[{'vertical_auto_fit':1},{'vertical_height_percent':29},{'vertical_height_percent':101}])
def test_invalid(change):
    with pytest.raises(ValueError): validate_layout(POLICY|change)

def test_fit_and_legacy():
    text='ABCDEFGHIJKLMNO'*3
    style={'font_size':100}
    plan=vertical_plan(text,POLICY,style)
    old=vertical_plan(text,POLICY|{'vertical_auto_fit':False},style)
    assert plan.columns==old.columns and len(plan.columns)==3
    assert 16<=plan.font_size<100 and not plan.overflow and old.overflow
    assert '\n'.join(reversed(plan.columns))==vertical_caption(text)
    assert plan.height<=864 and plan.pitch<old.pitch
    assert vertical_plan('ABC',POLICY,style).font_size==100
    assert vertical_plan(' ',POLICY,style).columns==()

def test_overflow_no_loss():
    plan=vertical_plan('A'*500,POLICY,{'font_size':100})
    assert plan.font_size==16 and plan.overflow
    assert sum(len(c.splitlines()) for c in plan.columns)==500

def test_export_font_and_position(tmp_path):
    cue=Cue(100,2000,'ABC'*15,960,540,False,'Nam')
    style={'font_size':100}
    plan=vertical_plan(cue.text,POLICY,style)
    fitted=presentation_cues([cue],POLICY,style)[0]
    assert fitted.fitted_font_size==plan.font_size and fitted.pitch==plan.pitch
    assert (fitted.text,fitted.x,fitted.y,fitted.start_ms,fitted.end_ms,fitted.speaker)==(cue.text,960,540,100,2000,'Nam')
    out=write_ass([fitted],tmp_path/'fit.ass',**style).read_text(encoding='utf-8-sig')
    assert out.count(r'\fs'+str(plan.font_size))==3
    assert r'\pos(960,540)' in out

def test_real_render_fit(tmp_path):
    import shutil, subprocess
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    cue=Cue(0,2000,'ABC'*15,960,540)
    style={'font_size':100,'outline':0,'shadow':0,'font_name':'DejaVu Sans'}
    def extent(auto):
        rows=presentation_cues([cue],POLICY|{'vertical_auto_fit':auto},style)
        write_ass(rows,tmp_path/'fit.ass',**style)
        p=subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=640x360:d=1','-vf','ass=fit.ass','-frames:v','1','-threads','1','-f','rawvideo','-pix_fmt','rgb24','-'],cwd=tmp_path,check=True,capture_output=True)
        ys=[i//640 for i,v in enumerate(p.stdout[::3]) if v>100]
        assert ys
        return max(ys)-min(ys)
    assert extent(True)<extent(False)

def test_ui_wiring():
    main=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text()
    assert 'font.setPixelSize(max(1,round(fitted_size*frame_scale)))' in main
    assert 'vertical_auto_fit=self.video_vertical_fit.isChecked()' in main
    assert 'width, height = plan.width, plan.height' in main
    assert "'rc277_safe_guides'" in main
    assert 'anchor_grid.addWidget' not in main
