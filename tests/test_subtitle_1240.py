import os
import shutil
import subprocess
import threading
from pathlib import Path
import pytest
from vnvoice.subtitle_removal import (analyze_subtitle_source, remove_auto_balanced,
                                      remove_subtitles_safe, preview_ffmpeg_comparison)

pytestmark = pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'), reason='FFmpeg required')

@pytest.fixture
def sample(tmp_path):
    src = tmp_path/'source.mkv'
    subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','testsrc2=size=320x180:rate=12:duration=2',
                    '-f','lavfi','-i','sine=frequency=440:duration=2', '-c:v','libx264','-threads','2',
                    '-c:a','aac','-shortest',str(src)],check=True)
    return src

def test_analysis_and_preview(sample):
    result=analyze_subtitle_source(sample)
    assert result['recommended_mode']=='region'
    assert result['width']==320
    a,b=preview_ffmpeg_comparison(sample,second=0.5,region=(20,125,200,35))
    assert a.startswith(b'\x89PNG') and b.startswith(b'\x89PNG') and a!=b

def test_auto_region_output_and_audio(sample,tmp_path):
    out=tmp_path/'clean.mp4'
    remove_auto_balanced(sample,out,region=(20,125,200,35))
    assert out.exists() and out.stat().st_size>1000
    assert analyze_subtitle_source(out)['audio_stream_count']==1

def test_cancel_preserves_old_output(sample,tmp_path):
    out=tmp_path/'existing.mp4';out.write_bytes(b'original')
    flag=threading.Event();flag.set()
    with pytest.raises(RuntimeError,match='hủy'):
        remove_subtitles_safe(sample,out,mode='region',region=(20,125,200,35),cancel=flag)
    assert out.read_bytes()==b'original'

def test_no_region_refused(sample,tmp_path):
    with pytest.raises(ValueError,match='vùng'):
        remove_auto_balanced(sample,tmp_path/'out.mp4')
