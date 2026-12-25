import json
import shutil
import subprocess
from pathlib import Path
import pytest
from vnvoice.autonomous import Production, run_production

@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'), reason='FFmpeg required')
def test_production_resume(tmp_path):
    source=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=320x240:d=2','-c:v','libx264',str(source)],check=True)
    srt=tmp_path/'input.srt'; srt.write_text('1\n00:00:00,100 --> 00:00:01,500\nHello\n',encoding='utf-8')
    config=Production(str(source),str(tmp_path/'projects'),str(srt),dub=False)
    result=Path(run_production(config)); assert result.is_file()
    stamp=result.stat().st_mtime_ns
    assert Path(run_production(config)).stat().st_mtime_ns==stamp
    assert json.loads((result.parent/'production.json').read_text(encoding="utf-8"))['status']=='completed'
