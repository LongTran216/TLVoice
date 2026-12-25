import shutil
import subprocess
from threading import Event
import pytest
from vnvoice.video_mixer import render_mixed_video
from vnvoice.video_tools import probe_media_duration_ms
from vnvoice.task_runtime import TaskCancelled

@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'), reason='FFmpeg required')
def test_real_video_mix(tmp_path):
    video, voice, music, out = [tmp_path/x for x in ('source.mp4','voice.wav','music.wav','out.mp4')]
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=160x120:r=25:d=2','-f','lavfi','-i','sine=frequency=220:duration=2','-c:v','libx264','-c:a','aac',str(video)],check=True)
    for path,d in [(voice,1),(music,3)]:
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',f'sine=frequency=440:duration={d}',str(path)],check=True)
    events=[]
    render_mixed_video(str(video),str(out),narration=str(voice),music=str(music), progress=lambda *x:events.append(x))
    assert abs(probe_media_duration_ms(str(out))-2000)<=250
    assert events[-1][0]==100
    assert not list(tmp_path.glob('.video-mix-*'))
    subprocess.run(['ffmpeg','-v','error','-i',str(out),'-map','0:a:0','-f','null','-'],check=True)

def test_cancel_and_source_protection(tmp_path):
    video=tmp_path/'source.mp4'; out=tmp_path/'out.mp4'; voice=tmp_path/'voice.wav'
    video.write_bytes(b'video'); out.write_bytes(b'old')
    e=Event(); e.set()
    with pytest.raises(TaskCancelled): render_mixed_video(video,out,narration=voice,stop_event=e)
    assert out.read_bytes()==b'old'
    with pytest.raises(ValueError): render_mixed_video(video,video,narration=voice)
    assert video.read_bytes()==b'video'

@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'), reason='FFmpeg required')
def test_silent_source_video(tmp_path):
    v,b,o=[tmp_path/x for x in ('silent.mp4','voice.wav','out.mp4')]
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=160x120:r=25:d=2','-c:v','libx264',str(v)],check=True)
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=2',str(b)],check=True)
    render_mixed_video(v,o,narration=b)
    assert abs(probe_media_duration_ms(str(o))-2000)<=250
    subprocess.run(['ffmpeg','-v','error','-i',str(o),'-map','0:a:0','-f','null','-'],check=True)

@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'), reason='FFmpeg required')
def test_shared_audition_silent_source(tmp_path):
    from vnvoice.video_mixer import mix_video_audio
    import wave
    v,b,o=[tmp_path/x for x in ('silent.mp4','voice.wav','preview.wav')]
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=160x120:r=25:d=2','-c:v','libx264',str(v)],check=True)
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=1',str(b)],check=True)
    assert mix_video_audio(v,o,narration=b,normalize=False)==str(o)
    with wave.open(str(o),'rb') as w:
        assert w.getnchannels()==2 and abs(w.getnframes()/w.getframerate()-2)<.08
    assert not list(tmp_path.glob('.video-audio-*'))
    old=o.read_bytes(); stop=Event(); stop.set()
    with pytest.raises(TaskCancelled): mix_video_audio(v,o,narration=b,stop_event=stop)
    assert o.read_bytes()==old
    with pytest.raises(ValueError): mix_video_audio(v,b,narration=b)


@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'), reason='FFmpeg required')
def test_static_image_with_narration_creates_video(tmp_path):
    image, voice, out = [tmp_path/x for x in ('still.png','voice.wav','out.mp4')]
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=navy:s=320x240','-frames:v','1',str(image)],check=True)
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=2',str(voice)],check=True)
    render_mixed_video(None, out, narration=voice, still_image=image, normalize=False)
    assert abs(probe_media_duration_ms(str(out))-2000)<=300
    probe=subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_type,width,height','-of','json',str(out)],capture_output=True,text=True,check=True)
    import json
    streams=json.loads(probe.stdout)['streams']
    video=next(s for s in streams if s['codec_type']=='video')
    assert (video['width'],video['height']) == (1280,720)
    assert any(s['codec_type']=='audio' for s in streams)


def test_static_image_cannot_overwrite_source(tmp_path):
    image=tmp_path/'still.png'; image.write_bytes(b'not an image')
    with pytest.raises(ValueError):
        render_mixed_video(None, image, narration=tmp_path/'voice.wav', still_image=image)


@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'), reason='FFmpeg required')
def test_slideshow_manifest_crossfade_matches_narration(tmp_path):
    import json
    images = [tmp_path/'one.png', tmp_path/'two.png', tmp_path/'three.png']
    colors = ['navy', 'darkred', 'darkgreen']
    for image, color in zip(images, colors):
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',f'color=c={color}:s=320x240',
                        '-frames:v','1',str(image)],check=True)
    voice, out = tmp_path/'voice.wav', tmp_path/'out.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=6.0',str(voice)],check=True)
    manifest = tmp_path/'slideshow.json'
    manifest.write_text(json.dumps({'transition_seconds':0.3,'images':[
        {'image':image.name,'duration':2.0} for image in images
    ]}),encoding='utf-8')
    render_mixed_video(None,out,narration=voice,still_image=manifest,normalize=False)
    assert abs(probe_media_duration_ms(str(out))-6000)<=350
    probe=subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_type,width,height','-of','json',str(out)],capture_output=True,text=True,check=True)
    streams=json.loads(probe.stdout)['streams']
    video=next(s for s in streams if s['codec_type']=='video')
    assert (video['width'],video['height']) == (1280,720)
    assert any(s['codec_type']=='audio' for s in streams)


def test_slideshow_manifest_rejects_duration_mismatch(tmp_path):
    import json
    from vnvoice.video_mixer import _load_slideshow_manifest
    a=tmp_path/'a.png'; b=tmp_path/'b.png'; a.write_bytes(b'a'); b.write_bytes(b'b')
    manifest=tmp_path/'slides.json'
    manifest.write_text(json.dumps({'images':[{'image':'a.png','duration':2},{'image':'b.png','duration':2}]}))
    with pytest.raises(ValueError,match='không khớp'):
        _load_slideshow_manifest(manifest,10)


def test_slideshow_manifest_accepts_narration_segment_timecodes(tmp_path):
    import json
    from vnvoice.video_mixer import _load_slideshow_manifest
    a=tmp_path/'a.png'; b=tmp_path/'b.png'; a.write_bytes(b'a'); b.write_bytes(b'b')
    manifest=tmp_path/'segments.json'
    manifest.write_text(json.dumps({'images':[
        {'image':'a.png','start':0,'end':3.2},
        {'image':'b.png','start':3.2,'end':6.0}
    ]}))
    entries, transition = _load_slideshow_manifest(manifest, 6.0)
    assert [round(duration,2) for _,duration in entries] == [3.2,2.8]
    assert transition == 0.35
