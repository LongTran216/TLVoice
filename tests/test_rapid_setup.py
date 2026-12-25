import hashlib
import io
import pytest
from vnvoice import rapid_setup as r

def test_checksum(tmp_path):
    p=tmp_path/'x';p.write_bytes(b'abc')
    assert r.valid(p,hashlib.sha256(b'abc').hexdigest())
    assert not r.valid(p,'0'*64)
    assert not r.valid(tmp_path/'missing','0'*64)

def test_bad_download_preserves_existing(tmp_path,monkeypatch):
    from vnvoice import secure_http
    monkeypatch.setattr(r.importlib.util,'find_spec',lambda n: True)
    monkeypatch.setattr(r,'MODELS',{'det.onnx':('det',hashlib.sha256(b'good').hexdigest())})
    p=tmp_path/'det.onnx';p.write_bytes(b'old')
    monkeypatch.setattr(secure_http,'urlopen',lambda *a,**k:io.BytesIO(b'bad'))
    with pytest.raises(RuntimeError,match='SHA-256'):r.prepare_rapid(tmp_path)
    assert p.read_bytes()==b'old'
    with pytest.raises(RuntimeError,match='checksum'):r.prepare_rapid(tmp_path,offline=True)
