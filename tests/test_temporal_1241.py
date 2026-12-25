"""FFmpeg-only temporal experiment integration tests."""
import shutil
import subprocess
import threading
import pytest
from vnvoice.subtitle_removal import remove_subtitles_safe, preview_ffmpeg_comparison, probe_source
pytestmark=pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'),reason='FFmpeg unavailable')

@pytest.fixture
def sample(tmp_path):
    src=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','testsrc2=size=320x180:rate=24',
                    '-f','lavfi','-i','sine=frequency=440','-t','2',
                    '-c:v','mpeg4','-c:a','aac',str(src)],check=True)
    return src

def test_temporal_export_preserves_audio(sample,tmp_path):
    out=tmp_path/'result.mp4'
    remove_subtitles_safe(sample,out,mode='temporal',region=(12,120,200,30))
    info=probe_source(out)
    assert sum(s['codec_type']=='audio' for s in info['streams'])==1
    assert abs(float(info['format']['duration'])-2)<0.3

def test_temporal_preview(sample):
    before,after=preview_ffmpeg_comparison(sample,second=1,region=(12,120,200,30),mode='temporal')
    assert before.startswith(b'\x89PNG') and after.startswith(b'\x89PNG')

def test_temporal_cancel_preserves_existing_output(sample,tmp_path):
    out=tmp_path/'result.mp4';out.write_bytes(b'original')
    stop=threading.Event();stop.set()
    with pytest.raises(RuntimeError,match='hủy'):
        remove_subtitles_safe(sample,out,mode='temporal',region=(12,120,200,30),cancel=stop)
    assert out.read_bytes()==b'original'
