import shutil, subprocess
import pytest
from vnvoice.output_frame import portrait_filter
from vnvoice.video_tools import Cue, write_ass, render_video
from vnvoice.render_snapshot import render_with_snapshot
from vnvoice.media_integrity import probe_video
from vnvoice.long_video_composer import ComposeOptions, compose_long_video
from vnvoice.video_mixer import render_mixed_video

@pytest.fixture(scope='module')
def sources(tmp_path_factory):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg unavailable')
    p=tmp_path_factory.mktemp('portrait')
    for args in [('-f','lavfi','-i','color=white:size=320x180:rate=15','-t','2','-c:v','libx264',str(p/'v.mp4')),('-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','3',str(p/'a.wav'))]:
        subprocess.run(['ffmpeg','-v','error','-y',*args],check=True,timeout=30)
    return p

@pytest.mark.parametrize('fit',['contain','cover'])
def test_dub_portrait(sources,fit):
    p=sources; out=p/(fit+'.mp4')
    render_with_snapshot(render_video,str(p/'v.mp4'),str(out),cues=[Cue(0,800,'Test')],narration=str(p/'a.wav'),output_frame=(720,1280),frame_fit=fit,preview_seconds=1)
    m=probe_video(out); assert (m['width'],m['height'])==(720,1280) and m['audio_streams']==1 and abs(m['duration']-1)<.25
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(out),'-frames:v','1','-pix_fmt','gray','-f','rawvideo','-'])
    assert raw[360]>200 if fit=='cover' else raw[360]<30

def test_composer_portrait(sources):
    p=sources; r=compose_long_video([p/'v.mp4'],p/'a.wav',p/'composer.mp4',ComposeOptions(width=720,height=1280,fps=15))
    m=probe_video(r['path']); assert (m['width'],m['height'])==(720,1280) and abs(m['duration']-3)<.25

def test_mixer_portrait(sources):
    p=sources; out=p/'mix.mp4'; render_mixed_video(str(p/'v.mp4'),str(out),narration=str(p/'a.wav'),output_frame=(1080,1920),preview_seconds=1,normalize=False)
    m=probe_video(out); assert (m['width'],m['height'])==(1080,1920) and abs(m['duration']-1)<.25

def test_ass_portrait(tmp_path):
    p=write_ass([Cue(0,1000,'Text')],tmp_path/'p.ass',portrait=True); text=p.read_text(encoding='utf-8-sig'); assert 'PlayResX: 608' in text and r'\pos(304,793)' in text

def test_invalid_frame():
    with pytest.raises(ValueError): portrait_filter((1280,720))
    with pytest.raises(ValueError): portrait_filter((720,1280),'bad')
