from pathlib import Path
import shutil
import subprocess
from threading import Event

import pytest

from vnvoice.media_integrity import probe_video, source_signature
from vnvoice.render_snapshot import render_with_snapshot
from vnvoice.subtitle_removal import remove_auto_balanced
from vnvoice.task_runtime import TaskCancelled
from vnvoice.video_mixer import render_mixed_video
from vnvoice.video_tools import render_video


def test_staged_render_rejects_replaced_source(tmp_path):
    video, output = tmp_path / 'source.mp4', tmp_path / 'output.mp4'
    video.write_bytes(b'video')
    output.write_bytes(b'old render')
    expected = ((video, source_signature(video)),)
    video.write_bytes(b'replacement video')

    def unexpected_render(*args, **kwargs):
        pytest.fail('Started render for changed input')

    with pytest.raises(RuntimeError, match='Nguồn đã thay đổi'):
        render_with_snapshot(unexpected_render, video, output, expected_sources=expected)
    assert output.read_bytes() == b'old render'


def test_mixer_pro_checks_narration_after_render(tmp_path, monkeypatch):
    import vnvoice.video_mixer as mixer

    video, voice, output = [tmp_path / name for name in ('video.mp4', 'voice.wav', 'out.mp4')]
    for path in (video, voice, output):
        path.write_bytes(b'original')

    def fake_render(video, staged, **kwargs):
        Path(staged).write_bytes(b'new render')
        voice.write_bytes(b'new narration')

    monkeypatch.setattr(mixer, 'mix_video_audio', lambda *args, **kwargs: None)
    monkeypatch.setattr(mixer, 'render_video', fake_render)
    monkeypatch.setattr(mixer, 'probe_media_duration_ms', lambda path: 1000)
    with pytest.raises(RuntimeError, match='Nguồn đã thay đổi'):
        render_mixed_video(video, output, narration=voice)
    assert output.read_bytes() == b'original'
    assert not list(tmp_path.glob('.video-mix-*'))


@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'), reason='FFmpeg required')
@pytest.mark.parametrize('source_has_audio', [False, True])
def test_basic_mix_keeps_narration_through_video_end(tmp_path, source_has_audio):
    video, voice, output = [tmp_path / name for name in ('silent.mp4', 'voice.wav', 'out.mp4')]
    source_inputs = ['-f', 'lavfi', '-i', 'sine=frequency=220:duration=0.5', '-c:a', 'aac'] if source_has_audio else []
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=s=160x120:r=25:d=2',
                    *source_inputs, '-c:v', 'libx264', str(video)], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'sine=frequency=440:duration=3',
                    str(voice)], check=True)
    render_video(video, output, narration=voice, audio_mode='mix', limit_to_video=True)
    evidence = probe_video(output)
    assert evidence['audio_streams'] == 1
    assert evidence['duration'] == pytest.approx(2, abs=.1)
    audio_duration = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'a:0',
                                              '-show_entries', 'stream=duration', '-of', 'csv=p=0', str(output)])
    assert float(audio_duration) == pytest.approx(2, abs=.1)


def test_balanced_removal_rejects_changed_source_before_probe(tmp_path):
    video, output = tmp_path / 'video.mp4', tmp_path / 'output.mp4'
    video.write_bytes(b'old')
    output.write_bytes(b'old export')
    signature = source_signature(video)
    video.write_bytes(b'new video')
    with pytest.raises(RuntimeError, match='Video nguồn đã thay đổi'):
        remove_auto_balanced(video, output, expected_source=signature)
    assert output.read_bytes() == b'old export'


def test_removal_respects_pre_cancel(tmp_path):
    cancel = Event()
    cancel.set()
    source = tmp_path / 'missing.mp4'
    with pytest.raises(TaskCancelled):
        remove_auto_balanced(source, tmp_path / 'output.mp4', cancel=cancel)


def test_asr_result_keeps_edits_after_queueing():
    from types import SimpleNamespace

    pytest.importorskip('PySide6')
    from vnvoice.main import MainWindow
    from vnvoice.video_tools import Cue

    messages = []
    editor = SimpleNamespace(
        _video_result_source_matches=lambda *args: True,
        _video_loaded_path=str(Path('video.mp4').resolve()),
        video_source=SimpleNamespace(text=lambda: 'video.mp4'),
        video_ai_status=SimpleNamespace(setText=messages.append),
        _subtitle_table_state=lambda: (('Đã sửa',),),
    )
    MainWindow._video_recognize_done(editor, [Cue(0, 1000, 'ASR')], editor._video_loaded_path,
                                    signature=('source',), state=(('Bản cũ',),))
    assert messages and 'đã được chỉnh sửa' in messages[0]
