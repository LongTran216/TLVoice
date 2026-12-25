import shutil
import subprocess
import threading
from pathlib import Path
import pytest
from vnvoice.subtitle_removal import remove_subtitles_safe, probe_source

pytestmark = pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'), reason='FFmpeg required')

def make_video(path):
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','lavfi','-i','testsrc2=size=320x180:rate=24','-f','lavfi','-i','sine=frequency=440:sample_rate=44100','-t','2','-c:v','mpeg4','-c:a','aac',str(path)],check=True)

def test_region_preserves_audio_and_duration(tmp_path):
    src=tmp_path/'src.mp4'; dst=tmp_path/'out.mp4'; make_video(src)
    result=remove_subtitles_safe(src,dst,mode='region',region=(15,130,200,25))
    assert result==dst
    info=probe_source(dst)
    assert sum(x['codec_type']=='audio' for x in info['streams'])==1
    assert abs(float(info['format']['duration'])-2)<0.2

def test_pre_cancel_does_not_publish(tmp_path):
    src=tmp_path/'src.mp4'; dst=tmp_path/'out.mp4'; make_video(src)
    event=threading.Event(); event.set()
    with pytest.raises(RuntimeError,match='hủy'):
        remove_subtitles_safe(src,dst,mode='region',region=(15,130,200,25),cancel=event)
    assert not dst.exists()

def test_cancel_mid_job_keeps_existing_output(tmp_path):
    src=tmp_path/'src.mp4'; dst=tmp_path/'out.mp4'; make_video(src)
    dst.write_bytes(b'existing')
    event=threading.Event()
    def progress(p,total,message): event.set()
    with pytest.raises(RuntimeError,match='hủy'):
        remove_subtitles_safe(src,dst,mode='region',region=(15,130,200,25),cancel=event,progress=progress)
    assert dst.read_bytes()==b'existing'
    assert not list(tmp_path.glob('*.partial.mp4'))
