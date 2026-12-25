"""FFmpeg-only removal smoke tests; requires FFmpeg/FFprobe on PATH."""
import shutil
import subprocess
import pytest
from vnvoice.subtitle_removal import remove_auto_balanced, preview_ffmpeg_comparison, probe_source

pytestmark=pytest.mark.skipif(not (shutil.which('ffmpeg') and shutil.which('ffprobe')),reason='FFmpeg unavailable')

@pytest.fixture
def video(tmp_path):
    src=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','testsrc2=size=320x240:rate=12:duration=1',
        '-f','lavfi','-i','sine=frequency=440:duration=1','-c:v','mpeg4','-c:a','aac',str(src)],check=True)
    return src

def test_region_preview_and_export(video,tmp_path):
    a,b=preview_ffmpeg_comparison(video,second=0,region=(20,160,270,55))
    assert a.startswith(b'\x89PNG') and b.startswith(b'\x89PNG')
    out=tmp_path/'clean.mp4'
    remove_auto_balanced(video,out,region=(20,160,270,55))
    assert {s['codec_type'] for s in probe_source(out)['streams']} >= {'video','audio'}

def test_auto_requires_region_when_no_soft_subtitles(video,tmp_path):
    with pytest.raises(ValueError,match='vùng'):
        remove_auto_balanced(video,tmp_path/'clean.mp4')

def test_soft_stream_copy(video,tmp_path):
    srt=tmp_path/'s.srt';srt.write_text('1\n00:00:00,000 --> 00:00:00,800\nHello\n')
    src=tmp_path/'with_sub.mkv'
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(video),'-i',str(srt),'-map','0','-map','1','-c','copy','-c:s','srt',str(src)],check=True)
    out=tmp_path/'no_sub.mkv';remove_auto_balanced(src,out)
    assert {s['codec_type'] for s in probe_source(out)['streams']}=={'video','audio'}
