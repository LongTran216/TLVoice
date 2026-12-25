import random, struct, shutil, subprocess
import pytest
from vnvoice.timeline_media import _accumulate_peaks
from vnvoice.video_proxy import create_preview_proxy

@pytest.mark.parametrize('bins,total',[(256,8192),(512,3000),(7,19)])
def test_peak_parity(bins,total):
    rng=random.Random(174); samples=[-32768,32767]+[rng.randint(-32768,32767) for _ in range(9000)]
    expected=[0.0]*bins
    for i,s in enumerate(samples):
        b=min(bins-1,i*bins//total); expected[b]=max(expected[b],abs(s)/32768)
    peaks=[0.0]*bins; index=0
    for start in range(0,len(samples),113):
        part=samples[start:start+113]; index=_accumulate_peaks(peaks,struct.pack('<'+'h'*len(part),*part),index,total)
    assert peaks==expected and index==len(samples)

def test_proxy_real(tmp_path):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg unavailable')
    source=tmp_path/'source.mp4'; target=tmp_path/'proxy.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=1280x720:rate=24','-f','lavfi','-i','sine=frequency=440','-t','1','-c:v','mpeg4','-c:a','aac',str(source)],check=True)
    original=source.read_bytes()
    result=create_preview_proxy(source,target)
    assert result['width']==960 and result['height']==540 and target.is_file()
    assert source.read_bytes()==original
    with pytest.raises(ValueError): create_preview_proxy(source,target)
    with pytest.raises(ValueError): create_preview_proxy(source,source)

def test_cancel(tmp_path):
    from threading import Event
    source=tmp_path/'source.mp4'; source.touch(); target=tmp_path/'proxy.mp4'
    token=Event(); token.set()
    with pytest.raises(InterruptedError): create_preview_proxy(source,target,cancel=token)
    assert not target.exists()


def test_waveform_keeps_overview_outside_detail():
    from vnvoice.timeline_math import waveform_layers
    overview=[.1]*10; detail=[.9]*4
    points=dict(waveform_layers(overview,detail,(300,500),1000,2,0,1000))
    assert points[0]==.1 and points[300]==.9 and points[400]==.9 and points[500]==.1
    assert dict(waveform_layers(overview,detail,(300,500),1000,1,0,1000))[300]==.1


def test_failed_viewport_can_retry(monkeypatch,tmp_path):
    from vnvoice import timeline_media as tm
    monkeypatch.setenv('VNVOICE_DISABLE_PREVIEW_CACHE','1')
    tm._viewport_frame.cache_clear(); tm.viewport_thumbnails.cache_clear()
    source=tmp_path/'retry'; source.touch()
    calls=[]
    def run(args):
        calls.append(args)
        if len(calls)==1: raise OSError('temporary')
        return b'frame'
    monkeypatch.setattr(tm,'_run',run)
    try:
        assert len(tm.viewport_thumbnails(str(source),1,0,4000,4))==3
        assert len(tm.viewport_thumbnails(str(source),1,0,4000,4))==4
        assert len(calls)==5
    finally:
        tm._viewport_frame.cache_clear();tm.viewport_thumbnails.cache_clear()
