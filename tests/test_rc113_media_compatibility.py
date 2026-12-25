import shutil
import subprocess
import threading
import pytest
from vnvoice.media_compatibility import normalize_video_audio, validate_compatible, _probe

pytestmark = pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'), reason='FFmpeg absent')

@pytest.fixture
def video(tmp_path):
    p=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=64x64:r=25:d=2','-f','lavfi','-i','sine=frequency=440:sample_rate=44100:duration=2','-c:v','mpeg4','-c:a','aac','-y',str(p)],check=True)
    return p

def test_conversion(video,tmp_path):
    output=tmp_path/'fixed.mp4'; before=video.read_bytes(); events=[]
    report=normalize_video_audio(video,output,progress=lambda *a:events.append(a))
    assert report['path']==str(output)
    assert video.read_bytes()==before
    assert validate_compatible(video,output)['rate']==48000
    assert [e[0] for e in events]==[0,1,2,3]
    def packets(p):
        return subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-map','0:v:0','-c','copy','-f','hash','-hash','sha256','-'])
    assert packets(video)==packets(output)

def test_same_path(video):
    with pytest.raises(ValueError): normalize_video_audio(video,video)

def test_cancel_preserves_target(video,tmp_path):
    out=tmp_path/'fixed.mp4';out.write_bytes(b'old');cancel=threading.Event();cancel.set()
    with pytest.raises(InterruptedError): normalize_video_audio(video,out,cancel=cancel)
    assert out.read_bytes()==b'old'

def test_multi_track_rejected(video,tmp_path):
    multi=tmp_path/'multi.mp4'; out=tmp_path/'fixed.mp4';out.write_bytes(b'old')
    subprocess.run(['ffmpeg','-v','error','-i',str(video),'-map','0:v','-map','0:a','-map','0:a','-c','copy','-y',str(multi)],check=True)
    with pytest.raises(ValueError): normalize_video_audio(multi,out)
    assert out.read_bytes()==b'old'

def test_duration_rejected(video,tmp_path):
    out=tmp_path/'short.mp4'
    subprocess.run(['ffmpeg','-v','error','-i',str(video),'-t','1','-c:v','copy','-c:a','aac','-ar','48000','-y',str(out)],check=True)
    with pytest.raises(RuntimeError): validate_compatible(video,out)

def test_batch_checkpoint(video,tmp_path):
    from vnvoice.autonomous import Production, run_production
    from pathlib import Path
    import json
    srt=tmp_path/'input.srt';srt.write_text('1\n00:00:00,100 --> 00:00:01,500\nXin chao\n',encoding='utf-8')
    config=Production(str(video),str(tmp_path/'jobs'),str(srt),dub=False,normalize_source_audio=True)
    output=Path(run_production(config));assert output.is_file()
    normalized=output.parent/'source.compatible.mp4'
    assert _probe(normalized)['rate']==48000
    before=normalized.stat().st_mtime_ns
    assert 'Chuẩn hóa nguồn' in json.loads((output.parent/'production.json').read_text())['completed']
    assert run_production(config)==str(output)
    assert normalized.stat().st_mtime_ns==before
