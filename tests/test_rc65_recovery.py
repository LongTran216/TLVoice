from pathlib import Path
import shutil, subprocess
import pytest
from vnvoice.timeline_media import viewport_audio

def test_single_scroll_owner():
    source=Path('src/vnvoice/main.py').read_text(encoding='utf-8')
    tab=source.split('def _video_tab(self):',1)[1].split('def _video_ai_tab',1)[0]
    assert 'options_scroll' not in tab
    assert 'layout.addWidget(opts)' in tab
    assert 'opts.setVisible(opened)' in tab

def test_model_preflight_before_enqueue():
    source=Path('src/vnvoice/main.py').read_text(encoding='utf-8').split('def _video_diarize(self):',1)[1].split('def _video_diarize_failed',1)[0]
    assert source.index('absent = missing()') < source.index('self.enqueue(diarize_video')

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg missing')
def test_viewport_waveform(tmp_path):
    path=tmp_path/'tone.wav'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=2',str(path)],check=True)
    peaks=viewport_audio(str(path),path.stat().st_mtime_ns,500,1000)
    assert len(peaks)==512 and max(peaks)>0.05
