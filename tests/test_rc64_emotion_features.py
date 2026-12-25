import numpy as np
import pytest
from vnvoice.emotion_features import acoustic_features,speaker_profiles

def tone(hz=200,n=16000): return .1*np.sin(2*np.pi*hz*np.arange(n)/16000)

def test_pitch():
    f=acoustic_features(tone()); assert abs(f['pitch_hz']-200)<5; assert f['active_ratio']==1; assert f['pause_ms']==0

def test_pause():
    f=acoustic_features(np.r_[tone(),np.zeros(3200),tone()]); assert f['pause_ms']==200

def test_silence():
    f=acoustic_features(np.zeros(16000)); assert f['pitch_hz'] is None and f['active_ratio']==0

def test_invalid():
    with pytest.raises(ValueError): acoustic_features([float('nan')])

def test_profile():
    f=acoustic_features(tone()); rows=[dict(speaker='A',emotion='neutral',event='speech',acoustics=f) for _ in range(3)]
    rows.append(dict(speaker='A',emotion='angry',event='speech',acoustics=acoustic_features(tone(250)*2)))
    rows.append(dict(speaker='B',emotion='neutral',event='speech',acoustics=f))
    p=speaker_profiles(rows); assert set(p)=={'A'}; assert 5.9<rows[3]['relative_energy_db']<6.2; assert 'relative_pitch_st' not in rows[4]

def test_cancel():
    from threading import Event
    e=Event();e.set()
    with pytest.raises(InterruptedError): acoustic_features(tone(),cancel=e)

def test_analysis_integration(tmp_path):
    import soundfile as sf
    from vnvoice.emotional_dubbing import analyse
    from vnvoice.video_tools import Cue
    from types import SimpleNamespace
    class R:
        def create_stream(self): return SimpleNamespace(accept_waveform=lambda *a:None,result=SimpleNamespace(text='你好',event='speech',emotion='neutral'))
        def decode_stream(self,s): pass
    wav=tmp_path/'a.wav';sf.write(wav,tone(n=48000),16000)
    rows=analyse(wav,[Cue(i*1000,(i+1)*1000,'a',speaker='A') for i in range(3)],R(),acoustic=True)
    assert all(r['acoustics']['pitch_hz']==200 and r['relative_energy_db']==0 for r in rows)

def test_independent_source_review(tmp_path,monkeypatch):
    import soundfile as sf
    from types import SimpleNamespace
    from vnvoice.video_tools import Cue
    from vnvoice.emotional_dubbing import analyse_source
    import vnvoice.chinese_asr as engine
    class R:
        def create_stream(self): return SimpleNamespace(accept_waveform=lambda *a:None,result=SimpleNamespace(text='你好',event='speech',emotion='neutral'))
        def decode_stream(self,s): pass
    monkeypatch.setattr(engine,'resolve_gap_verifier',lambda *a:('sensevoice',{'path':'fake'},''))
    monkeypatch.setattr(engine,'create_recognizer',lambda *a:R())
    wav=tmp_path/'a.wav';sf.write(wav,tone(n=48000),16000)
    report=analyse_source(wav,[Cue(i*1000,(i+1)*1000,'a',speaker='A') for i in range(3)],'zh')
    assert report['profiles']['A']['neutral_count']==3
    assert report['rows'][0]['acoustics']['recognized_chars_per_active_second']==2
