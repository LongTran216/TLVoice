import pytest
import numpy as np
import soundfile as sf
from vnvoice.video_tools import Cue
from vnvoice import subtitle_dubbing as d

def test_nested_overlap():
    cues=[Cue(0,1000,'a'),Cue(100,200,'b'),Cue(300,400,'c')]
    warnings=d.audit_timeline_conflicts(cues,[(0,1000,1),(100,100,1),(300,100,1)],1000)
    assert len(warnings)==2 and 'Câu 1 và 3' in warnings[1]

def test_preflight_before_synthesis(tmp_path,monkeypatch):
    import vnvoice.service
    monkeypatch.setattr(vnvoice.service,'synthesize',lambda *a,**k:pytest.fail('unexpected synthesis'))
    with pytest.raises(ValueError,match='chồng timecode'):
        d.render_subtitle_dubbing([Cue(0,200,'a'),Cue(0,300,'b')],str(tmp_path/'out.wav'),target_duration_ms=1000)

def test_refit_actual_length(tmp_path,monkeypatch):
    import vnvoice.service
    monkeypatch.setattr(vnvoice.service,'synthesize',lambda text,out,voice='':sf.write(out,np.full(26400,.2),24000))
    calls=[]
    def filt(src,dst,tempo,rate,cancel=None):
        calls.append(tempo)
        frames=sf.info(src).frames
        # Exact compatible PCM skips the original unity-tempo conversion.
        n=frames if tempo==1 else (24500 if len(calls)==1 else int(frames/tempo))
        sf.write(dst,np.full(n,.2),rate)
    monkeypatch.setattr(d,'run_audio_filter',filt)
    out=d.render_subtitle_dubbing([Cue(0,1000,'a')],str(tmp_path/'out.wav'),target_duration_ms=1000,alignment_mode='safe')
    assert len(calls)==2 and calls[0]>1 and calls[0]<calls[-1]<=1.3
    assert sf.info(out).frames==24000

def test_failed_refit_preserves_existing(tmp_path,monkeypatch):
    import vnvoice.service
    monkeypatch.setattr(vnvoice.service,'synthesize',lambda text,out,voice='':sf.write(out,np.full(31200,.2),24000))
    monkeypatch.setattr(d,'run_audio_filter',lambda src,dst,tempo,rate,cancel=None:sf.write(dst,np.full(31200,.2),rate))
    out=tmp_path/'out.wav';out.write_bytes(b'old')
    with pytest.raises(ValueError,match='vượt khung'):
        d.render_subtitle_dubbing([Cue(0,1000,'a')],str(out),target_duration_ms=1000,alignment_mode='safe')
    assert out.read_bytes()==b'old'
