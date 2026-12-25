import pytest
from vnvoice import timeline_media as tm

@pytest.mark.parametrize('overview,count', [(True,8),(False,32)])
@pytest.mark.parametrize('remove', [False,True])
def test_abort_obsolete_thumbnail_group(tmp_path, monkeypatch, overview,count,remove):
    path=tmp_path/'video'; path.write_bytes(b'old')
    monkeypatch.setenv('VNVOICE_DISABLE_PREVIEW_CACHE','1')
    calls=[]
    def run(args):
        calls.append(args)
        if len(calls)==2:
            if remove: path.unlink()
            else: path.write_bytes(b'new version')
        return b'\xff\xd8frame'
    monkeypatch.setattr(tm,'_run',run)
    fn=tm.overview_thumbnails if overview else tm.viewport_thumbnails
    args=(str(path),1,8000) if overview else (str(path),1,0,8000,count)
    fn.cache_clear(); tm._viewport_frame.cache_clear()
    try:
        assert fn(*args)==[]
        assert len(calls)==2
        path.write_bytes(b'fresh source')
        assert len(fn(*args))==count
        assert len(calls)==2+count
    finally:
        fn.cache_clear(); tm._viewport_frame.cache_clear()

def test_waveform_stops_after_source_revision(tmp_path, monkeypatch):
    import shutil, subprocess, os
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    path=tmp_path/'audio.wav'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:sample_rate=8000','-t','90',str(path)],check=True)
    original=tm._accumulate_peaks
    calls=[]
    def accumulate(*args):
        calls.append(1)
        if len(calls)==1:
            st=path.stat(); os.utime(path,ns=(st.st_atime_ns,st.st_mtime_ns+1000000000))
        return original(*args)
    monkeypatch.setattr(tm,'_accumulate_peaks',accumulate)
    assert tm._stream_peaks(str(path),0,90000,256,2000)==[]
    assert len(calls)==16
    calls.clear()
    monkeypatch.setattr(tm,'_accumulate_peaks',original)
    result=tm._stream_peaks(str(path),0,90000,256,2000)
    assert len(result)==256 and max(result)>0
