import shutil, subprocess
import pytest
from vnvoice import timeline_media as tm


def test_real_overview_retry(tmp_path, monkeypatch):
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    p=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=320x180:rate=10','-t','3','-c:v','mpeg4',str(p)],check=True)
    monkeypatch.setenv('VNVOICE_DISABLE_PREVIEW_CACHE','1')
    real=tm._run; calls=[]
    def run(args):
        calls.append(args)
        if len(calls)==3: raise OSError('transient')
        return real(args)
    monkeypatch.setattr(tm,'_run',run)
    tm.overview_thumbnails.cache_clear(); tm._viewport_frame.cache_clear()
    try:
        first=tm.overview_thumbnails(str(p),1,3000)
        second=tm.overview_thumbnails(str(p),1,3000)
        assert len(first)==7 and len(second)==8 and len(calls)==9
        assert all(dict(second)[i]==data for i,data in first)
        assert tm._viewport_frame.cache_info().hits==7
        # Different resolution must not reuse overview JPEG.
        tm._viewport_frame(str(p),1,187.5)
        assert len(calls)==10
    finally:
        tm.overview_thumbnails.cache_clear(); tm._viewport_frame.cache_clear()


def test_changed_source_discards_aggregate(tmp_path,monkeypatch):
    p=tmp_path/'source'; p.touch()
    monkeypatch.setenv('VNVOICE_DISABLE_PREVIEW_CACHE','1')
    calls=[]
    def run(args):
        calls.append(args)
        if len(calls)==2: p.write_bytes(b'changed')
        return b'\xff\xd8frame'
    monkeypatch.setattr(tm,'_run',run)
    tm.overview_thumbnails.cache_clear(); tm._viewport_frame.cache_clear()
    try:
        assert tm.overview_thumbnails(str(p),1,8000)==[]
        assert len(tm.overview_thumbnails(str(p),1,8000))==8
    finally:
        tm.overview_thumbnails.cache_clear(); tm._viewport_frame.cache_clear()
