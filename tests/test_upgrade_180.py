import hashlib
import importlib.util
from pathlib import Path
from unittest.mock import patch
import pytest
from vnvoice.smart_video_encoder import choose_encoding
from vnvoice.runtime_diagnostics import find_executable

spec=importlib.util.spec_from_file_location('ffmpeg_manager',Path(__file__).resolve().parents[1]/'scripts/ffmpeg_manager.py')
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def test_checksum(tmp_path):
    p=tmp_path/'archive'; p.write_bytes(b'payload')
    m.verify_checksum(p,hashlib.sha256(b'payload').hexdigest())
    with pytest.raises(ValueError): m.verify_checksum(p,'0'*64)
    with pytest.raises(ValueError): m.verify_checksum(p,'invalid')

@pytest.mark.parametrize('mode,codec',[('auto','libx264'),('balanced','libx264'),('compact','libx265'),('compat','libx264')])
def test_encoder_profiles(mode,codec):
    info={'streams':[{'codec_type':'video','pix_fmt':'yuv420p'}],'format':{'duration':'0'}}
    with patch('vnvoice.smart_video_encoder.inspect',return_value=info), patch('vnvoice.smart_video_encoder.require_executable',return_value='ffmpeg'), patch('vnvoice.smart_video_encoder.subprocess.check_output',return_value=b'libx264 libx265 '):
        assert choose_encoding('video','null',mode)[1]==codec

def test_explicit_tool_priority(tmp_path,monkeypatch):
    import os
    tool=tmp_path/('ffmpeg.exe' if os.name=='nt' else 'ffmpeg'); tool.touch()
    monkeypatch.setenv('VNVOICE_FFMPEG_BIN',str(tmp_path))
    assert find_executable('ffmpeg')==str(tool)
