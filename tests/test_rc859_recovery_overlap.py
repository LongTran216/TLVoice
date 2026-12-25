import wave
from types import SimpleNamespace as S
import pytest
from vnvoice.asr_recovery import recover_gaps

@pytest.fixture
def pcm(tmp_path):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x01\x00'*160000)
    return p

def row(a,b):
    return S(start=a,end=b,text='Xin chào',avg_logprob=-.2,no_speech_prob=.1,compression_ratio=1.,words=[])

class Model:
    def __init__(self, fn): self.fn=fn; self.calls=0; self.lengths=[]
    def transcribe(self,a,**kw):
        self.calls+=1; self.lengths.append(len(a)); return iter(self.fn(len(a))),None

def test_overlapping_gates_do_not_duplicate_cues(pcm):
    m=Model(lambda n:[row(.2,1.8)])
    out=recover_gaps(m,pcm,[],'vi',10,{'beam_size':4},gate=lambda x:[(0,32000),(8000,40000)],fraction=1)
    assert len(out)==1 and out[0].start==pytest.approx(.2)
    assert m.calls==3  # second gate is shortened; mock result exceeds remaining PCM

def test_fully_covered_gate_skips_inference(pcm):
    m=Model(lambda n:[row(0,n/16000)])
    out=recover_gaps(m,pcm,[],'vi',10,{'beam_size':4},gate=lambda x:[(0,48000),(8000,40000)],fraction=1)
    assert len(out)==1 and m.calls==2

def test_segment_outside_pcm_rejected(pcm):
    m=Model(lambda n:[row(.1,n/16000+.0005)])
    out=recover_gaps(m,pcm,[],'vi',10,{'beam_size':4},speech_spans=[(0,16000)],fraction=1)
    assert out==[] and m.calls==1

def test_fractional_gap_anchored_to_samples(pcm):
    old=row(0,1.00003)
    m=Model(lambda n:[row(0,n/16000)])
    out=recover_gaps(m,pcm,[old],'vi',10,{'beam_size':4},gate=lambda x:[(0,16000)],fraction=1)
    assert len(out)==2 and out[1].start==pytest.approx(16001/16000)
    assert out[1].start>=old.end
