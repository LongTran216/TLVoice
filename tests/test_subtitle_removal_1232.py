import pytest
from vnvoice import subtitle_removal as sr

def test_soft_removes_all_subtitle_streams(tmp_path, monkeypatch):
    source = tmp_path/'source.mp4'; source.write_bytes(b'video')
    monkeypatch.setattr(sr, 'require_executable', lambda name: 'ffmpeg')
    cmd = sr.build_removal_command(source, tmp_path/'clean.mp4')
    assert '-sn' in cmd and '-dn' in cmd
    assert cmd[cmd.index('-c')+1] == 'copy'
    assert '-map' in cmd and '0:a?' in cmd
    assert '-vf' not in cmd

def test_region_explicit_and_transcodes(tmp_path, monkeypatch):
    source = tmp_path/'source.mp4'; source.write_bytes(b'video')
    monkeypatch.setattr(sr, 'require_executable', lambda name: 'ffmpeg')
    cmd = sr.build_removal_command(source, tmp_path/'clean.mp4', mode='region', region=(10,100,300,50))
    assert 'delogo=x=10:y=100:w=300:h=50:show=0' in cmd
    assert cmd[cmd.index('-c:v')+1] == 'libx264'

def test_never_overwrite_source(tmp_path, monkeypatch):
    source = tmp_path/'source.mp4'; source.write_bytes(b'video')
    monkeypatch.setattr(sr, 'require_executable', lambda name: 'ffmpeg')
    with pytest.raises(ValueError): sr.build_removal_command(source, source)

def test_invalid_regions(tmp_path, monkeypatch):
    source = tmp_path/'source.mp4'; source.write_bytes(b'video')
    monkeypatch.setattr(sr, 'require_executable', lambda name: 'ffmpeg')
    for region in (None, (0,0,-1,50), (0,0,0,0), (True,0,200,20)):
        with pytest.raises(ValueError):
            sr.build_removal_command(source, tmp_path/'out.mp4', mode='region', region=region)
