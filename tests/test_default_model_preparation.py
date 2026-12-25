import importlib.util
from pathlib import Path
import pytest
spec=importlib.util.spec_from_file_location('prepare_default_models',Path(__file__).resolve().parents[1]/'scripts/prepare_default_models.py')
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def test_reuse_valid_and_preserve_source(tmp_path):
    src=tmp_path/'old'; src.write_bytes(b'valid'); dst=tmp_path/'new'/'model'
    assert m.reuse_file(dst,[src],lambda p:p.is_file() and p.read_bytes()==b'valid')
    assert dst.read_bytes()==src.read_bytes()==b'valid'
    assert not list(dst.parent.glob('*.part'))

def test_reject_bad_candidate(tmp_path):
    src=tmp_path/'old'; src.write_bytes(b'bad'); dst=tmp_path/'new'; dst.write_bytes(b'original')
    assert not m.reuse_file(dst,[src],lambda p:p.is_file() and p.read_bytes()==b'valid')
    assert dst.read_bytes()==b'original'

def test_offline_and_failure_isolation(monkeypatch):
    def failed(offline):
        assert offline
        raise RuntimeError('missing')
    monkeypatch.setattr(m,'prepare_sherpa',failed)
    monkeypatch.setattr(m,'prepare_classifier',lambda offline:'PARTIAL' if offline else pytest.fail('network'))
    monkeypatch.setattr(m,'prepare_whisper',lambda offline:'READY' if offline else pytest.fail('network'))
    monkeypatch.setattr(m,'prepare_vieneu',lambda offline:pytest.fail('skipped'))
    assert m.prepare_all(True,False)=={'Sherpa':'FAILED','Voice Classifier + VAD':'PARTIAL','Whisper small':'READY','VieNeu':'UNVERIFIED'}

def test_vieneu_offline_does_not_run_sdk(monkeypatch):
    monkeypatch.setattr(m,'smoke',lambda *a,**k:pytest.fail('SDK must not start'))
    assert m.prepare_vieneu(True)=='UNVERIFIED'

def test_overview_thumbnails_persist(tmp_path,monkeypatch):
    from vnvoice import timeline_media as media
    monkeypatch.setenv('VNVOICE_PREVIEW_CACHE',str(tmp_path/'cache'))
    source=tmp_path/'video'; source.write_bytes(b'video'); calls=[]
    monkeypatch.setattr(media,'_run',lambda args: calls.append(args) or b'\xff\xd8sample')
    assert len(media.overview_thumbnails(str(source),1,8000))==8
    assert len(media.overview_thumbnails(str(source),1,8000))==8
    assert len(calls)==8
