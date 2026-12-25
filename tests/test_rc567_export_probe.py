import pytest
from vnvoice import video_tools as vt, media_integrity as mi

@pytest.mark.parametrize('audio_streams', [0, 1])
def test_mix_reuses_probe(tmp_path, monkeypatch, audio_streams):
    video, voice, out = (tmp_path / n for n in ('source.mp4','voice.wav','out.mp4'))
    video.write_bytes(b'video'); voice.write_bytes(b'voice')
    calls = []
    def probe(path):
        calls.append(path)
        return {'duration': 2.125, 'audio_streams': audio_streams}
    monkeypatch.setattr(mi, 'probe_video', probe)
    monkeypatch.setattr(mi, 'validate_video', lambda *a, **k: None)
    monkeypatch.setattr(vt, 'ffmpeg_available', lambda: True)
    monkeypatch.setattr(vt, 'require_executable', lambda _: 'ffmpeg')
    def unexpected(*a): pytest.fail('Redundant duration probe')
    monkeypatch.setattr(vt, 'probe_media_duration_ms', unexpected)
    def render(cmd, output, duration, stop, progress):
        assert duration == 2125
        assert cmd[cmd.index('-t')+1] == '2.125'
        assert ('-filter_complex' in cmd) == bool(audio_streams)
        assert cmd[cmd.index('-c:v')+1] == 'copy'
        from pathlib import Path
        Path(cmd[-1]).write_bytes(b'output')
    monkeypatch.setattr(vt, '_run_render', render)
    vt.render_video(video, out, narration=voice, audio_mode='mix', limit_to_video=True)
    assert calls == [video]
    assert out.read_bytes() == b'output'

@pytest.mark.parametrize('duration', [0, -1, float('nan'), float('inf'), 43200])
def test_duration_guard(duration):
    with pytest.raises(ValueError): vt._checked_duration_ms(duration)

@pytest.mark.parametrize('with_progress', [False, True])
def test_progress_filters_unused_fields(tmp_path, monkeypatch, with_progress):
    class Proc:
        stdout = ['frame=1\n','out_time=00:00:00.500000\n','speed=2x\n','progress=end\n']
        returncode = 0
        def poll(self): return 0
        def wait(self): return 0
    import queue
    original = queue.Queue
    enqueued = []
    class RecordingQueue(original):
        def put(self, item, *a, **kw):
            enqueued.append(item)
            return super().put(item, *a, **kw)
    monkeypatch.setattr(queue, 'Queue', RecordingQueue)
    monkeypatch.setattr(vt.subprocess, 'Popen', lambda *a, **k: Proc())
    updates = []
    vt._run_render(['ffmpeg'], tmp_path/'out.mp4', 1000, None,
                   (lambda *a: updates.append(a)) if with_progress else None)
    assert enqueued == (['out_time=00:00:00.500000\n', None] if with_progress else [None])
    assert [u[0] for u in updates] == ([0, 500] if with_progress else [])
