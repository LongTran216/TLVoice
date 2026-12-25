import numpy as np
import pytest
from vnvoice.video_tools import Cue, write_ass
from vnvoice.production_caption import vertical_plan, presentation_cues, validate_layout, vertical_preview_html
from test_rc280_typography_presets import P, S


def test_signed_spacing():
    text='Công cha như núi Thái Sơn nghĩa mẹ như nước trong nguồn'
    base=vertical_plan(text,P|{'vertical_gap':0,'vertical_row_gap':0},S)
    layout=P|{'vertical_gap':-50,'vertical_row_gap':-40}
    assert validate_layout(layout)==layout
    plan=vertical_plan(text,layout,S)
    assert plan.pitch <= base.pitch*.51
    assert plan.row_step == round(S['font_size']*1.1)
    assert plan.height < base.height
    assert sorted(' '.join(' '.join(c.splitlines()) for c in plan.columns).split()) == sorted(text.split())
    assert f'line-height:{plan.row_step}px' in vertical_preview_html(plan.columns,plan.pitch,row_step=plan.row_step)

@pytest.mark.parametrize('key,value',[('vertical_gap',-51),('vertical_row_gap',-71)])
def test_signed_range(key,value):
    with pytest.raises(ValueError): validate_layout(P|{key:value})

def test_actual_compact_render(tmp_path):
    import shutil, subprocess
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    style=S|{'font_name':'DejaVu Sans','font_size':80,'outline':0,'shadow':0}
    spans=[]
    for gap in (20,-40):
        cue=presentation_cues([Cue(0,2000,'Công Cha Như',960,540)],P|{'vertical_max_columns':1,'vertical_row_gap':gap},style)[0]
        write_ass([cue],tmp_path/'gap.ass',**style)
        raw=subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=640x360:d=1','-vf','ass=gap.ass','-frames:v','1','-threads','1','-f','rawvideo','-pix_fmt','rgb24','-'],cwd=tmp_path,check=True,capture_output=True).stdout
        ys=np.flatnonzero(np.frombuffer(raw,dtype=np.uint8)[::3]>100)//640
        spans.append(int(ys.max()-ys.min()))
    assert spans[0] > spans[1]+20, spans


