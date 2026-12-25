from types import SimpleNamespace as NS
import pytest
import shutil, subprocess
from vnvoice.frame_preview_geometry import decoded_display_size, blur_thumbnail_size, preview_geometry
from vnvoice.output_frame import frame_filter
from vnvoice.live_frame import surface_rect

def size(w,h):
    return NS(width=lambda:w,height=lambda:h)

@pytest.mark.parametrize('native,expected',[(size(960,540),(960,540)),(size(540,960),(540,960)),(size(0,0),(720,576)),(size(float('nan'),10),(720,576)),(None,(720,576))])
def test_native_display_geometry(native,expected):
    image=size(720,576)
    output=NS(nativeSize=lambda:native) if native is not None else None
    assert decoded_display_size(image,output)==expected
    crop,dest=preview_geometry(expected,(720,1280),'cover')
    x,y,w,h=surface_rect(expected,(720,1280),'cover')
    assert (-x/w,-y/h,1/w,1/h)==pytest.approx(crop)

@pytest.mark.parametrize('target,expected',[((1920,1080),(24,14)),((1080,1920),(14,24)),((720,720),(24,24)),((4000,500),(24,3))])
def test_blur_thumbnail(target,expected):
    assert blur_thumbnail_size(target)==expected
    assert max(expected)<=24

@pytest.mark.parametrize('sar,display', [('2/1',(320,90)),('1/2',(80,90))])
@pytest.mark.parametrize('fit',['cover_start','cover','cover_end','contain','blur'])
def test_sar_actual_ffmpeg(sar,display,fit):
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    tw,th=90,160
    # Constant bright source for contain/blur bounds; horizontal gradient for cover.
    src=f'nullsrc=s=160x90,geq=lum=16+219*X/159:cb=128:cr=128,setsar={sar}' if fit.startswith('cover') else f'color=c=white:s=160x90,setsar={sar}'
    raw=subprocess.check_output(['ffmpeg','-v','error','-filter_threads','1','-filter_complex_threads','1','-f','lavfi','-i',src,'-vf',frame_filter(tw,th,fit),'-frames:v','1','-pix_fmt','gray','-f','rawvideo','-'],timeout=20)
    assert len(raw)==tw*th
    crop,dest=preview_geometry(display,(tw,th),fit)
    if fit.startswith('cover'):
        assert abs(raw[tw*(th//2)+tw//2]-(crop[0]+crop[2]/2)*255)<=6
    elif fit=='contain':
        bright=[y for y in range(th) if raw[y*tw+tw//2]>200]
        assert abs(len(bright)-dest[3]*th)<=3
    else:
        assert min(raw)>220
