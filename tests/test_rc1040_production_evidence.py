import importlib.util
import json
from pathlib import Path
import pytest
from test_rc177_production_acceptance import acceptance
from vnvoice import __version__
from vnvoice.model_smoke_evidence import speech_sha256, valid_metrics


def sample(engine='asr'):
    return dict(schema=1, version=__version__, frozen=False, engine=engine, model='small',
                status='passed', seconds=1., speech_sha256='a'*64,
                metrics={'duration':.5,'sample_rate':24000} if engine=='tts' else
                {'speech_seconds':1., 'segments' if engine=='asr' else 'turns':2})


@pytest.mark.parametrize('engine', ['tts','asr','sherpa'])
def test_valid_source_evidence(tmp_path, engine):
    path=tmp_path/'evidence.json'; path.write_text(json.dumps(sample(engine)))
    row=acceptance.verify_model_evidence({'status':'passed'},path,engine,'small',__version__,'a'*64)
    assert row['status']=='passed' and row['model_evidence']==path.name and row['model_metrics']==sample(engine)['metrics']


@pytest.mark.parametrize('patch', [None, {'schema':True}, {'frozen':True}, {'version':'old'}, {'engine':'sherpa'}, {'model':'tiny'}, {'status':'failed'}, {'speech_sha256':'b'*64}, {'seconds':float('nan')}, {'metrics':{'segments':True,'speech_seconds':1}}, {'metrics':{'segments':2,'speech_seconds':31}}, {'metrics':{'segments':0,'speech_seconds':1}}])
def test_invalid_evidence_cannot_pass(tmp_path, patch):
    path=tmp_path/'asr.json'
    if patch is not None:
        path.write_text(json.dumps(sample()|patch))
    row=acceptance.verify_model_evidence({'status':'passed','model_evidence':'old','model_metrics':{}},path,'asr','small',__version__,'a'*64)
    assert row['status']=='incomplete' and 'model_evidence' not in row and 'model_metrics' not in row


def test_process_timeout_not_promoted(tmp_path):
    path=tmp_path/'asr.json';path.write_text(json.dumps(sample()))
    row=acceptance.verify_model_evidence({'status':'timeout'},path,'asr','small',__version__,'a'*64)
    assert row['status']=='timeout' and 'model_evidence' not in row


@pytest.fixture
def worker():
    spec=importlib.util.spec_from_file_location('rc1040_source_worker', Path(__file__).resolve().parents[1]/'scripts/production_model_smoke.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


@pytest.mark.parametrize('scenario', ['ok','changed','wrong_digest','bad_metrics','error'])
def test_worker_evidence_and_scratch(tmp_path,monkeypatch,worker,scenario):
    speech=tmp_path/'sample.wav';speech.write_bytes(b'fixture')
    digest=speech_sha256(speech);path=tmp_path/'asr.json';calls=[]
    def inference(engine,source,model,scratch):
        calls.append(1);assert not list(Path(scratch).iterdir())
        (Path(scratch)/'asr-speech.wav').write_bytes(b'generated')
        if scenario=='changed':speech.write_bytes(b'changed')
        if scenario=='error':raise RuntimeError('inference error')
        return {'segments':0 if scenario=='bad_metrics' else 2,'speech_seconds':1.}
    monkeypatch.setattr(worker,'run_model_smoke',inference)
    code=worker.main(['asr',str(speech),'small',str(tmp_path),'--evidence',str(path),'--speech-sha256','b'*64 if scenario=='wrong_digest' else digest])
    report=json.loads(path.read_text());assert code==(0 if scenario=='ok' else 1)
    assert report['status']==('passed' if scenario=='ok' else 'failed')
    assert len(calls)==(0 if scenario=='wrong_digest' else 1)
    assert not list(tmp_path.glob('model-smoke-*'))
    with pytest.raises(SystemExit):worker.main(['asr',str(speech),'small',str(tmp_path),'--evidence',str(path),'--speech-sha256',digest])


def test_shared_metrics_reject_unknown_engine_and_overflow():
    assert not valid_metrics({'turns':1,'speech_seconds':1},'unknown')
    assert not valid_metrics({'duration':10**1000,'sample_rate':24000},'tts')


@pytest.mark.parametrize('scenario', ['valid','missing','mutated'])
def test_production_acceptance_fails_closed(tmp_path,monkeypatch,scenario):
    speech=tmp_path/'sample.wav';speech.write_bytes(b'fixture')
    output=tmp_path/'report'
    monkeypatch.setattr(acceptance,'regression_groups',lambda root,size:[[root/'tests/test_a.py']])
    def probe(name,command,env,timeout,folder):
        if name=='regression':
            (folder/'regression.xml').write_text('<testsuite tests="1" failures="0" errors="0" skipped="0"><testcase name="ok"/></testsuite>')
            files=json.loads((folder/(name+'.plan.json')).read_text())
            (folder/(name+'.execution.json')).write_text(json.dumps(dict(schema=1,files=files,collected={files[0]:1},passed={files[0]:1},collection_finished=True,deselected=0,collection_errors=0,anomalies=0,exit_code=0)))
        if name in ('tts','asr','sherpa') and not (scenario=='missing' and name=='asr'):
            digest=command[command.index('--speech-sha256')+1]
            (folder/(name+'.json')).write_text(json.dumps(sample(name)|{'speech_sha256':digest}))
        if name=='dpi':
            dpi=folder/'dpi';dpi.mkdir();rows=[]
            for scale in ('1','1.25','1.5','1.75','2'):
                report=f'scale_{scale}.json';rows.append(dict(scale=scale,exit=0,valid=True,report=report))
                (dpi/report).write_text(json.dumps(dict(status='SMOKE_PASS',qt_scale_factor=scale,checks=[{'ok':True}])))
            (dpi/'summary.json').write_text(json.dumps({'results':rows}))
            if scenario=='mutated':speech.write_bytes(b'changed')
        return {'name':name,'status':'passed','exit_code':0}
    monkeypatch.setattr(acceptance,'run_probe',probe)
    assert acceptance.main(['--output',str(output),'--tests','--models','--speech',str(speech)])==(0 if scenario=='valid' else 2)
    data=json.loads((output/'acceptance.json').read_text());probes={p['name']:p for p in data['probes']}
    assert data['release_certified'] is False
    assert probes['asr']['status']==('incomplete' if scenario=='missing' else 'passed')
    assert probes['speech_integrity']['status']==('failed' if scenario=='mutated' else 'passed')
