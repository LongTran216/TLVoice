from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import pytest
import vnvoice.video_tools as vt

class FakeProcess:
    returncode = 0
    def poll(self): return 0

def test_mixed_audio_levels_and_no_duplicate_subtitles(tmp_path, monkeypatch):
    video = tmp_path / 'in.mp4'; video.write_bytes(b'video')
    voice = tmp_path / 'voice.wav'; voice.write_bytes(b'voice')
    ass = tmp_path / 'subs.ass'; ass.write_text('x' * 60)
    seen = []
    monkeypatch.setattr(vt, 'ffmpeg_available', lambda: True)
    def fake(args, **kwargs):
        seen.append(args); Path(args[-1]).write_bytes(b'mock video'); return FakeProcess()
    monkeypatch.setattr(vt.subprocess, 'Popen', fake)
    monkeypatch.setattr('vnvoice.media_integrity.probe_video', lambda path: {'audio_streams': 1})
    monkeypatch.setattr('vnvoice.media_integrity.validate_video', lambda *a, **kw: None)
    vt.render_video(str(video), str(tmp_path / 'out.mp4'), subtitle_ass=str(ass), narration=str(voice), audio_mode='mix', original_volume=.3, narration_volume=1.4)
    cmd = seen[0]
    assert '-sn' in cmd
    assert '-vf' in cmd
    assert 'volume=0.300' in cmd[cmd.index('-filter_complex')+1]
    assert 'volume=1.400' in cmd[cmd.index('-filter_complex')+1]
    assert 'normalize=0' in cmd[cmd.index('-filter_complex')+1]

def test_audio_volume_bounds(tmp_path, monkeypatch):
    monkeypatch.setattr(vt, 'ffmpeg_available', lambda: True)
    video = tmp_path / 'in.mp4'; video.write_bytes(b'video')
    with pytest.raises(ValueError, match='original_volume'):
        vt.render_video(str(video), str(tmp_path / 'out.mp4'), narration='missing.wav', original_volume=3)
