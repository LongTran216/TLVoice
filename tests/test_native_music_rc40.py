import json, sys, wave, threading
from pathlib import Path
from types import SimpleNamespace
import pytest
from vnvoice import native_music as m

@pytest.mark.parametrize('duration',[15,30])
def test_request(duration):
    req=m.request_data(duration)
    assert req['duration']==duration and req['lyrics']=='[Instrumental]' and req['output_format']=='wav16'
    assert req['synth_model']==''
    assert m.request_data(duration,True,lyrics='Lời của tôi')['lyrics']=='Lời của tôi'

def test_missing(tmp_path):
    assert not m.verify(tmp_path)['ready']
    with pytest.raises(RuntimeError):m.benchmark(tmp_path,tmp_path/'reports')
    assert not (tmp_path/'reports').exists()

def test_install_resume_and_hash(tmp_path,monkeypatch):
    from vnvoice import asr_setup
    import hashlib
    model=b'GGUF'+b'x'*2048
    monkeypatch.setattr(m,'MODELS',{'test.gguf':hashlib.sha256(model).hexdigest()})
    monkeypatch.setattr(m,'BINARIES',('ace-synth.exe',))
    calls=[]
    def fetch(url,part,**kw):
        calls.append(url);part.write_bytes(model if url.endswith('.gguf') else b'MZ'+b'x'*2048)
        assert kw['limit']>1024
    monkeypatch.setattr(asr_setup,'download',fetch)
    monkeypatch.setattr(m.subprocess,'run',lambda *a,**k:SimpleNamespace(stdout=b'--device --request --models',stderr=b''))
    assert m.install(tmp_path)['ready'];assert len(calls)==2
    assert m.install(tmp_path)['ready'];assert len(calls)==2
    (tmp_path/'models'/'test.gguf').write_bytes(b'GGUF'+b'y'*2048)
    assert not m.verify(tmp_path,deep=True)['ready']
    assert m.install(tmp_path)['ready'];assert len(calls)==3

def test_real_subprocess_contract(tmp_path,monkeypatch):
    monkeypatch.setattr(m,'verify',lambda *a,**k:{'ready':True})
    monkeypatch.setattr(m,'MIN_RAM',0)
    monkeypatch.setattr(m.psutil,'virtual_memory',lambda:SimpleNamespace(available=8*1024**3))
    original=m.subprocess.Popen
    code="import wave,sys; w=wave.open('request0.wav','wb');w.setparams((2,2,48000,0,'NONE',''));w.writeframes(b'\\x01\\x00\\x02\\x00'*720000);w.close()"
    def spawn(cmd,**kw):
        assert '--device' in cmd and cmd[cmd.index('--device')+1]=='CPU'
        assert json.loads(Path(cmd[cmd.index('--request')+1]).read_text())['duration']==15
        return original([sys.executable,'-c',code],**kw)
    monkeypatch.setattr(m.subprocess,'Popen',spawn)
    out=Path(m.benchmark(tmp_path,tmp_path/'out'))
    r=json.loads(out.read_text());assert r['status']=='generated_needs_listening' and r['actual_seconds']==15
    assert r['peak_sampled_rss_mib']>=0

def test_cpu_only_files():
    assert all('cuda' not in x and 'vulkan' not in x for x in m.BINARIES)
    assert len(m.MODELS)==3

@pytest.mark.parametrize('kwargs',[{'bpm':0},{'seed':-1},{'steps':17}])
def test_invalid_music_parameters(kwargs):
    with pytest.raises(ValueError):m.request_data(**kwargs)

def test_music_parameters_and_registry_default():
    r=m.request_data(30,True,'Nhạc Pop balad','Lời thử',bpm=100,seed=12,steps=6)
    assert r['synth_model']=='' and r['bpm']==100 and r['seed']==12 and r['inference_steps']==6

def test_registry_rejects_unexpected_models(tmp_path):
    folder=tmp_path/'models';folder.mkdir();(folder/'unexpected.gguf').write_bytes(b'GGUF')
    r=m.verify(tmp_path)
    assert not r['ready'] and any('unexpected.gguf' in issue for issue in r['issues'])

def test_registry_failure_reproduction(tmp_path,monkeypatch):
    # Simulated CLI rejects explicit identifiers as in the user's RC40 log.
    # It accepts the documented empty default; this is not real GGUF inference.
    monkeypatch.setattr(m,'verify',lambda *a,**k:{'ready':True})
    monkeypatch.setattr(m,'MIN_RAM',0)
    monkeypatch.setattr(m.psutil,'virtual_memory',lambda:SimpleNamespace(available=8*1024**3))
    original=m.subprocess.Popen
    code="import json,sys,wave; r=json.load(open(sys.argv[1],encoding='utf-8')); assert r['synth_model']=='', 'FATAL: synth_model not found in registry'; w=wave.open('request0.wav','wb');w.setparams((2,2,48000,0,'NONE',''));w.writeframes(b'\\x01\\x00\\x02\\x00'*1440000);w.close()"
    monkeypatch.setattr(m.subprocess,'Popen',lambda cmd,**kw:original([sys.executable,'-c',code,cmd[cmd.index('--request')+1]],**kw))
    events=[]
    out=Path(m.benchmark(tmp_path,tmp_path/'out',30,True,'Nhạc Pop balad',progress=lambda *args:events.append(args)))
    r=json.loads(out.read_text());assert r['actual_seconds']==30 and r['model_selection']=='automatic_known_bundle'
    assert events[0][2].startswith('Kiểm tra') and events[-1][2]=='Kiểm tra WAV đầu ra'

def test_worker_fatal_detail(tmp_path,monkeypatch):
    monkeypatch.setattr(m,'verify',lambda *a,**k:{'ready':True})
    monkeypatch.setattr(m,'MIN_RAM',0)
    monkeypatch.setattr(m.psutil,'virtual_memory',lambda:SimpleNamespace(available=8*1024**3))
    original=m.subprocess.Popen
    monkeypatch.setattr(m.subprocess,'Popen',lambda cmd,**kw:original([sys.executable,'-c',"import sys; print('[Ace-Synth] FATAL: registry rejected model'); sys.exit(1)"],**kw))
    with pytest.raises(RuntimeError,match='registry rejected model'):m.benchmark(tmp_path,tmp_path/'out')
    r=json.loads(next((tmp_path/'out').glob('*/benchmark.json')).read_text())
    assert r['status']=='failed' and 'registry rejected model' in r['worker_tail']
