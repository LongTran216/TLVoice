import shutil, subprocess
import pytest
from vnvoice.timed_regions import interpolate_regions, region_filter
from vnvoice.subtitle_removal import remove_subtitles_safe, preview_ffmpeg_comparison

def test_manual_interpolation():
    rows=interpolate_regions((10,10,20,20,0,1),(30,20,30,20,2,3),step=.5)
    assert len(rows)==4
    assert rows[2]==(20,15,25,20,1,1.5)
    assert rows[-1][-1]==2
    assert region_filter(rows,160,120,3)
    with pytest.raises(ValueError): interpolate_regions((10,10,20,20,0,1),(30,20,30,20,2,3),step=0)

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg required')
def test_file_backed_long_schedule(tmp_path):
    source=tmp_path/'source.mp4'; out=tmp_path/'out.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=160x120:rate=10','-t','3','-c:v','libx264','-threads','1',str(source)],check=True)
    rows=[(10,10,30,20,i*.001,i*.001+.0005) for i in range(2048)]
    assert len(region_filter(rows,160,120,3))>32767
    remove_subtitles_safe(source,out,mode='region',regions=rows,encoding='compat')
    assert out.stat().st_size>0
    assert all(preview_ffmpeg_comparison(source,second=1,regions=rows))
