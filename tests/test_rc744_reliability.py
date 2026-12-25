import copy
import json
import shutil
import subprocess
from pathlib import Path
import pytest
from vnvoice import autonomous as a
from vnvoice.production_director import StageDirector
from vnvoice.pipeline_eta import PipelineETA


def test_eta_committed_with_output(tmp_path):
    state={'completed': {}}
    eta=PipelineETA(['a']); state['eta_history']=eta.history
    d=StageDirector(state, {'a': ()}); snapshots=[]
    p=tmp_path/'a'
    def action(path):
        assert snapshots[-1]['completed']=={}
        path.write_text('valid')
    d.run('a',p,action,lambda p: None,check=lambda:None,signature=a.signature,
          persist=lambda:snapshots.append(copy.deepcopy(state)),report=lambda n:None,on_commit=eta.completed)
    assert len(snapshots)==2
    assert snapshots[-1]['completed']['a']==a.signature(p)
    assert snapshots[-1]['eta_history']['a']>0


def test_failed_validation_no_commit_callback(tmp_path):
    d=StageDirector({'completed':{}},{'a':()}); calls=[]
    def invalid(p): raise ValueError('invalid')
    with pytest.raises(ValueError):
        d.run('a',tmp_path/'a',lambda p:p.write_text('x'),invalid,check=lambda:None,
              signature=a.signature,persist=lambda:None,report=lambda n:None,on_commit=lambda *x:calls.append(x))
    assert not calls and not d.state['completed']


def fixture_config(tmp_path):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg required')
    src=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=320x240:d=2','-c:v','libx264',str(src)],check=True)
    srt=tmp_path/'input.srt'; srt.write_text('1\n00:00:00,100 --> 00:00:01,500\nHello\n',encoding='utf-8')
    return a.Production(str(src),str(tmp_path/'projects'),str(srt),dub=False)


def test_real_workflow_writes(tmp_path,monkeypatch):
    cfg=fixture_config(tmp_path); writes=[]; original=a.atomic_json
    def spy(p,s):
        if Path(p).name in ('production.json','production.backup.json'): writes.append(Path(p).name)
        return original(p,s)
    monkeypatch.setattr(a,'atomic_json',spy)
    out=Path(a.run_production(cfg)); manifest=out.parent/'production.json'
    assert len(writes)==20
    assert writes==['production.backup.json','production.json']*10
    state=json.loads(manifest.read_text()); assert state['performance']['executed']==4
    assert len(state['eta_history'])==4
    assert manifest.read_bytes()==manifest.with_name('production.backup.json').read_bytes()
    writes.clear(); a.run_production(cfg)
    assert len(writes)==12
    assert json.loads(manifest.read_text())['performance']['reused']==4


def test_checkpoint_failure_does_not_mask_original(tmp_path,monkeypatch):
    cfg=fixture_config(tmp_path); calls=[]
    def fail(*args):
        calls.append(1)
        if len(calls)==1: raise OSError('initial checkpoint error')
        raise OSError('secondary checkpoint error')
    monkeypatch.setattr(a,'persist_production_manifest',fail)
    with pytest.raises(OSError,match='initial checkpoint error') as exc:
        a.run_production(cfg)
    assert any('secondary checkpoint error' in note for note in exc.value.__notes__)
    assert len(calls)==2
