import wave
from pathlib import Path
import pytest
from vnvoice import asr_runtime


def fake_decoder(monkeypatch, logs):
    calls = []
    class Process:
        def __init__(self, args, **kw):
            calls.append(args)
            code, diagnostic, frames = logs[len(calls)-1]
            self.code = code
            kw['stderr'].write(diagnostic.encode())
            if frames:
                with wave.open(args[-1], 'wb') as wav:
                    wav.setparams((1, 2, 16000, 0, 'NONE', ''))
                    wav.writeframes(bytes(frames*2))
        def wait(self, timeout=None): return self.code
        def poll(self): return self.code
    monkeypatch.setattr(asr_runtime, 'require_executable', lambda _: 'ffmpeg')
    monkeypatch.setattr(asr_runtime.subprocess, 'Popen', Process)
    return calls


def test_aac_retry(monkeypatch, tmp_path, caplog):
    calls = fake_decoder(monkeypatch, [(1, '[aac @ 123] env_facs_q 252 is invalid', 0), (0, '', 16000)])
    (tmp_path/'video.mp4').write_bytes(b'mock video')
    dst = tmp_path/'out.wav'
    report = asr_runtime.extract_audio(tmp_path/'video.mp4', dst)
    assert report == {'recovered': True, 'duration_seconds': 1.0}
    assert '-xerror' in calls[0] and 'ignore_err' in calls[1]
    assert 'aresample=16000:async=1:first_pts=0' in calls[1]
    assert calls[0].index('-vn') < calls[0].index('-i')
    assert 'AAC lỗi' in caplog.text
    assert dst.exists()


def test_other_failure_preserves_output(monkeypatch, tmp_path):
    calls = fake_decoder(monkeypatch, [(1, 'disk full', 0)])
    (tmp_path/'video.mp4').write_bytes(b'mock video')
    dst = tmp_path/'out.wav'; dst.write_bytes(b'old')
    with pytest.raises(RuntimeError, match='disk full'):
        asr_runtime.extract_audio(tmp_path/'video.mp4', dst)
    assert len(calls) == 1 and dst.read_bytes() == b'old'
    assert set(tmp_path.iterdir()) == {tmp_path/'video.mp4', dst}


def test_empty_recovery_preserves_output(monkeypatch, tmp_path):
    fake_decoder(monkeypatch, [(1, 'Reserved SBR extensions', 0), (0, '', 0)])
    (tmp_path/'video.mp4').write_bytes(b'mock video')
    dst = tmp_path/'out.wav'; dst.write_bytes(b'old')
    with pytest.raises(RuntimeError, match='không hợp lệ'):
        asr_runtime.extract_audio(tmp_path/'video.mp4', dst)
    assert dst.read_bytes() == b'old'


def test_no_overwrite_source(tmp_path):
    src = tmp_path/'source.wav'; src.write_bytes(b'original')
    with pytest.raises(ValueError, match='ghi đè'):
        asr_runtime.extract_audio(src, src)
    assert src.read_bytes() == b'original'
