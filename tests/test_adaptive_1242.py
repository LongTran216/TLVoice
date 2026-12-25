import subprocess
from pathlib import Path
import pytest
from vnvoice.subtitle_removal import assess_temporal_suitability, remove_subtitles_safe, preview_ffmpeg_comparison

@pytest.fixture
def sample(tmp_path):
    video=tmp_path/'input.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','testsrc2=size=320x180:rate=12:duration=4','-f','lavfi','-i','sine=frequency=440:duration=4','-c:v','libx264','-threads','2','-pix_fmt','yuv420p','-c:a','aac','-shortest',str(video)],check=True,timeout=45)
    return video

def test_adaptive_real_export(sample,tmp_path):
    roi=(20,120,260,40)
    decision=assess_temporal_suitability(sample,roi)
    assert decision['mode'] in ('region','temporal')
    dst=tmp_path/'out.mp4'
    assert remove_subtitles_safe(sample,dst,mode='adaptive',region=roi).is_file()
    assert dst.stat().st_size>1000

def test_adaptive_preview(sample):
    before,after=preview_ffmpeg_comparison(sample,second=2,region=(20,120,260,40),mode='adaptive')
    assert before[:8]==after[:8]==b'\x89PNG\r\n\x1a\n'

def test_invalid_roi(sample):
    with pytest.raises(ValueError):
        assess_temporal_suitability(sample,(300,150,100,100))
