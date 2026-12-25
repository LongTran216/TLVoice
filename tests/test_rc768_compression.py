import shutil
import subprocess
from dataclasses import replace
import pytest
from vnvoice.long_video_composer import ComposeOptions, _select_compression, compose_long_video

@pytest.mark.parametrize('candidate,expected',[((80,.985),29),((98,.985),25),((80,.96),25),((80,.979),25),((0,.99),25),((80,float('nan')),25)])
def test_quality_gate(candidate,expected):
    assert _select_compression(25,(100,.985),candidate)==expected

def test_real_compression(tmp_path):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg unavailable')
    v=tmp_path/'v.mp4'; a=tmp_path/'a.wav'
    def ff(*args): subprocess.run(['ffmpeg','-v','error','-y',*args],check=True,timeout=30)
    ff('-f','lavfi','-i','testsrc2=size=320x180:rate=15','-t','2','-c:v','libx264',str(v))
    ff('-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','6',str(a))
    o=ComposeOptions(width=640,height=360,fps=15,crf=22)
    base=compose_long_video([v],a,tmp_path/'base.mp4',o)
    smart=compose_long_video([v],a,tmp_path/'smart.mp4',replace(o,smart_compression=True))
    d=smart['compression'][0]
    assert d['baseline_ssim'] is not None and d['candidate_ssim'] is not None
    assert d['crf'] in (22,26) and d['sample_seconds']==2
    assert smart['duration']==pytest.approx(base['duration'],abs=.02)
    if d['crf']==26:
        assert d['candidate_ssim']>=max(.97,d['baseline_ssim']-.005)
        assert d['sample_savings']>=.05
    print('BENCH',base['size_bytes'],smart['size_bytes'],d)
    ff('-i',smart['path'],'-f','null','-')

def test_real_accepted_compression(tmp_path):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg unavailable')
    v=tmp_path/'v.mp4'; a=tmp_path/'a.wav'
    def ff(*args): subprocess.run(['ffmpeg','-v','error','-y',*args],check=True,timeout=30)
    ff('-f','lavfi','-i','testsrc=size=640x360:rate=15','-t','2','-c:v','libx264','-crf','10','-threads','2',str(v))
    ff('-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','12',str(a))
    o=ComposeOptions(width=640,height=360,fps=15,crf=22)
    base=compose_long_video([v],a,tmp_path/'base.mp4',o)
    smart=compose_long_video([v],a,tmp_path/'smart.mp4',replace(o,smart_compression=True))
    d=smart['compression'][0]
    assert d['crf']==26 and d['sample_savings']>=.05
    assert smart['size_bytes']<base['size_bytes']
    assert smart['duration']==pytest.approx(12,abs=.02)
    ff('-i',smart['path'],'-f','null','-')
    print('ACCEPTED',base['size_bytes'],smart['size_bytes'],d)
