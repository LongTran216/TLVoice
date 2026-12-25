import json
from pathlib import Path
import pytest
from vnvoice import autonomous as a, batch_production as b
from vnvoice.production_director import StageDirector

@pytest.mark.parametrize('completed', [{}, {'asr':['new']}])
def test_torn_manifest_prefers_newer_backup(tmp_path, monkeypatch, completed):
    p=tmp_path/'production.json'
    state={'completed':{'asr':['old'], 'export':['old']}}
    a.persist_production_manifest(p,state)
    state['completed']=completed
    real=a.atomic_json
    def interrupted(path, value):
        if path==p: raise OSError('interrupted primary commit')
        real(path,value)
    monkeypatch.setattr(a,'atomic_json',interrupted)
    with pytest.raises(OSError): a.persist_production_manifest(p,state)
    assert a.restore_production_manifest(p)==(state,'backup')
    assert json.loads(p.read_text())['completed'] != completed

@pytest.mark.parametrize('older', [True, False])
def test_versioned_primary_precedence(tmp_path, older):
    p=tmp_path/'production.json'; state={'completed':{}}
    a.persist_production_manifest(p,state)
    first=dict(state)
    if older:
        a.persist_production_manifest(p,state)
        a.atomic_json(p.with_name('production.backup.json'),first)
    assert a.restore_production_manifest(p)==(state,'primary')

@pytest.mark.parametrize('bad',[True,0,-1,'2'])
def test_bad_generation_not_reused(tmp_path,bad):
    p=tmp_path/'production.json'; state={'completed':{}}
    a.persist_production_manifest(p,state)
    a.atomic_json(p,{'completed':{'x':['bad']},'checkpoint_generation':bad})
    assert a.restore_production_manifest(p)==(state,'backup')

@pytest.mark.parametrize('fault',['callback','mutation','persist'])
def test_failed_commit_does_not_claim_completion(tmp_path,fault):
    state={'completed':{'child':['old'], 'other':['valid']}}
    d=StageDirector(state,{'a':(), 'child':('a',), 'other':()})
    p=tmp_path/'a'; writes=[]
    def persist():
        writes.append(1)
        if fault=='persist' and len(writes)==2: raise OSError('disk failure')
    def commit(*args):
        if fault=='callback': raise RuntimeError('metadata failure')
        if fault=='mutation': p.write_text('changed during commit')
    with pytest.raises((ValueError,RuntimeError,OSError)):
        d.run('a',p,lambda p:p.write_text('valid'),lambda p:None,check=lambda:None,
              signature=a.signature,persist=persist,report=lambda _:None,on_commit=commit)
    assert state['completed']=={'other':['valid']}
    assert state['performance']['executed']==0
    assert state['performance']['stages']['a']['status']=='failed_or_interrupted'
    assert not d.verified

def test_batch_config_changes_during_runner(tmp_path,monkeypatch):
    source=tmp_path/'source.mp4'; source.write_bytes(b'source')
    queue=tmp_path/'batch.json'
    b.create_batch(queue,[a.Production(str(source),str(tmp_path),dub=False)])
    effective=['before']
    monkeypatch.setattr(b,'config_signature',lambda c:effective[0])
    def run(c,**kw):
        effective[0]='after'
        return c.source
    assert b.run_batch(queue,runner=run)['failed']==1
    assert not json.loads(queue.read_text())['jobs'][0].get('output_signature')

def test_interruption_during_first_upgrade_write(tmp_path,monkeypatch):
    p=tmp_path/'production.json'
    a.atomic_json(p,{'completed':{'old':['stamp']}})
    state={'completed':{}}
    real=a.atomic_json
    def interrupted(path,value):
        if path==p: raise OSError('interrupted upgrade')
        real(path,value)
    monkeypatch.setattr(a,'atomic_json',interrupted)
    with pytest.raises(OSError): a.persist_production_manifest(p,state)
    assert a.restore_production_manifest(p)==(state,'backup')

def test_native_resume_preserves_independent_verified_stages(tmp_path,monkeypatch):
    import shutil, subprocess
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg required')
    source=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=320x240:d=2','-c:v','libx264',str(source)],check=True)
    srt=tmp_path/'input.srt'; srt.write_text('1\n00:00:00,100 --> 00:00:01,500\nHello\n',encoding='utf-8')
    cfg=a.Production(str(source),str(tmp_path/'projects'),str(srt),dub=False)
    out=Path(a.run_production(cfg)); p=out.parent/'production.json'
    state=json.loads(p.read_text()); generation=state['checkpoint_generation']
    # Simulate interruption between backup and primary during export invalidation.
    state['completed'].pop('Xuất video')
    state['status']='running'
    real=a.atomic_json
    def interrupted(path,value):
        if path==p: raise OSError('interrupted invalidation')
        real(path,value)
    with monkeypatch.context() as m:
        m.setattr(a,'atomic_json',interrupted)
        with pytest.raises(OSError): a.persist_production_manifest(p,state)
    assert Path(a.run_production(cfg))==out
    resumed=json.loads(p.read_text())
    assert resumed['checkpoint_origin']=='backup'
    assert resumed['checkpoint_generation']>generation+1
    assert resumed['performance']['reused']==3
    assert resumed['performance']['executed']==1
    assert resumed['status']=='completed'
