import wave
import numpy as np
from vnvoice.acoustic_intelligence import quiet_islands,rescue_regions
from vnvoice.dialogue_recovery import scan_gaps_pcm

def mixed():
    t=np.arange(16000,dtype=np.float32)
    tone=np.sin(2*np.pi*500*t/16000).astype(np.float32)
    return np.concatenate([tone*.15,tone*.005,tone*.15])

def test_quiet_island_and_silence():
    assert quiet_islands(mixed())==[(16000,32000)]
    assert quiet_islands(np.zeros(48000))==[]
    assert quiet_islands(np.ones(48000)*.005)==[]

def test_primary_rescue_mixed():
    report={}
    def gate(x,t):
        return [(0,len(x))] if len(x)==16000 and np.max(np.abs(x))>.014 else []
    assert rescue_regions(mixed(),[],.5,gate,background_report=report)[0]==[(16000,32000)]
    assert report['local_quiet_rescue_calls']==1

def test_gap_scan_recovers_mixed(tmp_path):
    p=tmp_path/'mixed.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''));f.writeframes((mixed()*32768).astype('<i2').tobytes())
    def gate(x,t):
        return [(0,len(x))] if len(x)==16000 and .014<np.max(np.abs(x))<.03 else []
    report=scan_gaps_pcm(p,[],gate=gate)
    assert report['speech_spans']==[(16000,32000)]
    assert report['local_quiet_rescue_calls']==1 and report['vad_calls']==3

def test_gap_scan_budget_and_existing_cue(tmp_path):
    from vnvoice.video_tools import Cue
    x=np.tile(mixed(),4)
    p=tmp_path/'many.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''));f.writeframes((x*32768).astype('<i2').tobytes())
    def gate(x,t):
        return [(0,len(x))] if len(x)==16000 and .014<np.max(np.abs(x))<.03 else []
    report=scan_gaps_pcm(p,[Cue(1000,2000,'existing')],gate=gate)
    assert report['local_quiet_rescue_calls']==2
    assert report['local_quiet_deferred']==1
    assert all(a>=32000 for a,b in report['speech_spans'])
