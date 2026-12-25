import hashlib,io,zipfile
from unittest.mock import Mock
import pytest
from vnvoice import local_ai_runtime as rt

def test_existing_download(tmp_path,monkeypatch):
    p=tmp_path/'model';p.write_bytes(b'ok');monkeypatch.setattr(rt,'urlopen',Mock(side_effect=AssertionError('network')))
    rt.download('https://invalid',p,hashlib.sha256(b'ok').hexdigest())

def test_resume(tmp_path,monkeypatch):
    p=tmp_path/'model';(tmp_path/'model.part').write_bytes(b'ab')
    class Reply(io.BytesIO):
        status=206;headers={'Content-Range':'bytes 2-3/4','Content-Length':'2'}
    def fetch(req,**kw):
        assert req.get_header('Range')=='bytes=2-';return Reply(b'cd')
    monkeypatch.setattr(rt,'urlopen',fetch);rt.download('https://example.com',p,hashlib.sha256(b'abcd').hexdigest());assert p.read_bytes()==b'abcd'

def test_corrupt_download(tmp_path,monkeypatch):
    class Reply(io.BytesIO):status=200;headers={'Content-Length':'3'}
    monkeypatch.setattr(rt,'urlopen',lambda *a,**k:Reply(b'bad'))
    p=tmp_path/'model'
    with pytest.raises(ValueError):rt.download('https://example.com',p,'0'*64)
    assert not p.exists()

def test_zip_traversal(tmp_path):
    z=tmp_path/'a.zip'
    with zipfile.ZipFile(z,'w') as f:f.writestr('../evil','x')
    with pytest.raises(ValueError):rt.unpack(z,tmp_path/'runtime')

def test_unpack(tmp_path):
    z=tmp_path/'a.zip'
    with zipfile.ZipFile(z,'w') as f:f.writestr('dir/llama-server.exe','x');f.writestr('dir/a.dll','y')
    rt.unpack(z,tmp_path/'runtime');assert (tmp_path/'runtime/a.dll').read_text()=='y'

def test_managed_cleanup(monkeypatch):
    from vnvoice import story_scene_ai
    p=Mock();stop=Mock();monkeypatch.setattr(rt,'start',lambda **kw:p);monkeypatch.setattr(rt,'stop',stop)
    from test_rc466_scene_ai import fixture
    request=Mock(side_effect=RuntimeError('failure'))
    monkeypatch.setattr(story_scene_ai,'request_scene',request)
    source,rows=fixture()
    # Current review keeps input on a failed request and reports failure.
    out,stats=rt.managed_review(source,rows)
    assert request.called and stats['failed']
    assert [r.speaker for r in out]==[r.speaker for r in rows]
    stop.assert_called_once_with(p)

def test_reuse_not_terminate(monkeypatch):
    monkeypatch.setattr(rt,'ready',lambda:True);assert rt.start() is None;rt.stop(None)
