import shutil
import subprocess
import pytest
from vnvoice.timed_regions import region_filter, parse_regions, MAX_INTERVALS, MAX_FILTER_RUNS
from vnvoice.ocr_removal_bridge import suggest_schedule

def test_long_ocr_schedule_preserves_gaps():
    rows=[dict(start_ms=i*2000,end_ms=i*2000+1000,text='caption') for i in range(256)]
    schedule=suggest_schedule(rows,(10,10,30,20),160,120,512)
    assert len(schedule)==256
    assert schedule[1][-2:]==(2,3)
    assert region_filter(schedule,160,120,512).count('delogo=')==1
    assert parse_regions('\n'.join(','.join(map(str,r)) for r in schedule))==schedule
    with pytest.raises(ValueError): suggest_schedule(rows,(10,10,30,20),160,120,512,max_regions=32)

def test_region_bounds():
    with pytest.raises(ValueError): region_filter([(10,10,30,20,0,1)]*(MAX_INTERVALS+1),160,120,2)
    with pytest.raises(ValueError): region_filter([(10+i%2,10,30,20,0,1) for i in range(MAX_FILTER_RUNS+1)],160,120,2)

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg required')
def test_real_long_filter():
    rows=[(10,10,30,20,i*2,i*2+1) for i in range(256)]
    vf=region_filter(rows,160,120,512)
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=160x120:rate=2','-vf',vf,'-t','2','-f','null','-'],check=True,timeout=30)
