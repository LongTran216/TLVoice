import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import numpy as np
import soundfile as sf
from vnvoice.worker_entry import worker_command, dispatch_worker

ROOT = Path(__file__).resolve().parents[1]


def test_worker_command_source_and_frozen(tmp_path, monkeypatch):
    path = tmp_path/'request.json'
    monkeypatch.setattr(sys, 'frozen', False, raising=False)
    assert worker_command('dubbing', path)[1:] == ['-m','vnvoice.dubbing_worker',str(path)]
    monkeypatch.setattr(sys, 'frozen', True)
    assert worker_command('book', path)[1:] == ['--vnvoice-worker','book',str(path)]


def test_dispatch_validation(tmp_path):
    assert dispatch_worker(['app']) is None
    assert dispatch_worker(['app','--vnvoice-worker']) == 2
    assert dispatch_worker(['app','--vnvoice-worker','other','request.json']) == 2
    assert dispatch_worker(['app','--vnvoice-worker','book',str(tmp_path/'request.json')]) == 2


def test_launcher_cached_dubbing_without_qt(tmp_path):
    cue = {'start_ms':0,'end_ms':1000,'text':'Xin chào'}
    cache=tmp_path/'cache'; cache.mkdir()
    key=hashlib.sha256(repr(('18.0rc6-onnx',cue['text'],'',1.0,None)).encode()).hexdigest()
    sf.write(cache/(key+'.wav'),np.sin(np.arange(12000)*.03)*.2,24000,subtype='PCM_16')
    output=tmp_path/'out.wav'
    request=tmp_path/'request.json'
    request.write_text(json.dumps(dict(cues=[cue],settings=dict(output=str(output),target_duration_ms=1000,checkpoint_dir=str(cache),prosody_source="missing.wav",emotion_bank="missing.json",transfer_dynamics=True),timing=True,parent_pid=os.getpid(),profile='balanced',cpu_threads=1)))
    env=dict(os.environ,VNVOICE_DATA_DIR=str(tmp_path/'data'))
    proc=subprocess.run([sys.executable,str(ROOT/'run_vnvoice.py'),'--vnvoice-worker','dubbing',str(request)],env=env,capture_output=True,text=True,timeout=30)
    assert proc.returncode==0,proc.stderr
    result=json.loads((tmp_path/'result.json').read_text())
    assert result['status']=='completed'
    assert sf.info(output).frames==24000
