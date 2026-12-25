from pathlib import Path
import shutil, subprocess
import numpy as np
import pytest
from vnvoice.voice_classifier import analyze_cues

@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg missing')
def test_duplicate_region_reuses_classifier_and_vad(tmp_path):
    p=tmp_path/'audio.wav'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=200:duration=4',str(p)],check=True)
    calls=[]; gates=[]; progress=[]
    def predict(x):
        calls.append(len(x)); return np.array([.95,.05])
    def gate(x):
        gates.append(len(x)); return [(0,len(x))]
    r=analyze_cues(p,[(0,1000),(0,1000),(1000,2000)],classifier=predict,gate=gate,progress=lambda *a:progress.append(a))
    assert len(calls)==len(gates)==2
    assert r[0]==r[1]==r[2]
    assert r.timing[0]==r.timing[1] and r.timing[2].start_ms==1000
    assert progress[-1][:2]==(3,3)

def test_workspace_guards():
    s=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')
    assert "self.video_karaoke.toggled.connect(refresh_effect_rows)" in s
    assert "field.setVisible(mode == 'custom')" in s
    assert "gains = self._video_mix_gains() if pro_enabled else" in s
    assert "mix_mode = getattr(self, 'video_audio_mode', None) is not None and self.video_audio_mode.currentData() == 'mix'" in s
    assert "pro_enabled = mix_mode and self.video_pro_mix.isChecked()" in s
    assert "pro_enabled = audio_mode == 'mix' and self.video_pro_mix.isChecked()" in s
