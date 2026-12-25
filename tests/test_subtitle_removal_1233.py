import json
import subprocess
import threading
import shutil
import pytest
from vnvoice.subtitle_removal import remove_subtitles_safe, probe_source

@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'),reason='FFmpeg not available')
def test_real_ffmpeg_removes_soft_subtitles_and_reports_completion(tmp_path):
    src=tmp_path/'source.mkv'; srt=tmp_path/'sub.srt'; out=tmp_path/'clean.mkv'
    srt.write_text('1\n00:00:00,100 --> 00:00:00,900\nXin chào\n',encoding='utf8')
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=320x180:r=10:d=1',
      '-f','lavfi','-i','sine=frequency=440:duration=1','-i',str(srt),'-map','0:v','-map','1:a','-map','2:s',
      '-c:v','mpeg4','-c:a','aac','-c:s','srt',str(src)],check=True)
    assert any(x['codec_type']=='subtitle' for x in probe_source(src)['streams'])
    updates=[]
    result=remove_subtitles_safe(src,out,progress=lambda d,t,m:updates.append(d))
    assert result==out
    assert not any(x['codec_type']=='subtitle' for x in probe_source(out)['streams'])
    assert any(x['codec_type']=='audio' for x in probe_source(out)['streams'])
    assert updates[-1]==100

@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'),reason='FFmpeg not available')
def test_region_rejects_outside_video_without_output(tmp_path):
    src=tmp_path/'source.mp4'; out=tmp_path/'clean.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=320x180:d=1',
       '-c:v','mpeg4',str(src)],check=True)
    with pytest.raises(ValueError,match='vượt'):
        remove_subtitles_safe(src,out,mode='region',region=(300,100,100,100))
    assert not out.exists()
