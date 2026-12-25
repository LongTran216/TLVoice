import json
from pathlib import Path
import pytest
from vnvoice import asr_setup as a, secure_http
from test_asr_setup_next import archive


def test_secure_downloader():
    assert a.urlopen is secure_http.urlopen


def test_offline_import_archive(tmp_path, monkeypatch):
    source=tmp_path/'archives'; source.mkdir(); dest=tmp_path/'new'
    name='sensevoice'; p=source/(a.RELEASES[name]+'.tar.bz2'); archive(p,name)
    monkeypatch.setattr(a,'download',lambda *args,**kw:pytest.fail('network'))
    monkeypatch.setattr(a,'probe',lambda *args,**kw:None)
    assert a.prepare_asr(name,dest,import_root=source)['ready']
    assert p.is_file()


def test_offline_import_directory(tmp_path,monkeypatch):
    old=tmp_path/'old'; path=old/'models/asr/paraformer-zh';path.mkdir(parents=True)
    for f in a.FILES: (path/f).write_bytes(b'abc')
    monkeypatch.setattr(a,'probe',lambda *args,**kw:None)
    monkeypatch.setattr(a,'download',lambda *args,**kw:pytest.fail('network'))
    assert a.prepare_asr('paraformer-zh',tmp_path/'new',import_root=old)['ready']
    with pytest.raises(PermissionError): a.prepare_asr('sensevoice',tmp_path/'new',import_root=old)
    assert (path/'tokens.txt').read_bytes()==b'abc'


def test_offline_own_cache(tmp_path,monkeypatch):
    cache=tmp_path/'data/asr_downloads'; cache.mkdir(parents=True)
    name='sensevoice'; p=cache/(name+'.part'); archive(p,name)
    p.with_suffix('.json').write_text(json.dumps({'url':a.BASE+a.RELEASES[name]+'.tar.bz2','total':p.stat().st_size}))
    monkeypatch.setattr(a,'probe',lambda *args,**kw:None)
    monkeypatch.setattr(a,'download',lambda *args,**kw:pytest.fail('network'))
    assert a.prepare_asr(name,tmp_path)['ready']


def test_import_probe_fail_preserves_source_and_target(tmp_path,monkeypatch):
    source=tmp_path/'archives'; source.mkdir(); name='sensevoice'; p=source/(a.RELEASES[name]+'.tar.bz2');archive(p,name)
    dest=tmp_path/'new'; target=dest/'models/asr'/name;target.mkdir(parents=True);(target/'tokens.txt').write_text('old')
    def fail(*a,**kw): raise RuntimeError('probe')
    monkeypatch.setattr(a,'probe',fail)
    with pytest.raises(RuntimeError,match='probe'): a.prepare_asr(name,dest,import_root=source)
    assert p.exists() and (target/'tokens.txt').read_text()=='old'


def test_installer_entry_points():
    root=Path(__file__).resolve().parents[1]
    ps=(root/'scripts/install.ps1').read_text()
    for s in ('AllModels','VerifyOnly','scripts/install_asr.py','vnvoice.rapid_setup','--offline','--import-root'):
        assert s in ps
    assert '-AllModels' in (root/'INSTALL_ALL.bat').read_text()


def test_curl_tls_flags(tmp_path):
    cmd=a.curl_command('https://example.com/model',tmp_path/'output')
    assert cmd[1]=='--disable' and '-k' not in cmd and '--insecure' not in cmd
    assert cmd[cmd.index('--proto')+1]=='=https'
    assert cmd[cmd.index('--proto-redir')+1]=='=https'


def test_certificate_failure_chain():
    import ssl
    from urllib.error import URLError
    try:
        raise RuntimeError('TLS') from URLError(ssl.SSLCertVerificationError('bad cert'))
    except RuntimeError as exc:
        assert a.certificate_failure(exc)
    assert not a.certificate_failure(RuntimeError('network timeout'))


def test_poppler_reuse_and_offline(monkeypatch,tmp_path):
    from vnvoice import poppler_setup as p
    monkeypatch.setattr(p,'find_poppler',lambda:tmp_path)
    assert p.prepare_poppler(offline=True)==tmp_path
    monkeypatch.setattr(p,'find_poppler',lambda:None)
    monkeypatch.setattr(p.shutil,'which',lambda *args:pytest.fail('offline installer'))
    with pytest.raises(RuntimeError,match='offline'): p.prepare_poppler(offline=True)
