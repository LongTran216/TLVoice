import numpy as np
from vnvoice.dialogue_recovery import scan_gaps_pcm
from vnvoice.video_tools import Cue
from test_rc342_acoustic_planning import write


def test_short_alternate_keeps_real_context_and_clips(tmp_path, monkeypatch):
    from vnvoice import acoustic_intelligence
    monkeypatch.setattr(acoustic_intelligence,'recovery_view',lambda x:(x,'original'))
    p=write(tmp_path/'x.wav',np.full(32000,100,dtype=np.int16))
    calls=[]
    def gate(x,threshold):
        calls.append((len(x),threshold))
        return [(0,len(x))] if threshold==.25 and len(x)>=3200 else []
    out=scan_gaps_pcm(p,[Cue(0,900,'a'),Cue(1050,2000,'b')],gate=gate)
    assert out['speech_spans']==[(14400,16800)]
    assert calls==[(12000,.35),(12000,.25)]
    assert out['short_context_alternate_calls']==1
    assert out['extra_context_samples']==12000


def test_silent_residual_skips_alternate(tmp_path):
    x=np.zeros(16000,dtype=np.int16); x[:8000]=100
    p=write(tmp_path/'x.wav',x)
    calls=[]
    def gate(x,threshold):
        calls.append(threshold); return [(0,8000)]
    out=scan_gaps_pcm(p,[],gate=gate)
    assert calls==[.35]
    assert out['speech_spans']==[(0,8000)]


def test_short_gap_zero_never_calls_detector(tmp_path):
    x=np.full(32000,100,dtype=np.int16); x[14400:16800]=0
    p=write(tmp_path/'x.wav',x)
    def gate(*args): raise AssertionError('silent target')
    out=scan_gaps_pcm(p,[Cue(0,900,'a'),Cue(1050,2000,'b')],gate=gate)
    assert not out['speech_spans'] and out['vad_calls']==0
