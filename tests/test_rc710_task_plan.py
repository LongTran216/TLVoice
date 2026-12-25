import pytest
from vnvoice.autonomous import signature
from vnvoice.production_director import StageDirector


def setup(tmp_path):
    graph = {'export': ('a','b'), 'a': (), 'b': (), 'other': ()}
    paths = {n: tmp_path/n for n in graph}
    for n,p in paths.items(): p.write_text(n)
    state = {'completed': {n:signature(p) for n,p in paths.items()}}
    return StageDirector(state,graph), paths


def test_plan_propagates_only_affected_branch(tmp_path):
    d,paths=setup(tmp_path)
    paths['a'].write_text('changed')
    before=dict(d.state['completed'])
    plan=d.plan(paths,check=lambda:None,signature=signature)
    assert plan['execute']==2 and plan['verify_reuse']==2
    assert plan['stages']['export']['reason']=='dependency_scheduled'
    assert d.state['completed']==before and not d.verified


def test_plan_missing_checkpoint(tmp_path):
    d,paths=setup(tmp_path); del d.state['completed']['b']
    assert d.plan(paths,check=lambda:None,signature=signature)['stages']['b']['reason']=='no_checkpoint'


def test_plan_unreadable(tmp_path):
    d,paths=setup(tmp_path)
    def sig(p):
        if p==paths['a']: raise PermissionError('locked')
        return signature(p)
    plan=d.plan(paths,check=lambda:None,signature=sig)
    assert plan['blocked']==1 and plan['stages']['export']['action']=='deferred'


def test_plan_is_not_validation(tmp_path):
    d,paths=setup(tmp_path)
    assert d.plan(paths,check=lambda:None,signature=signature)['verify_reuse']==4
    def validate(p):
        if p.read_text()=='a': raise ValueError('bad')
    d.run('a',paths['a'],lambda p:p.write_text('new'),validate,check=lambda:None,signature=signature,persist=lambda:None,report=lambda n:None)
    r=d.state['performance']['stages']['a']
    assert r['planned_action']=='verify_reuse' and r['status']=='executed'


def test_plan_cancel(tmp_path):
    d,paths=setup(tmp_path)
    def check(): raise InterruptedError()
    with pytest.raises(InterruptedError): d.plan(paths,check=check,signature=signature)
    assert 'task_plan' not in d.state


def test_production_plan_resume_and_repair(tmp_path):
    import shutil, subprocess, json
    from pathlib import Path
    from vnvoice.autonomous import Production, run_production
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        pytest.skip('FFmpeg required')
    source=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=320x240:d=2','-c:v','libx264',str(source)],check=True)
    srt=tmp_path/'input.srt'; srt.write_text('1\n00:00:00,100 --> 00:00:01,500\nHello\n',encoding='utf-8')
    cfg=Production(str(source),str(tmp_path/'projects'),str(srt),dub=False)
    out=Path(run_production(cfg)); manifest=out.parent/'production.json'
    def state(): return json.loads(manifest.read_text(encoding='utf-8'))
    assert state()['task_plan']['execute']==4
    run_production(cfg)
    assert state()['task_plan']['verify_reuse']==4
    assert state()['performance']['reused']==4
    (out.parent/'captions.ass').unlink()
    run_production(cfg)
    assert state()['task_plan']['execute']==2
    assert state()['performance']['executed']==2
    assert state()['performance']['reused']==2
