from pathlib import Path
import shutil
import subprocess
import pytest
from vnvoice.track_mix import source_status, mixer_source_status
from vnvoice.audio_mixer import mix_audio


def test_source_states(tmp_path):
    assert not source_status('')[1]
    assert source_status('', optional=True)[1]
    assert not source_status(tmp_path)[1]
    path = tmp_path/'voice.wav'
    assert not source_status(path)[1]
    path.touch()
    assert not source_status(path)[1]
    path.write_bytes(b'a')
    assert source_status(path)[1]
    assert all(ok for _, ok in mixer_source_status([path, path, '']))
    assert not all(ok for _, ok in mixer_source_status([path, path, tmp_path/'missing.mp3']))


def test_gui_wiring():
    code = (Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    assert 'field.textChanged.connect(self._refresh_audio_mix_sources)' in code
    assert 'self.mix_export_btn.setEnabled(ready)' in code
    assert 'self.mix_preview_btn.setEnabled(ready)' in code
    assert 'self.video_mix_music.textChanged.connect(self._refresh_video_mix_music)' in code


@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'), reason='FFmpeg required')
def test_video_without_audio_rejected_before_render(tmp_path):
    silent = tmp_path/'silent.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=size=32x32:rate=10','-t','0.3','-an','-c:v','mpeg4',str(silent)],check=True)
    target = tmp_path/'mix.wav'; target.write_bytes(b'keep')
    with pytest.raises(RuntimeError, match='Không tìm thấy audio'):
        mix_audio(silent,silent,target)
    assert target.read_bytes()==b'keep'
