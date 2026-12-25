import shutil
import subprocess
import pytest
from vnvoice import timeline_media as media


def test_missing_ffmpeg(monkeypatch):
    monkeypatch.setattr(media, 'find_executable', lambda name: None)
    assert media.audio_peaks('missing.wav', 1, 1000) == []
    assert media.viewport_audio('missing.wav', 1, 0, 1000) == []
    assert media.audio_peaks('missing.wav', 1, 0) == []


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg unavailable')
def test_narration_detail_and_bin_bounds(tmp_path):
    path = tmp_path / 'voice.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'sine=frequency=440:duration=1', str(path)], check=True)
    stamp = path.stat().st_mtime_ns
    assert len(media.viewport_audio(str(path), stamp, 100, 500, 10000)) == 4096
    peaks = media.viewport_audio(str(path), stamp, 500, 1500, 512)
    assert max(peaks[:240]) > 0.05
    assert max(peaks[270:]) == 0
    assert len(media.viewport_audio(str(path), stamp, 100, 500, 0)) == 1
