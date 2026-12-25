import io,tarfile
from pathlib import Path
import pytest
from vnvoice import asr_setup as a

def archive(path,name,missing=False):
    with tarfile.open(path,'w:bz2') as t:
        for f in ('model.int8.onnx','tokens.txt')[:1 if missing else 2]:
            x=tarfile.TarInfo(a.RELEASES[name]+'/'+f);x.size=3;t.addfile(x,io.BytesIO(b'abc'))
        x=tarfile.TarInfo('../../escape');x.size=3;t.addfile(x,io.BytesIO(b'bad'))

def test_install_and_offline(tmp_path,monkeypatch):
    with pytest.raises(PermissionError): a.prepare_asr('sensevoice',tmp_path)
    monkeypatch.setattr(a,'download',lambda url,part,**kw:archive(part,'sensevoice'))
    monkeypatch.setattr(a,'probe',lambda *args,**kw:None)
    info=a.prepare_asr('sensevoice',tmp_path,allow_network=True)
    assert info['ready'] and (Path(info['path'])/'installation.json').is_file()
    assert not list(tmp_path.rglob('escape'))
    monkeypatch.setattr(a,'download',lambda *args,**kw:pytest.fail('network'))
    assert a.prepare_asr('sensevoice',tmp_path)['ready']

def test_failed_probe_preserves_partial(tmp_path,monkeypatch):
    target=tmp_path/'models/asr/paraformer-zh';target.mkdir(parents=True);(target/'tokens.txt').write_text('old')
    monkeypatch.setattr(a,'download',lambda url,part,**kw:archive(part,'paraformer-zh'))
    def fail(*args,**kw): raise RuntimeError('probe')
    monkeypatch.setattr(a,'probe',fail)
    with pytest.raises(RuntimeError): a.prepare_asr('paraformer-zh',tmp_path,allow_network=True)
    assert (target/'tokens.txt').read_text()=='old'
    assert not (target/'model.int8.onnx').exists()

def test_missing_archive(tmp_path):
    p=tmp_path/'archive';archive(p,'sensevoice',True);stage=tmp_path/'stage';stage.mkdir()
    with pytest.raises(ValueError): a.extract(p,stage,a.RELEASES['sensevoice'])

def test_resume(tmp_path,monkeypatch):
    import json
    part=tmp_path/'x.part';part.write_bytes(b'abc');part.with_suffix('.json').write_text(json.dumps({'url':'https://example.com/a','etag':'"a"'}))
    class Response(io.BytesIO):
        status=206;headers={'ETag':'"a"','Content-Length':'3','Content-Range':'bytes 3-5/6'}
    def open_(req,**kw):
        assert req.get_header('Range')=='bytes=3-';return Response(b'def')
    monkeypatch.setattr(a,'urlopen',open_);a.download('https://example.com/a',part);assert part.read_bytes()==b'abcdef'

def test_hash_repair(tmp_path,monkeypatch):
    monkeypatch.setattr(a,'download',lambda url,part,**kw:archive(part,'sensevoice'))
    monkeypatch.setattr(a,'probe',lambda *args,**kw:None)
    info=a.prepare_asr('sensevoice',tmp_path,allow_network=True)
    p=Path(info['path'])/'tokens.txt';p.write_text('broken')
    with pytest.raises(RuntimeError,match='hỏng'): a.prepare_asr('sensevoice',tmp_path)
    a.prepare_asr('sensevoice',tmp_path,allow_network=True,repair=True)
    assert p.read_bytes()==b'abc'
    assert a.verify_hashes(p.parent)
