import random
import shutil
import subprocess
from pathlib import Path
import pytest
from vnvoice.timeline_math import CueViewportIndex, pixel_waveform
from vnvoice.video_proxy import create_preview_proxy


def test_interval_index_matches_scan():
    rng = random.Random(239)
    cues = [(i, a, a+rng.randrange(1,20000), 'line', '') for i,a in enumerate(rng.randrange(100000) for _ in range(2000))]
    index = CueViewportIndex(cues)
    for _ in range(100):
        lo = rng.randrange(100000); hi = lo+rng.randrange(5000)
        moving = {rng.randrange(len(cues)) for _ in range(5)}
        assert index.visible(lo,hi,moving) == [c for c in cues if c[1]<=hi and c[2]>=lo or c[0] in moving]


def test_index_edges_and_long_overlap():
    cues = [(0, 0, 100000, '', ''), (1, 10, 20, '', ''), (2, 30, 40, '', '')]
    idx = CueViewportIndex(cues)
    assert idx.visible(20,30) == cues
    assert idx.visible(500,600,[2]) == [cues[0],cues[2]]
    assert CueViewportIndex([]).visible(0,100) == []


def test_pixel_waveform_preserves_peak():
    assert pixel_waveform([(0,.2),(.9,.9),(1.2,.3),(1.5,.4),(3,.8)],lambda t:t,0,2)==[(0,.9),(1,.4)]


@pytest.mark.parametrize('resolution,expected', [(360,(640,360)),(720,(1280,720))])
def test_proxy_resolution_real(tmp_path,resolution,expected):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg unavailable')
    source=tmp_path/'source.mp4'; target=tmp_path/'proxy.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=1280x720:rate=12','-t','1','-c:v','mpeg4',str(source)],check=True)
    original=source.read_bytes()
    result=create_preview_proxy(source,target,resolution=resolution)
    assert (result['width'],result['height']) == expected
    assert source.read_bytes()==original


def test_invalid_proxy_resolution(tmp_path):
    with pytest.raises(ValueError): create_preview_proxy(tmp_path/'a',tmp_path/'b',resolution=1080)


def test_export_unity_gain_retains_video_packets(tmp_path):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg unavailable')
    from vnvoice.video_tools import render_video
    src=tmp_path/'source.mp4'; wav=tmp_path/'speech.wav'; out=tmp_path/'out.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=160x90:rate=12','-t','1','-c:v','mpeg4',str(src)],check=True)
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440','-t','1',str(wav)],check=True)
    render_video(str(src),str(out),narration=str(wav),burn_subtitles=False,limit_to_video=True)
    def digest(p):
        return subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-map','0:v:0','-c','copy','-f','hash','-'])
    assert digest(src)==digest(out)
