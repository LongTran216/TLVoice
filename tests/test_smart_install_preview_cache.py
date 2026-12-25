from pathlib import Path
from unittest.mock import patch
import importlib.util
import pytest
from vnvoice import runtime_diagnostics as rd, preview_cache as pc

spec=importlib.util.spec_from_file_location('ffmpeg_manager',Path(__file__).resolve().parents[1]/'scripts/ffmpeg_manager.py')
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def test_existing_off_path_pair_reused(tmp_path, monkeypatch):
    existing=tmp_path/'external'
    monkeypatch.setattr(m,'ffmpeg_candidates',lambda root: [existing])
    monkeypatch.setattr(m,'valid',lambda p: p==existing)
    monkeypatch.setattr(m,'urlopen',lambda *a,**k: pytest.fail('download not allowed'))
    assert m.install(tmp_path)==existing

def test_offline_missing(tmp_path,monkeypatch):
    monkeypatch.setenv('VNVOICE_INSTALL_OFFLINE','1')
    monkeypatch.setattr(m,'ffmpeg_candidates',lambda root: [])
    monkeypatch.setattr(m,'valid',lambda p: False)
    with pytest.raises(RuntimeError,match='offline'): m.install(tmp_path)

def test_pair_validation_skips_broken(tmp_path,monkeypatch):
    bad=tmp_path/'bad'; good=tmp_path/'good'
    monkeypatch.setattr(rd,'ffmpeg_candidates',lambda root: [bad,good])
    def run(cmd,**kwargs):
        if str(bad) in cmd[0]: raise OSError('broken')
    monkeypatch.setattr(rd.subprocess,'run',run)
    assert rd.validated_ffmpeg_folder()==good

def test_disk_cache_and_source_invalidation(tmp_path,monkeypatch):
    monkeypatch.setenv('VNVOICE_PREVIEW_CACHE',str(tmp_path/'cache'))
    source=tmp_path/'media'; source.write_bytes(b'a'); calls=[]
    @pc.persistent_preview('viewport-audio')
    def extract(*args): calls.append(1); return [0.2,0.4]
    assert extract(source,1,0,100)==[0.2,0.4]
    assert extract(source,1,0,100)==[0.2,0.4] and len(calls)==1
    source.write_bytes(b'ab')
    extract(source,1,0,100); assert len(calls)==2
    for item in (tmp_path/'cache').glob('*.json'): item.write_text('invalid')
    extract(source,1,0,100); assert len(calls)==3

def test_cache_bounded_and_disabled(tmp_path,monkeypatch):
    monkeypatch.setenv('VNVOICE_PREVIEW_CACHE',str(tmp_path/'cache'))
    monkeypatch.setattr(pc,'MAX_BYTES',10)
    source=tmp_path/'media'; source.touch()
    @pc.persistent_preview('viewport-audio')
    def extract(*args): return [0.2,0.4,0.6]
    extract(source,1); assert not list((tmp_path/'cache').glob('*.json'))
    monkeypatch.setenv('VNVOICE_DISABLE_PREVIEW_CACHE','1'); extract(source,1)
    assert not list((tmp_path/'cache').glob('*.json'))
