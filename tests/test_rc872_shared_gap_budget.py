from types import SimpleNamespace as S
from test_rc859_recovery_overlap import pcm, row, Model
from vnvoice.asr_recovery import recover_gaps, verify_recovered
from vnvoice.inference_director import InferenceDirector


def test_retry_and_gap_share_budget(pcm):
    d=InferenceDirector(10)
    with d.attempt('whisper_retry',2): pass
    m=Model(lambda n:[row(0,n/16000)])
    stats={}
    out=recover_gaps(m,pcm,[],'vi',10,{'beam_size':4},speech_spans=[(0,32000)],fraction=1,inference=d,report=stats)
    assert out==[] and m.calls==0 and stats['budget_denied']==1
    assert d.report['audio_seconds']==2 and d.report['calls']==1


def test_exhausted_budget_skips_gap(pcm):
    d=InferenceDirector(10)
    with d.attempt('whisper_retry',4): pass
    m=Model(lambda n:[row(0,n/16000)])
    stats={}
    assert recover_gaps(m,pcm,[],'vi',10,{'beam_size':4},speech_spans=[(0,16000)],inference=d,report=stats)==[]
    assert m.calls==0 and stats['budget_denied']==1


def test_valid_gap_charges_both_passes(pcm):
    d=InferenceDirector(10)
    m=Model(lambda n:[row(0,n/16000)])
    stats={}
    out=recover_gaps(m,pcm,[],'vi',10,{'beam_size':4},speech_spans=[(0,16000)],inference=d,report=stats)
    assert len(out)==1 and stats['calls']==2 and stats['accepted']==1
    assert d.report['engines']['whisper_gap']['audio_seconds']==2


def test_independent_verifier_budget_preserves_original(pcm):
    d=InferenceDirector(10)
    with d.attempt('whisper_gap',3): pass
    class V:
        calls=0
        def create_stream(self): return S(accept_waveform=lambda *a:None,result=S(text='Xin chào'))
        def decode_stream(self,s): self.calls+=1
    v=V(); old=row(0,1); a=row(2,3); b=row(4,5); stats={}
    out=verify_recovered([old,a,b],[old],pcm,v,inference=d,report=stats)
    assert out==[old,a] and v.calls==1 and stats['budget_denied']==1
    assert d.report['engines']['sherpa_gap']['calls']==1
