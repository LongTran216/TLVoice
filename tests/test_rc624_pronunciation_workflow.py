from dataclasses import asdict, replace
from pathlib import Path
import json
import shutil
import subprocess
import pytest
from vnvoice.autonomous import Production, run_production
from vnvoice.batch_production import config_signature, create_batch
from vnvoice.batch_settings import validate_options
from vnvoice.video_session_recovery import save_snapshot, load_snapshot


def test_session_roundtrip_and_legacy(tmp_path):
    path = tmp_path/'session.json'
    old = {'schema': 1, 'video': 'x.mp4'}
    save_snapshot(path, old)
    assert load_snapshot(path)[0].get('dub_pronunciation', False) is False
    new = dict(old, dub_pronunciation=True)
    save_snapshot(path, new)
    assert load_snapshot(path) == (new, False)
    with pytest.raises(ValueError):
        save_snapshot(path, dict(old, dub_pronunciation='false'))
    assert load_snapshot(path) == (new, False)
    save_snapshot(path, dict(old, dub_pronunciation=False))
    assert load_snapshot(path)[0]['dub_pronunciation'] is False


def test_batch_identity_and_legacy(tmp_path, monkeypatch):
    from vnvoice import narration_intelligence
    legacy = Production('a','b')
    enabled = replace(legacy, dub_pronunciation=True)
    assert config_signature(legacy) != config_signature(enabled)
    assert config_signature(replace(legacy,dub=False)) == config_signature(replace(enabled,dub=False))
    before = config_signature(enabled)
    monkeypatch.setattr(narration_intelligence,'PRONUNCIATION_POLICY','future')
    assert config_signature(enabled) != before
    path = tmp_path/'batch.json'
    create_batch(path,[enabled])
    assert Production(**json.loads(path.read_text())['jobs'][0]['config']) == enabled
    old = asdict(legacy); old.pop('dub_pronunciation')
    assert Production(**old)==legacy
    with pytest.raises(ValueError): validate_options({'dub':True,'dub_pronunciation':'yes'})


@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'), reason='FFmpeg required')
def test_production_propagates_and_resumes(tmp_path, monkeypatch):
    from vnvoice import dubbing_worker
    source=tmp_path/'source.mp4'; srt=tmp_path/'source.srt'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=160x120:d=2','-c:v','libx264',str(source)],check=True)
    srt.write_text('1\n00:00:00,100 --> 00:00:01,800\nLúc 08:05\n',encoding='utf-8')
    calls=[]
    def fake(cues,out,**kw):
        calls.append((cues[0].text,kw.get('pronunciation',False)))
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=2',out],check=True)
    monkeypatch.setattr(dubbing_worker,'render_subtitle_dubbing',fake)
    base=Production(str(source),str(tmp_path/'jobs'),str(srt),release_models=False)
    first=run_production(base)
    second=run_production(replace(base,dub_pronunciation=True))
    assert first!=second and calls==[('Lúc 08:05',False),('Lúc 08:05',True)]
    assert run_production(replace(base,dub_pronunciation=True))==second and len(calls)==2
