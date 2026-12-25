import shutil, subprocess
import pytest
from vnvoice.output_frame import frame_filter
from vnvoice.long_video_composer import ComposeOptions, compose_long_video
from vnvoice.video_tools import render_video
from vnvoice.media_integrity import probe_video

@pytest.fixture(scope='module')
def media(tmp_path_factory):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg unavailable')
    p=tmp_path_factory.mktemp('vertical_layout')
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=red:s=320x180:r=15,drawbox=x=160:y=0:w=160:h=180:color=blue:t=fill','-t','1','-c:v','libx264',str(p/'v.mp4')],check=True,timeout=20)
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440','-t','2',str(p/'a.wav')],check=True,timeout=20)
    return p

@pytest.mark.parametrize('fit,channel',[('cover_start',0),('cover_end',2)])
def test_anchor(media,fit,channel):
    raw=subprocess.check_output(['ffmpeg','-v','error','-filter_threads','1','-i',str(media/'v.mp4'),'-vf',frame_filter(90,160,fit),'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'],timeout=20)
    pixel=raw[(80*90+45)*3:][:3]
    assert pixel[channel]>200 and pixel[2-channel]<40

def test_blur_composer(media):
    p=media; r=compose_long_video([p/'v.mp4'],p/'a.wav',p/'blur.mp4',ComposeOptions(width=720,height=1280,fps=15,fit='blur'))
    m=probe_video(r['path']); assert (m['width'],m['height'])==(720,1280) and abs(m['duration']-2)<.25

def test_blur_dub(media):
    p=media; out=p/'dub.mp4'; render_video(str(p/'v.mp4'),str(out),narration=str(p/'a.wav'),output_frame=(720,1280),frame_fit='blur',preview_seconds=.5)
    m=probe_video(out); assert (m['width'],m['height'])==(720,1280)
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(out),'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'],timeout=20)
    assert max(raw[360*3:361*3])>50


def test_blur_subtitle_preview(media):
    from vnvoice.video_tools import Cue
    from vnvoice.render_snapshot import render_with_snapshot
    p=media; out=p/'subtitle.mp4'
    render_with_snapshot(render_video,str(p/'v.mp4'),str(out),cues=[Cue(0,400,'Test')],narration=str(p/'a.wav'),output_frame=(720,1280),frame_fit='blur',preview_seconds=.5)
    m=probe_video(out); assert (m['width'],m['height'])==(720,1280) and m['audio_streams']==1
