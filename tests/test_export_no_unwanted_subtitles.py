from pathlib import Path
from unittest.mock import patch
import pytest
from vnvoice import video_tools as vt

class FakeProc:
    returncode = 0
    stdout = []
    def poll(self): return 0
    def wait(self, *a, **kw): return 0

def test_unchecked_never_muxes_or_burns(tmp_path):
    video=tmp_path/'source.mp4'; video.write_bytes(b'video')
    audio=tmp_path/'voice.wav'; audio.write_bytes(b'audio')
    ass=tmp_path/'subs.ass'; ass.write_text('[Script Info]\naaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa')
    calls=[]
    def fake_popen(cmd, **kw):
        calls.append(cmd); Path(cmd[-1]).write_bytes(b"mock video"); return FakeProc()
    with patch('vnvoice.media_integrity.validate_video'), patch.object(vt,'ffmpeg_available',return_value=True), patch.object(vt,'require_executable',return_value='ffmpeg'), patch.object(vt.subprocess,'Popen',side_effect=fake_popen):
        vt.render_video(str(video),str(tmp_path/'output.mp4'),subtitle_ass=str(ass),narration=str(audio),burn_subtitles=False)
    cmd=calls[0]
    assert '-sn' in cmd
    assert '-vf' not in cmd
    assert '-c:s' not in cmd
    assert str(ass) not in cmd
    assert '-c:v' in cmd and cmd[cmd.index('-c:v')+1]=='copy'

def test_unchecked_without_narration_refuses_export(tmp_path):
    video=tmp_path/'source.mp4'; video.write_bytes(b'video')
    ass=tmp_path/'subs.ass'; ass.write_text('a'*100)
    with patch.object(vt,'ffmpeg_available',return_value=True):
        with pytest.raises(ValueError,match='Cần chọn xuất phụ đề'):
            vt.render_video(str(video),str(tmp_path/'out.mp4'),subtitle_ass=str(ass),burn_subtitles=False)

def test_explicit_soft_subtitle_is_opt_in(tmp_path):
    video=tmp_path/'source.mp4'; video.write_bytes(b'video')
    ass=tmp_path/'subs.ass'; ass.write_text('a'*100)
    commands=[]
    def fake_popen(cmd, **kw):
        commands.append(cmd); Path(cmd[-1]).write_bytes(b'mock video'); return FakeProc()
    with patch('vnvoice.media_integrity.validate_video'), patch.object(vt,'ffmpeg_available',return_value=True),patch.object(vt,'require_executable',return_value='ffmpeg'),patch.object(vt.subprocess,'Popen',side_effect=fake_popen):
        vt.render_video(str(video),str(tmp_path/'out.mp4'),subtitle_ass=str(ass),burn_subtitles=False,include_soft_subtitles=True)
    assert '-c:s' in commands[0]
