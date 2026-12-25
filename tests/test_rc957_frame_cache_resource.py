from concurrent.futures import ThreadPoolExecutor
from threading import Event
from sys import getsizeof
import shutil
import subprocess
import pytest
from vnvoice import timeline_media as tm


def test_frame_byte_limit_lru_and_oversize():
    calls=[]
    @tm._bounded_frame_cache(maxsize=10,maxbytes=600)
    def get(key,size):
        calls.append(key)
        return bytes(size)
    get(1,200); get(2,200); get(1,200); get(3,200)
    assert get.cache_bytes()==2*getsizeof(bytes(200))
    get(1,200); get(2,200)
    assert calls==[1,2,3,2]
    get(4,1000); get(4,1000)
    assert calls[-2:]==[4,4]
    assert get.cache_info().currsize==2
    assert get.cache_info().hits==2


def test_frame_clear_during_decode(tmp_path,monkeypatch):
    path=tmp_path/'source'; path.touch()
    started=Event(); release=Event(); calls=[]
    def decode(args):
        calls.append(1); started.set(); assert release.wait(5)
        return b'frame'
    monkeypatch.setattr(tm,'_run',decode)
    tm._viewport_frame.cache_clear()
    try:
        with ThreadPoolExecutor(1) as pool:
            job=pool.submit(tm._viewport_frame,str(path),1,50)
            try:
                assert started.wait(5)
                tm._viewport_frame.cache_clear()
            finally: release.set()
            assert job.result(timeout=5)==b'frame'
        assert tm._viewport_frame.cache_info().currsize==0
        assert tm._viewport_frame.cache_bytes()==0
        assert tm._viewport_frame(str(path),1,50)==b'frame'
        assert len(calls)==2
    finally: tm._viewport_frame.cache_clear()


def test_real_ffmpeg_overlapping_viewports(tmp_path,monkeypatch):
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    source=tmp_path/'video.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=320x180:rate=10','-t','3','-c:v','mpeg4',str(source)],check=True)
    monkeypatch.setenv('VNVOICE_DISABLE_PREVIEW_CACHE','1')
    real=tm._run; calls=[]
    def decode(args):
        calls.append(args); return real(args)
    monkeypatch.setattr(tm,'_run',decode)
    tm._viewport_frame.cache_clear(); tm.viewport_thumbnails.cache_clear()
    try:
        first=tm.viewport_thumbnails(str(source),1,0,2000,4)
        second=tm.viewport_thumbnails(str(source),1,500,2500,4)
        assert len(first)==len(second)==4
        assert first[1:]==second[:3]
        assert len(calls)==5
        assert all(data.startswith(b'\xff\xd8') for _,data in first+second)
        assert tm._viewport_frame.cache_info().hits==3
        assert tm._viewport_frame.cache_bytes()<=8*1024*1024
    finally:
        tm._viewport_frame.cache_clear(); tm.viewport_thumbnails.cache_clear()
