import pytest
from vnvoice.production_caption import vertical_columns, _vertical_columns
from test_rc280_typography_presets import P, S
from vnvoice import smart_video_encoder as encoder


def test_long_vertical_text_does_not_enter_secondary_cache():
    _vertical_columns.cache_clear()
    text = 'Công cha như núi ' * 300
    result = vertical_columns(text, P, S)
    assert ' '.join(' '.join(c.splitlines()) for c in reversed(result)) == ' '.join(text.split())
    assert _vertical_columns.cache_info().currsize == 0
    vertical_columns('Công cha', P, S)
    assert _vertical_columns.cache_info().currsize == 1

@pytest.mark.parametrize('duration', ['N/A', 'nan', 'inf', -2, None, {}])
def test_encoder_unknown_duration(monkeypatch, duration):
    monkeypatch.setattr(encoder, 'require_executable', lambda x: x)
    monkeypatch.setattr(encoder.subprocess, 'check_output', lambda *a, **k: b'libx264 ')
    def fail(*a, **k): raise AssertionError('sample encoding must be skipped')
    monkeypatch.setattr(encoder.subprocess, 'Popen', fail)
    info = {'streams':[{'codec_type':'video','bit_rate':'100000'}], 'format':{'duration':duration}}
    assert encoder.choose_encoding('video','null',source_info=info)[-2:] == ['-crf','20']

@pytest.mark.parametrize('bitrate', ['N/A', float('inf'), {}, None])
def test_encoder_unknown_bitrate(monkeypatch, bitrate):
    monkeypatch.setattr(encoder, 'require_executable', lambda x: x)
    monkeypatch.setattr(encoder.subprocess, 'check_output', lambda *a, **k: b'libx264 ')
    def fail(*a, **k): raise AssertionError('sample encoding must be skipped')
    monkeypatch.setattr(encoder.subprocess, 'Popen', fail)
    info = {'streams':[{'codec_type':'video','bit_rate':bitrate}], 'format':{'duration':'10'}}
    assert encoder.choose_encoding('video','null',source_info=info)[-2:] == ['-crf','20']


def test_sample_encoder_rejects_partial_even_zero_exit(monkeypatch):
    monkeypatch.setattr(encoder, 'require_executable', lambda x: x)
    monkeypatch.setattr(encoder.subprocess, 'check_output', lambda *a, **k: b'libx264 ')
    class Process:
        returncode = 0
        def __init__(self, *a, stderr, **k):
            stderr.write(b'x'*9000+b'partial file'+b'x'*9000)
        def poll(self): return 0
    monkeypatch.setattr(encoder.subprocess, 'Popen', Process)
    info = {'streams':[{'codec_type':'video','bit_rate':'100000'}], 'format':{'duration':'10'}}
    with pytest.raises(RuntimeError,match='thiếu dữ liệu'):
        encoder.choose_encoding('video','null',source_info=info)
