import json
import shutil
import subprocess
import threading
from pathlib import Path
import pytest
from vnvoice import smart_video_encoder as e, smart_media_inspector as m

INFO = {'streams':[{'codec_type':'video','bit_rate':'100000','pix_fmt':'yuv420p'}], 'format':{'duration':'10'}}

def setup_encoder(monkeypatch, process):
    monkeypatch.setattr(e, 'require_executable', lambda x:x)
    monkeypatch.setattr(e.subprocess, 'check_output', lambda *a, **k:b'libx264 ')
    monkeypatch.setattr(e.subprocess, 'Popen', process)

def test_missing_second_sample_never_reuses_first(monkeypatch):
    paths=[]
    class Process:
        returncode=0
        def __init__(self, cmd, **kwargs):
            paths.append(Path(cmd[-1]))
            if len(paths)==1: paths[-1].write_bytes(b'x'*2000)
        def poll(self): return 0
    setup_encoder(monkeypatch, Process)
    with pytest.raises(RuntimeError, match='không tạo'):
        e.choose_encoding('video','null',source_info=INFO)
    assert len(paths)==2 and paths[0]!=paths[1]
    assert not paths[0].parent.exists()

def test_sample_budget_and_quality(monkeypatch):
    paths=[]
    class Process:
        returncode=0
        def __init__(self, cmd, **kwargs):
            assert cmd[cmd.index('-filter_threads')+1]=='2'
            paths.append(Path(cmd[-1]))
            paths[-1].write_bytes(b'x'* (50000 if len(paths)<=2 else 1000))
        def poll(self): return 0
    setup_encoder(monkeypatch, Process)
    monkeypatch.setattr(e,'cpu_budget',lambda:2)
    assert e.choose_encoding('video','null',source_info=INFO)[-2:]==['-crf','22']
    assert len(set(paths))==4

def test_cancel_after_encoder_discovery(monkeypatch):
    cancel=threading.Event()
    monkeypatch.setattr(e,'require_executable',lambda x:x)
    def discover(*a,**k):
        cancel.set(); return b'libx264 '
    monkeypatch.setattr(e.subprocess,'check_output',discover)
    with pytest.raises(InterruptedError): e.choose_encoding('video','null','balanced',cancel,source_info=INFO)

@pytest.mark.parametrize('duration',['inf','nan','-inf',-1,{}])
def test_inspector_finite_duration(monkeypatch,tmp_path,duration):
    p=tmp_path/'video.mp4'; p.touch()
    monkeypatch.setattr(m.subprocess,'run',lambda *a,**k:subprocess.CompletedProcess([],0,json.dumps({'format':{'duration':duration}}),''))
    result=m.inspect_media(p,ffprobe='ffprobe')
    assert result['duration_seconds']==0
    json.dumps(result,allow_nan=False)

@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'),reason='native tools missing')
def test_native_sample_encoding(tmp_path):
    p=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=160x96:rate=15','-t','3','-c:v','libx264','-threads','2',str(p)],check=True)
    info=e.inspect(p)
    assert int(info['streams'][0]['bit_rate'])>0
    args=e.choose_encoding(p,'null',source_info=info)
    assert args[-2:] in (['-crf','20'],['-crf','22'])
