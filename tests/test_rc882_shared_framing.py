import ast
from pathlib import Path
import pytest
from vnvoice.output_frame import FRAME_FITS, crop_anchor, frame_filter
from vnvoice.frame_preview_geometry import preview_geometry, next_portrait_frame

@pytest.mark.parametrize('fit',[f for f in FRAME_FITS if f.startswith('cover')])
def test_shared_anchor(fit):
    anchor=crop_anchor(fit)
    crop,_=preview_geometry((1920,1080),(720,1280),fit)
    assert crop[0]==pytest.approx((1-crop[2])*anchor)
    assert f"(iw-ow)*{anchor:.2f}" in frame_filter(720,1280,fit)

@pytest.mark.parametrize('remembered,expected',[(None,(720,1280)),((1080,1920),(1080,1920)),([720,1280],(720,1280)),((1,2),(720,1280))])
def test_portrait_toggle(remembered,expected):
    assert next_portrait_frame(None,remembered)==expected
    assert next_portrait_frame(expected,remembered) is None

def test_static_canvas_uses_original_dimensions():
    path=Path(__file__).parents[1]/'src/vnvoice/frame_preview_dialog.py'
    source=path.read_text(); ast.parse(source)
    assert 'dims=self.source_size' in source
    assert 'caption,source_size=source)' in source

@pytest.mark.parametrize('source,target,axis',[((320,90),(90,160),'X'),((90,320),(160,90),'Y')])
@pytest.mark.parametrize('fit',[f for f in FRAME_FITS if f.startswith('cover')])
def test_rendered_crop_center_matches_preview(source,target,axis,fit):
    import shutil, subprocess
    if not shutil.which('ffmpeg'):
        pytest.skip('FFmpeg unavailable')
    sw,sh=source; tw,th=target
    src=f'nullsrc=s={sw}x{sh},geq=lum=16+219*{axis}/319:cb=128:cr=128'
    raw=subprocess.check_output(['ffmpeg','-v','error','-filter_threads','1','-f','lavfi','-i',src,'-vf',frame_filter(tw,th,fit),'-frames:v','1','-pix_fmt','gray','-f','rawvideo','-'],timeout=20)
    crop,_=preview_geometry(source,target,fit)
    expected=(crop[0]+crop[2]/2 if axis=='X' else crop[1]+crop[3]/2)*255
    observed=raw[tw*(th//2)+tw//2]
    # Pixel sampling and even chroma alignment cause minor rounding differences.
    assert abs(observed-expected)<=4, (fit,observed,expected)
