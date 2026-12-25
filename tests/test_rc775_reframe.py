import subprocess, shutil
import pytest
from vnvoice.output_frame import FRAME_FITS, frame_filter, portrait_filter
from vnvoice.long_video_composer import ComposeOptions

@pytest.mark.parametrize('fit,expected',[('cover_10',.1),('cover_40',.4),('cover_60',.6),('cover_90',.9)])
def test_anchor_expression(fit,expected):
    assert f"(iw-ow)*{expected:.2f}" in portrait_filter((720,1280),fit)
    ComposeOptions(width=720,height=1280,fit=fit).validate()

@pytest.mark.parametrize('fit',['cover_-10','cover_101','cover_50','cover_abc','cover_10;null'])
def test_invalid(fit):
    with pytest.raises(ValueError): frame_filter(720,1280,fit)

def test_legacy():
    assert len(FRAME_FITS)==len(set(FRAME_FITS))==13
    assert all(f in FRAME_FITS for f in ('contain','cover','cover_start','cover_end','blur'))

@pytest.mark.parametrize('vertical',[False,True])
def test_actual_pixels(vertical):
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    size='90x320' if vertical else '320x90'
    target=(160,90) if vertical else (90,160)
    gradient='Y' if vertical else 'X'
    src=f'nullsrc=s={size},geq=lum=16+219*{gradient}/319:cb=128:cr=128'
    def pixel(fit):
        raw=subprocess.check_output(['ffmpeg','-v','error','-filter_threads','1','-f','lavfi','-i',src,'-vf',frame_filter(*target,fit),'-frames:v','1','-pix_fmt','gray','-f','rawvideo','-'],timeout=20)
        return raw[target[0]*(target[1]//2)+target[0]//2]
    values=[pixel(f) for f in ('cover_start','cover_10','cover_40','cover','cover_60','cover_90','cover_end')]
    assert all(a<b for a,b in zip(values,values[1:])), values
