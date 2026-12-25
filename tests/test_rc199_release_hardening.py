import importlib.util
from pathlib import Path
from vnvoice import __version__

ROOT = Path(__file__).resolve().parents[1]

def test_portable_verifier_checks_current_executable(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location('portable_verify_rc199', ROOT/'portable_build/verify_portable.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    expected = 'VNVoice_Studio_18_RC' + __version__.split('rc')[-1] + '.exe'
    (tmp_path/expected).write_bytes(b'fixture')
    assert 'exe' not in mod.verify(tmp_path)
    (tmp_path/expected).unlink()
    (tmp_path/'VNVoice_Studio_18_RC190.exe').write_bytes(b'old')
    assert 'exe' in mod.verify(tmp_path)


def test_acceptance_profiles_and_version(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location('acceptance_rc199', ROOT/'scripts/production_acceptance.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    import json
    profiles = {}
    monkeypatch.setattr(mod, 'regression_groups', lambda root, size: [[root/'tests/test_a.py']])
    def probe(name, command, env, timeout, folder):
        profiles[name] = env['VNVOICE_DATA_DIR']
        if name == 'regression':
            (folder/'regression.xml').write_text('<testsuite tests="1" failures="0" errors="0" skipped="0"><testcase name="ok"/></testsuite>')
            files=json.loads((folder/(name+'.plan.json')).read_text())
            (folder/(name+'.execution.json')).write_text(json.dumps(dict(schema=1,files=files,collected={files[0]:1},passed={files[0]:1},collection_finished=True,deselected=0,collection_errors=0,anomalies=0,exit_code=0)))
        if name in ('tts','asr','sherpa'):
            digest = command[command.index('--speech-sha256')+1]
            metrics = {'duration':1.,'sample_rate':24000} if name == 'tts' else {'speech_seconds':1., ('segments' if name == 'asr' else 'turns'):1}
            (folder/(name+'.json')).write_text(json.dumps(dict(schema=1,version=__version__,frozen=False,engine=name,model='small',status='passed',seconds=1.,speech_sha256=digest,metrics=metrics)))
        if name == 'dpi':
            (folder/'dpi').mkdir()
            (folder/'dpi'/'summary.json').write_text(json.dumps({'results':[{'scale':s,'exit':0,'valid':True,'report':f'scale_{s}.json'} for s in ('1','1.25','1.5','1.75','2')]}))
            for scale in ('1','1.25','1.5','1.75','2'):
                (folder/'dpi'/f'scale_{scale}.json').write_text(json.dumps({'status':'SMOKE_PASS','qt_scale_factor':scale,'checks':[{'ok':True}]}))
        return {'name': name, 'status': 'passed'}
    monkeypatch.setattr(mod, 'run_probe', probe)
    speech = tmp_path/'speech.wav'
    speech.write_bytes(b'fixture')
    out = tmp_path/'report'
    assert mod.main(['--output',str(out),'--tests','--models','--speech',str(speech)]) == 0
    report = json.loads((out/'acceptance.json').read_text())
    assert report['source_version'] == __version__
    # Schema 10 also requires regression execution evidence.
    assert report["schema"] == 10
    assert report['source_sha256']
    assert {'target_python','target_os','package_version','source_integrity'} <= {p['name'] for p in report['probes']}
    assert report['release_certified'] is False
    assert profiles['startup'] != profiles['regression'] != profiles['tts']
    assert profiles['asr'] == profiles['sherpa'] == profiles['tts']


def test_idle_reclaim_handles_engine_without_lifecycle(monkeypatch):
    from vnvoice import resource_runtime as runtime, service
    monkeypatch.setattr(service, 'engine', object())
    monkeypatch.setattr(runtime, 'should_release_idle_tts', lambda *args: True)
    assert runtime.reclaim_idle_tts() is False
