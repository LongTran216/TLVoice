import wave
from types import SimpleNamespace as S
import numpy as np
from vnvoice.deep_gap_recovery import recover_residual
from vnvoice.recovery_policy import DecodeBudget
from test_rc342_acoustic_planning import write

class Empty:
    def __init__(self): self.lengths=[]
    def transcribe(self,x,**kw):
        self.lengths.append(len(x)/16000)
        return iter([]),S(language='zh')

def run(tmp_path,regions,seconds,calls=1):
    p=write(tmp_path/'x.wav',np.full(8*16000,1000,dtype=np.int16))
    m=Empty(); events=[]
    with wave.open(str(p),'rb') as f:
        out=recover_residual(m,f,regions,[],'zh',dict(beam_size=3,patience=1),mode='balanced',budget=DecodeBudget(calls,seconds),progress=lambda a,b,c:events.append((a,b)))
    assert events==sorted(events)
    return m.lengths,out.deep_report

def test_salvage_group(tmp_path):
    lengths,r=run(tmp_path,[(1000,1500),(2000,2500),(3000,3500)],1.7)
    assert lengths==[1.7] and r['checked']==1 and r['deferred']==2
    assert r['budget_split_groups']>=1 and r['audio_seconds']<=1.7

def test_skip_large_first_target(tmp_path):
    lengths,r=run(tmp_path,[(1000,3000),(3500,4000)],1.7)
    assert lengths==[1.7] and r['checked']==1 and r['deferred']==1

def test_full_group_unchanged(tmp_path):
    lengths,r=run(tmp_path,[(1000,1500),(2000,2500)],5)
    assert lengths==[2.7] and r['checked']==2 and r['budget_split_groups']==0

def test_no_budget_no_split(tmp_path):
    lengths,r=run(tmp_path,[(1000,1500),(2000,2500)],1.7,0)
    assert not lengths and r['deferred']==2 and r['budget_split_groups']==0

def test_packed_salvage(tmp_path):
    from vnvoice.gap_batch_asr import recognize_packed
    p=write(tmp_path/'p.wav',np.full(8*16000,1000,dtype=np.int16))
    m=Empty()
    with wave.open(str(p),'rb') as f:
        out=recognize_packed(m,f,[(1000,1500),(2000,2500),(3000,3500)],'zh',dict(beam_size=3,patience=1),retry=False,budget=DecodeBudget(1,1.6))
    assert m.lengths==[1.6]
    assert out.packed_report['budget_split_packs']==1 and out.packed_report['deferred']==1

def test_packed_skip_oversize_first(tmp_path):
    from vnvoice.gap_batch_asr import recognize_packed
    p=write(tmp_path/'p.wav',np.full(8*16000,1000,dtype=np.int16))
    m=Empty()
    with wave.open(str(p),'rb') as f:
        out=recognize_packed(m,f,[(1000,3000),(3500,4000)],'zh',dict(beam_size=3,patience=1),retry=False,budget=DecodeBudget(1,.5))
    assert m.lengths==[.5] and out.packed_report['deferred']==1

def test_packed_salvage_keeps_native_timecode(tmp_path):
    from vnvoice.gap_batch_asr import recognize_packed
    from test_rc339_gap_packing import segment
    class Recognizer:
        def transcribe(self,x,**kw):
            return iter([segment(.1,.4,'一'),segment(1.2,1.5,'二')]),S(language='zh')
    p=write(tmp_path/'p.wav',np.full(8*16000,1000,dtype=np.int16))
    with wave.open(str(p),'rb') as f:
        out=recognize_packed(Recognizer(),f,[(1000,1500),(2000,2500),(3000,3500)],'zh',dict(beam_size=3,patience=1),retry=False,budget=DecodeBudget(1,1.6))
    assert [(c.start_ms,c.end_ms,c.text) for c in out]==[(1100,1400,'一'),(2100,2400,'二')]
