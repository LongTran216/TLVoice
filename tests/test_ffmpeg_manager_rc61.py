import importlib.util
from pathlib import Path
import zipfile
import pytest
spec=importlib.util.spec_from_file_location('ffmpeg_manager',Path(__file__).resolve().parents[1]/'scripts/ffmpeg_manager.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def test_extract_pair(tmp_path):
    z=tmp_path/'test.zip'; out=tmp_path/'out';out.mkdir()
    with zipfile.ZipFile(z,'w') as f:
        f.writestr('release/bin/ffmpeg.exe',b'a');f.writestr('release/bin/ffprobe.exe',b'b');f.writestr('../evil',b'bad')
    m.extract_pair(z,out)
    assert (out/'ffmpeg.exe').read_bytes()==b'a' and (out/'ffprobe.exe').read_bytes()==b'b'
    assert not (tmp_path/'evil').exists()
def test_missing_probe(tmp_path):
    z=tmp_path/'test.zip'
    with zipfile.ZipFile(z,'w') as f:f.writestr('release/bin/ffmpeg.exe',b'a')
    with pytest.raises(ValueError):m.extract_pair(z,tmp_path)
def test_existing_no_download(tmp_path,monkeypatch):
    monkeypatch.setattr(m,'valid',lambda p:True)
    monkeypatch.setattr(m.urllib.request,'urlopen',lambda *a,**k:pytest.fail('unexpected download'))
    m.install(tmp_path)
