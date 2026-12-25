from pathlib import Path
import pytest
from vnvoice.production_director import StageDirector
from vnvoice.autonomous import signature


def make(tmp_path):
    graph = {'export': ('a', 'b'), 'a': (), 'b': (), 'other': ()}
    paths = {n: tmp_path/n for n in graph}
    return StageDirector({'completed': {}}, graph), paths


def test_blocked_destination_without_checkpoint(tmp_path):
    d, paths = make(tmp_path)
    paths['export'].mkdir()
    plan = d.plan(paths, check=lambda: None, signature=signature)
    assert plan['stages']['export']['reason'] == 'output_not_regular_file'
    assert plan['blockers'] == [{'stage':'export','reason':'output_not_regular_file','affected_stages':['export']}]
    with pytest.raises(RuntimeError, match='export'):
        d.require_executable_plan(plan)
    assert not d.verified and not d.state['completed']


def test_multiple_root_causes_and_independent_branch(tmp_path):
    d, paths = make(tmp_path)
    for n in ('a','b'): paths[n].write_text('old')
    def sig(p):
        if p in (paths['a'],paths['b']): raise PermissionError('locked')
        return signature(p)
    plan = d.plan(paths, check=lambda: None, signature=sig)
    assert plan['stages']['export']['root_causes'] == ['a','b']
    assert plan['stages']['other']['action'] == 'execute'
    assert len(plan['blockers']) == 2


def test_resume_after_fix_preserves_checkpoint(tmp_path):
    d, paths = make(tmp_path)
    paths['a'].write_text('ok')
    d.state['completed']['a'] = signature(paths['a'])
    paths['export'].mkdir()
    plan = d.plan(paths, check=lambda: None, signature=signature)
    with pytest.raises(RuntimeError): d.require_executable_plan(plan)
    paths['export'].rmdir()
    plan = d.plan(paths, check=lambda: None, signature=signature)
    d.require_executable_plan(plan)
    assert plan['stages']['a']['action'] == 'verify_reuse'


def test_real_production_preflight(tmp_path, monkeypatch):
    import json, shutil, subprocess
    from vnvoice.autonomous import Production, run_production
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg required')
    source=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=320x240:d=2','-c:v','libx264',str(source)],check=True)
    srt=tmp_path/'input.srt'; srt.write_text('1\n00:00:00,100 --> 00:00:01,500\nHello\n',encoding='utf-8')
    cfg=Production(str(source),str(tmp_path/'projects'),str(srt),dub=False)
    out=Path(run_production(cfg)); manifest=out.parent/'production.json'
    out.unlink(); out.mkdir()
    (out.parent/'captions.ass').unlink()
    with pytest.raises(RuntimeError, match='Xuất video'): run_production(cfg)
    state=json.loads(manifest.read_text(encoding='utf-8'))
    assert state['performance']['executed']==0 and state['performance']['reused']==0
    assert not (out.parent/'captions.ass').exists()
    out.rmdir()
    assert Path(run_production(cfg)).is_file()
