import shutil
import subprocess
import pytest
from vnvoice.timed_regions import parse_regions, region_filter
from vnvoice.subtitle_removal import preview_ffmpeg_comparison, remove_subtitles_safe

def test_schedule_validation():
    rows=parse_regions('10,10,30,20,0.5,1.5\n50,40,20,20,1,2')
    assert len(rows)==2
    assert 'gte(t,0.250000)' in region_filter(rows,160,120,2,offset=.25)
    with pytest.raises(ValueError): region_filter([(0,10,30,20,0,1)],160,120,2)
    with pytest.raises(ValueError): region_filter([(10,10,30,20,0,float('nan'))],160,120,2)

@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'),reason='FFmpeg required')
def test_schedule_real_video(tmp_path):
    src=tmp_path/'source.mp4'; dst=tmp_path/'output.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=160x120:rate=10','-t','3','-c:v','libx264','-threads','1',str(src)],check=True)
    rows=parse_regions('10,10,30,20,0.5,1.5\n50,40,20,20,1,2')
    before,after=preview_ffmpeg_comparison(src,second=1.2,regions=rows)
    assert before!=after
    before,after=preview_ffmpeg_comparison(src,second=2.5,regions=rows)
    assert before==after
    remove_subtitles_safe(src,dst,mode='region',regions=rows,encoding='compat')
    assert dst.stat().st_size>0
