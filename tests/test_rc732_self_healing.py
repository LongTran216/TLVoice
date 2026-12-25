import json
import shutil
import subprocess
from pathlib import Path
import pytest
from vnvoice.autonomous import (restore_production_manifest, persist_production_manifest,
                                Production, run_production)

@pytest.mark.parametrize('damage', ['missing', 'corrupt'])
def test_restore_snapshot(tmp_path, damage):
    p = tmp_path/'production.json'
    state = {'completed': {'a': ['stamp']}}
    persist_production_manifest(p, state)
    if damage == 'missing': p.unlink()
    else: p.write_text('{')
    assert restore_production_manifest(p) == (state, 'backup')
    assert bool(list(tmp_path.glob('production.corrupt.*'))) == (damage == 'corrupt')


def test_primary_authoritative(tmp_path):
    p = tmp_path/'production.json'
    persist_production_manifest(p, {'completed': {'a': ['old']}})
    p.write_text('{"completed": {}}')
    assert restore_production_manifest(p) == ({'completed': {}}, 'primary')


def test_read_error_not_corruption(tmp_path, monkeypatch):
    p = tmp_path/'production.json'
    persist_production_manifest(p, {'completed': {}})
    read = Path.read_text
    def deny(self, *a, **kw):
        if self == p: raise PermissionError('locked')
        return read(self, *a, **kw)
    monkeypatch.setattr(Path, 'read_text', deny)
    with pytest.raises(PermissionError): restore_production_manifest(p)
    assert p.exists()


def test_both_corrupt(tmp_path):
    p = tmp_path/'production.json'
    persist_production_manifest(p, {'completed': {}})
    p.write_text('[]'); p.with_name('production.backup.json').write_text('null')
    assert restore_production_manifest(p) == (None, 'fresh')
    assert len(list(tmp_path.glob('*.corrupt.*'))) == 2


def test_real_resume(tmp_path):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg required')
    source=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=320x240:d=2','-c:v','libx264',str(source)],check=True)
    srt=tmp_path/'input.srt'; srt.write_text('1\n00:00:00,100 --> 00:00:01,500\nHello\n',encoding='utf-8')
    cfg=Production(str(source),str(tmp_path/'projects'),str(srt),dub=False)
    out=Path(run_production(cfg)); p=out.parent/'production.json'
    p.write_text('{')
    assert Path(run_production(cfg)) == out
    state=json.loads(p.read_text())
    assert state['checkpoint_origin']=='backup'
    assert state['performance']['executed']==0
    assert state['performance']['reused']==4
    p.unlink(); (out.parent/'captions.ass').unlink()
    run_production(cfg)
    state=json.loads(p.read_text())
    assert state['checkpoint_origin']=='backup'
    assert state['performance']['executed']==2
    assert state['performance']['reused']==2
