from pathlib import Path
import shutil, subprocess
import numpy as np
import pytest
from vnvoice import voice_classifier as vc


def test_font_popup_bounds_and_original_signals():
    s=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8') + (Path(__file__).resolve().parents[1]/'src/vnvoice/main_widgets.py').read_text(encoding='utf-8')
    assert 'class _BoundedFontCombo(QFontComboBox)' in s
    assert 'self.video_font_name = _BoundedFontCombo()' in s
    assert 'popup.setMaximumSize(width, height)' in s
    assert 'self.video_palette.setMaximumWidth(140)' in s
    assert 'self.video_font_name.currentFontChanged' in s

@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg missing')
def test_cross_task_stock_cache(tmp_path, monkeypatch):
    p=tmp_path/'audio.wav'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=200:duration=4',str(p)],check=True)
    calls=[]
    monkeypatch.setattr(vc,'Classifier',lambda:lambda x: calls.append(len(x)) or np.array([.95,.05]))
    monkeypatch.setattr(vc,'SpeechGate',lambda:lambda x:[(0,len(x))])
    monkeypatch.setattr(vc,'_region_identity',lambda pcm,cancel: vc.hashlib.sha256(pcm.read_bytes()).hexdigest())
    vc._SHARED_REGIONS.clear()
    try:
        a=vc.analyze_cues(p,[(0,1000)])
        b=vc.analyze_cues(p,[(0,1000),(1000,2000)])
        assert a[0]==b[0] and a.timing[0]==b.timing[0]
        assert len(calls)==2
        vc.analyze_cues(p,[(0,1000)],classifier=lambda x: calls.append(len(x)) or np.array([.95,.05]))
        assert len(calls)==3
    finally: vc._SHARED_REGIONS.clear()
