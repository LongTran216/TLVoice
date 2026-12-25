import pytest
from vnvoice.production_runtime import ProjectLock, release_tts
from vnvoice import service, book_jobs
from test_rc162_document_production import fake_tts
import json

def test_duplicate_lock_acquire_preserves_handle(tmp_path):
    a = ProjectLock(tmp_path/'lock'); b = ProjectLock(tmp_path/'lock')
    a.acquire()
    handle = a.handle
    try:
        with pytest.raises(RuntimeError): a.acquire()
        assert a.handle is handle and not handle.closed
        with pytest.raises(RuntimeError): b.acquire()
    finally: a.release()
    b.acquire(); b.release()

def test_release_tts_without_engine_attribute(monkeypatch):
    monkeypatch.setattr(service, 'engine', object())
    release_tts()

def test_corrupt_audiobook_manifest_files(tmp_path, fake_tts):
    p=tmp_path/'book.txt'; p.write_text('Xin chào.', encoding='utf8')
    from pathlib import Path
    root=Path(book_jobs.run_audiobook(p,tmp_path/'out',voice=''))
    manifest=root/'audiobook.json'
    data=json.loads(manifest.read_text()); data['files']=42
    manifest.write_text(json.dumps(data))
    assert Path(book_jobs.run_audiobook(p,tmp_path/'out',voice='')) == root
    assert json.loads(manifest.read_text())['status']=='completed'

def test_acceptance_rejects_mismatched_package(tmp_path, monkeypatch):
    import importlib.util
    from pathlib import Path
    spec=importlib.util.spec_from_file_location('rc219_acceptance', Path(__file__).resolve().parents[1]/'scripts/production_acceptance.py')
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    def probe(name, command, env, timeout, folder):
        if name == 'package_version':
            assert 'actual == __version__' in command[-1]
            return {'name':name,'status':'failed'}
        return {'name':name,'status':'passed'}
    monkeypatch.setattr(mod,'run_probe',probe)
    speech=tmp_path/'speech.wav'; speech.write_bytes(b'fixture')
    assert mod.main(['--output',str(tmp_path/'report'),'--tests','--models','--speech',str(speech)]) == 2
    report=json.loads((tmp_path/'report'/'acceptance.json').read_text())
    assert report['status']=='incomplete'
