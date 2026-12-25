"""Test evidence and launcher contracts; model inference remains a Windows trial."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from contextlib import contextmanager
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('portable_runtime_acceptance', ROOT/'scripts/verify_portable_runtime.py')
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)


def evidence(engine='tts'):
    return dict(schema=1, version=verify.__version__, frozen=True, engine=engine, model='small', status='passed', seconds=1., metrics={'duration':.5,'sample_rate':24000} if engine=='tts' else {'speech_seconds':3., ('segments' if engine=='asr' else 'turns'):2})


@pytest.mark.parametrize('engine',verify.ENGINES)
def test_valid_result(engine):
    assert verify.valid_result(evidence(engine),engine,'small')


@pytest.mark.parametrize('change', [{'frozen':False},{'seconds':float('nan')},{'seconds':0},{'version':'old'},{'model':'base'},{'engine':'asr'},{'schema':2},{'status':'failed'},{'metrics':{}},{'metrics':{'duration':.5,'sample_rate':True}}])
def test_reject_invalid_result(change):
    assert not verify.valid_result(evidence()|change,'tts','small')


@pytest.mark.parametrize('scenario,expected', [('valid','passed'),('missing','failed'),('exit','failed'),('wrong','failed'),('timeout','timeout')])
def test_run_engine_requires_exit_and_evidence(tmp_path,monkeypatch,scenario,expected):
    @contextmanager
    def spawn(command,**kwargs):
        path=Path(command[-1]); request=json.loads(path.read_text())
        assert command[1:3]==['--vnvoice-worker','model_smoke']
        assert request['engine']=='asr' and request['model']=='small'
        assert kwargs['env']['HF_HUB_OFFLINE']=='1'
        if scenario!='missing':
            data=evidence('asr');data['frozen']=scenario!='wrong'
            (path.parent/'result.json').write_text(json.dumps(data))
        class Process:
            def wait(self,timeout):
                if scenario=='timeout': raise subprocess.TimeoutExpired(command,timeout)
                return 1 if scenario=='exit' else 0
        yield Process()
    monkeypatch.setattr(verify,'managed_popen',spawn)
    assert verify.run_engine(tmp_path/'app.exe',tmp_path/'result',tmp_path/'sample.wav','small','asr',1)['status']==expected


def test_model_worker_result_and_cleanup(tmp_path,monkeypatch):
    from vnvoice import model_smoke_worker, model_smoke
    sample=tmp_path/'sample.wav';sample.touch()
    req=tmp_path/'request.json';req.write_text(json.dumps(dict(engine='tts',model='small',speech=str(sample))))
    monkeypatch.setattr(sys,'argv',['app',str(req)])
    for key in ('VNVOICE_DATA_DIR','HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE','HF_DATASETS_OFFLINE','VNVOICE_INSTALL_OFFLINE','HF_HUB_DISABLE_TELEMETRY','PYTHON_KEYRING_BACKEND'):
        monkeypatch.setenv(key,'test')
    def mock(engine,speech,model,scratch,portable_root=None):
        assert os.environ['VNVOICE_DATA_DIR']==str(tmp_path/'profile')
        assert os.environ['HF_HUB_OFFLINE']=='1'
        Path(scratch,'fixture.wav').touch()
        return {'duration':1.,'sample_rate':24000}
    monkeypatch.setattr(model_smoke,'run_model_smoke',mock)
    assert model_smoke_worker.main()==0
    report=json.loads((tmp_path/'result.json').read_text())
    assert report['frozen'] is False and report['status']=='passed'
    assert not list(tmp_path.glob('media-*'))
    assert model_smoke_worker.main()==2


def test_worker_failure_and_dispatch(tmp_path,monkeypatch):
    from vnvoice import model_smoke_worker, model_smoke, worker_entry
    sample=tmp_path/'sample.wav';sample.touch()
    req=tmp_path/'request.json';req.write_text(json.dumps(dict(engine='tts',model='small',speech=str(sample))))
    for key in ('VNVOICE_DATA_DIR','HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE','HF_DATASETS_OFFLINE','VNVOICE_INSTALL_OFFLINE','HF_HUB_DISABLE_TELEMETRY','PYTHON_KEYRING_BACKEND'):
        monkeypatch.setenv(key,'test')
    def fail(*args,**kwargs): raise RuntimeError('model missing')
    monkeypatch.setattr(model_smoke,'run_model_smoke',fail)
    assert worker_entry.dispatch_worker(['app','--vnvoice-worker','model_smoke',str(req)])==1
    data=json.loads((tmp_path/'result.json').read_text()); assert data['status']=='failed' and 'model missing' in data['error']


def test_real_launcher_invalid_smoke_no_gui(tmp_path):
    req=tmp_path/'request.json';req.write_text('{}')
    original=tmp_path/'original_data'
    proc=subprocess.run([sys.executable,str(ROOT/'run_vnvoice.py'),'--vnvoice-worker','model_smoke',str(req)],env=dict(os.environ,VNVOICE_DATA_DIR=str(original)),capture_output=True,timeout=15)
    assert proc.returncode==2,proc.stderr
    assert not original.exists()
    assert not (tmp_path/'result.json').exists()


def test_cli_refuses_non_windows(tmp_path,monkeypatch):
    monkeypatch.setattr(sys,'platform','linux')
    with pytest.raises(SystemExit) as e:
        verify.main(['--portable',str(tmp_path),'--speech',str(tmp_path/'speech.wav'),'--output',str(tmp_path/'result')])
    assert e.value.code==2 and not (tmp_path/'result').exists()


def test_shared_tts_smoke_validates_waveform(tmp_path,monkeypatch):
    import numpy as np
    import soundfile as sf
    from vnvoice import model_smoke, db, engine
    monkeypatch.setattr(db,'init_db',lambda:None)
    class FakeEngine:
        def synthesize(self,text,out):
            sf.write(out,np.full(2400,.1),24000)
    monkeypatch.setattr(engine,'VieNeuEngine',FakeEngine)
    assert model_smoke.run_model_smoke('tts','unused','small',tmp_path)=={'duration':.1,'sample_rate':24000}
    class SilentEngine:
        def synthesize(self,text,out):
            sf.write(out,np.zeros(2400),24000)
    monkeypatch.setattr(engine,'VieNeuEngine',SilentEngine)
    with pytest.raises(RuntimeError,match='silent'):
        model_smoke.run_model_smoke('tts','unused','small',tmp_path)


@pytest.mark.parametrize('engine,good',[('asr',True),('asr',False),('sherpa',True),('sherpa',False)])
def test_shared_media_smoke_with_real_ffmpeg_and_fake_model(tmp_path,monkeypatch,engine,good):
    import shutil
    import types
    import numpy as np
    import soundfile as sf
    from vnvoice import model_smoke, db, model_manager, runtime_diagnostics, sherpa_models, sherpa_speaker
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        pytest.skip('FFmpeg required for actual media conversion')
    monkeypatch.setattr(db,'init_db',lambda:None)
    monkeypatch.setattr(runtime_diagnostics,'configure_ffmpeg',lambda:None)
    monkeypatch.setattr(runtime_diagnostics,'require_executable',lambda name:ffmpeg)
    sample=tmp_path/'speech.wav'; sf.write(sample,np.sin(np.arange(8000)*.03)*.2,8000)
    monkeypatch.setattr(model_manager,'inspect_model',lambda model,root=None:{'ready':True,'path':str(tmp_path)})
    monkeypatch.setattr(sherpa_models,'require_models',lambda root=None:tmp_path)
    class FakeWhisper:
        def __init__(self,*args,**kwargs):
            assert kwargs['device']=='cpu' and kwargs['local_files_only'] is True
        def transcribe(self,path,**kwargs):
            assert sf.info(path).samplerate==16000
            return [types.SimpleNamespace(start=0,end=.8 if good else 20,text='sample')],None
    def fake_sherpa(request):
        assert sf.info(request['wav']).samplerate==16000
        Path(request['output']).write_text(json.dumps({'turns':[[0,800 if good else 20000,'Speaker 1',None]]}))
    monkeypatch.setitem(sys.modules,'faster_whisper',types.SimpleNamespace(WhisperModel=FakeWhisper))
    monkeypatch.setattr(sherpa_speaker,'run',fake_sherpa)
    if good:
        report=model_smoke.run_model_smoke(engine,str(sample),'small',tmp_path)
        assert report['speech_seconds']==1 and report['segments' if engine=='asr' else 'turns']==1
    else:
        with pytest.raises(RuntimeError):
            model_smoke.run_model_smoke(engine,str(sample),'small',tmp_path)


@pytest.mark.parametrize('scenario,expected',[('pass',0),('failure',2),('inventory',2),('changed',2)])
def test_portable_cli_never_certifies_release(tmp_path,monkeypatch,scenario,expected):
    root=tmp_path/'dist';root.mkdir();exe=root/('VNVoice_Studio_18_RC'+verify.__version__.split('rc')[-1]+'.exe');exe.write_bytes(b'fixture')
    speech=tmp_path/'sample.wav';speech.write_bytes(b'fixture')
    monkeypatch.setattr(sys,'platform','win32')
    monkeypatch.setattr(verify,'verify',lambda root:['missing'] if scenario=='inventory' else [])
    calls=[]
    def run(exe,folder,speech,model,engine,timeout):
        calls.append(engine)
        if scenario=='changed': exe.write_bytes(b'changed')
        return {'engine':engine,'status':'failed' if scenario=='failure' and engine=='asr' else 'passed'}
    monkeypatch.setattr(verify,'run_engine',run)
    output=tmp_path/'report'
    assert verify.main(['--portable',str(root),'--speech',str(speech),'--output',str(output)])==expected
    data=json.loads((output/'portable_runtime.json').read_text())
    assert data['release_certified'] is False and data['network_isolation_verified'] is False
    assert data['status']==('smoke_passed' if scenario=='pass' else 'incomplete')
    assert calls==([] if scenario=='inventory' else list(verify.ENGINES))
