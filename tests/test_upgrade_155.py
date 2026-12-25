from pathlib import Path
from unittest.mock import patch
import numpy as np
import soundfile as sf
from vnvoice.video_tools import Cue
from vnvoice.subtitle_dubbing import render_subtitle_dubbing

def test_cache_and_progress(tmp_path, monkeypatch):
    import vnvoice.service
    calls=[]; progress=[]
    def fake(text, output, voice=''):
        calls.append(text); sf.write(output,np.full(12000,.1,dtype='float32'),24000)
    monkeypatch.setattr(vnvoice.service,'synthesize',fake)
    for i in range(2):
        render_subtitle_dubbing([Cue(0,1000,'one')],str(tmp_path/f'{i}.wav'),checkpoint_dir=tmp_path/'cache',progress=lambda *x:progress.append(x))
    assert calls==['one']
    assert progress[-1][:2]==(3,3)

def test_navigation():
    s=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text(encoding="utf-8")
    assert "('✦  AI Studio'," not in s
    assert "('Tự động thông minh', self._autonomous_tab())" not in s

def test_ocr_cache():
    from vnvoice.tesseract_runtime import configure_pytesseract,_validated
    _validated.cache_clear()
    with patch('vnvoice.tesseract_runtime.resolve_tesseract',return_value='dummy') as resolver:
        assert configure_pytesseract(languages='eng')=='dummy'
        assert configure_pytesseract(languages='eng')=='dummy'
        assert resolver.call_count==1
    _validated.cache_clear()
