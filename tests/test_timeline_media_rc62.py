import shutil, subprocess
import pytest
from vnvoice.timeline_media import extract

def test_real_media(tmp_path):
    ffmpeg=shutil.which('ffmpeg')
    if not ffmpeg: pytest.skip('FFmpeg unavailable')
    path=tmp_path/'sample.mp4'
    subprocess.run([ffmpeg,'-v','error','-f','lavfi','-i','color=c=blue:s=160x90:r=10','-f','lavfi','-i','sine=frequency=440:sample_rate=16000','-t','2','-c:v','mpeg4','-c:a','aac',str(path)],check=True)
    thumbs,peaks=extract(str(path),path.stat().st_mtime_ns,2000)
    assert len(thumbs)==8 and all(data.startswith(b'\xff\xd8') for _,data in thumbs)
    assert len(peaks)==256 and max(peaks)>0.01

def test_viewport_timestamp_sampling(monkeypatch):
    from vnvoice import timeline_media as m
    monkeypatch.setattr(m,'_run',lambda args: b'frame')
    assert [t for t,_ in m.viewport_thumbnails('test',1,10000,14000,4)]==[10500,11500,12500,13500]
    assert len(m.viewport_thumbnails('test',1,0,10000,100))==32
    m.viewport_thumbnails.cache_clear()
