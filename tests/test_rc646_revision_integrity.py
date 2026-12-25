import threading
import pytest
from vnvoice import narration_revision as r
from test_rc162_document_production import write_wav

@pytest.fixture
def revision(tmp_path):
    old=tmp_path/('a'*20)
    old.mkdir(); new=tmp_path/('b'*20); new.mkdir()
    src=old/'chunk_00001.wav'; write_wav(src)
    identity=['project','voice']
    pub=r.RevisionReuse(tmp_path,identity,old)
    assert pub.publish(['hello'],[src])
    return pub,r.RevisionReuse(tmp_path,identity,new),src,new/'chunk_00001.wav'

def test_changed_source_after_validation(revision,monkeypatch):
    pub,reader,src,dest=revision
    def validate(*a,**kw):
        src.write_bytes(b'changed'); return True
    monkeypatch.setattr(r,'acceptable_raw_audio',validate)
    assert not reader.fetch('hello',dest)
    assert not dest.exists()

def test_cancel_before_commit(revision,monkeypatch):
    pub,reader,src,dest=revision
    reader.cancel=threading.Event()
    def validate(*a,**kw):
        reader.cancel.set(); return True
    monkeypatch.setattr(r,'acceptable_raw_audio',validate)
    with pytest.raises(InterruptedError): reader.fetch('hello',dest)
    assert not dest.exists()

def test_publish_changed_file_preserves_index(revision,monkeypatch):
    pub,reader,src,dest=revision
    before=pub.index.read_bytes(); original=r.digest_file
    def digest(path,cancel):
        result=original(path,cancel); src.write_bytes(b'changed'); return result
    monkeypatch.setattr(r,'digest_file',digest)
    assert not pub.publish(['different'],[src])
    assert pub.index.read_bytes()==before

def test_publish_cancel_preserves_index(revision,monkeypatch):
    pub,reader,src,dest=revision
    before=pub.index.read_bytes(); pub.cancel=threading.Event(); original=r.digest_file
    def digest(path,cancel):
        result=original(path,cancel); cancel.set(); return result
    monkeypatch.setattr(r,'digest_file',digest)
    with pytest.raises(InterruptedError): pub.publish(['different'],[src])
    assert pub.index.read_bytes()==before
