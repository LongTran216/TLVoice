import numpy as np
import soundfile as sf
from vnvoice.video_tools import Cue
from vnvoice.subtitle_dubbing import render_subtitle_dubbing
from vnvoice import service
from vnvoice.narration_intelligence import prepare_narration
from test_rc162_document_production import fake_tts

TEXT = 'Hẹn gặp ngày 29/02/2024 lúc 08:05.'
SPOKEN = 'Hẹn gặp ngày 29 tháng 2 năm 2024 lúc 8 giờ 5 phút.'

def test_long_tts_opt_in(tmp_path, fake_tts):
    from vnvoice.pipeline import synthesize_long
    synthesize_long(TEXT, str(tmp_path/'a.wav'), adaptive=True, pronunciation=True)
    assert fake_tts == [SPOKEN]
    synthesize_long(TEXT, str(tmp_path/'b.wav'), adaptive=True, pronunciation=False)
    assert fake_tts == [SPOKEN, TEXT]

def test_dubbing_opt_in_cache_and_original(tmp_path, monkeypatch):
    calls=[]
    def fake(text, output, voice=''):
        calls.append((text,voice))
        sf.write(output,.2*np.sin(np.arange(24000)*.1),24000)
    monkeypatch.setattr(service,'synthesize',fake)
    monkeypatch.setattr('vnvoice.db.get_voice',lambda name:None)
    cues=[Cue(0,2000,TEXT,speaker='A'),Cue(2000,4000,'lúc 12:30 UTC',speaker='B')]
    def run(enabled):
        return render_subtitle_dubbing(cues,str(tmp_path/'out.wav'),voice_map={'A':'one','B':'two'},checkpoint_dir=tmp_path/'cache',pronunciation=enabled)
    run(False)
    assert calls == [(TEXT,'one'),('lúc 12:30 UTC','two')]
    run(True)
    assert calls[-1] == (SPOKEN,'one') and len(calls)==3
    run(True)
    assert len(calls)==3
    assert cues[0].text == TEXT and cues[0].speaker=='A' and cues[0].end_ms==2000
    assert prepare_narration(TEXT,True)==SPOKEN
