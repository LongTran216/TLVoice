from pathlib import Path
import pytest
from vnvoice import media_batch_audit as mod

def test_scan_ignores_other_files_and_symlinks(tmp_path):
    (tmp_path/'a.MP4').write_bytes(b'x')
    (tmp_path/'b.txt').write_text('x')
    sub=tmp_path/'sub';sub.mkdir();(sub/'c.wav').write_bytes(b'x')
    assert [p.name for p in mod.scan_sources(tmp_path)] == ['a.MP4']
    assert len(mod.scan_sources(tmp_path, recursive=True)) == 2

def test_limits(tmp_path):
    for i in range(3): (tmp_path/f'{i}.wav').touch()
    with pytest.raises(ValueError): mod.scan_sources(tmp_path, max_files=2)

def test_partial_errors_do_not_stop_batch(tmp_path, monkeypatch):
    for name in ('a.mp4','b.mp4'): (tmp_path/name).touch()
    def inspect(path, **kwargs):
        if path.name == 'b.mp4': raise RuntimeError('bad media')
        return {'source':str(path)}
    monkeypatch.setattr(mod,'inspect_media',inspect)
    report=mod.audit_media(tmp_path)
    assert (report['scanned'],report['ok'],report['errors']) == (2,1,1)
    assert report['files'][1]['error'] == 'bad media'

def test_cli_writes_report(tmp_path, monkeypatch):
    (tmp_path/'a.mp4').touch()
    monkeypatch.setattr(mod,'inspect_media',lambda path,**kw: {'source':str(path)})
    out=tmp_path/'result.json'
    assert mod.main([str(tmp_path/'a.mp4'),'--output',str(out)]) == 0
    assert '"scanned": 1' in out.read_text(encoding='utf-8')
