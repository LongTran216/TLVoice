import wave
import numpy as np
from vnvoice.dialogue_recovery import scan_gaps_pcm

def wav(tmp_path, seconds):
    p=tmp_path/'audio.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(np.full(round(seconds*16000),1000,dtype='<i2').tobytes())
    return p

def test_fully_covered_tail_core_not_decoded_again(tmp_path):
    calls=[]
    def gate(x,t):
        calls.append(len(x)); return [(0,len(x))]
    r=scan_gaps_pcm(wav(tmp_path,15.25),[],gate=gate)
    assert r['speech_spans']==[(0,244000)]
    assert r['covered_core_skips']==1 and len(calls)==1

def test_previous_core_evidence_excludes_alternate(tmp_path):
    calls=[]
    def gate(x,t):
        calls.append((len(x),t))
        if len(calls)==1: return [(0,len(x))]
        if t==.35: return [(16000,len(x))]
        raise AssertionError('overlap already covered')
    r=scan_gaps_pcm(wav(tmp_path,20),[],gate=gate)
    assert r['speech_spans']==[(0,320000)] and len(calls)==2

def test_uncovered_overlap_still_eligible(tmp_path):
    calls=[]
    def gate(x,t):
        calls.append(t)
        if len(calls)==1: return [(0,240000)]
        if len(calls)==2: return []
        if t==.35: return [(0,len(x))]
        return []
    r=scan_gaps_pcm(wav(tmp_path,20),[],gate=gate)
    assert r['speech_spans']==[(0,320000)] and len(calls)>=3
