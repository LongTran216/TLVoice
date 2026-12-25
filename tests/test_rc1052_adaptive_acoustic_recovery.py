"""Tight VAD residual fallback after blocked context projection."""
import wave
from types import SimpleNamespace as S
from threading import Event
import pytest
from vnvoice.asr_recovery import recover_gaps
from vnvoice.inference_director import InferenceDirector
from vnvoice.recognition_recovery_state import can_publish_gap_checkpoint

@pytest.fixture
def wav(tmp_path):
    path=tmp_path/'speech.wav'
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x00\x10\x00\xf0'*80000)
    return path

def row(a,b,text='xin chào',score=-.2):
    return S(start=a,end=b,text=text,words=[],avg_logprob=score,no_speech_prob=.05,compression_ratio=1.)

class Model:
    def __init__(self, fn=None): self.calls=[]; self.fn=fn or (lambda n,beam:[row(0,n/16000)])
    def transcribe(self,samples,**opts):
        self.calls.append((len(samples),opts['beam_size']))
        return iter(self.fn(*self.calls[-1])),None

def recover(wav,model,**kw):
    report={}; old=row(0,1,'câu cũ')
    args=dict(speech_spans=[(0,24000)],fraction=2,report=report)
    args.update(kw)
    out=recover_gaps(model,wav,[old],'vi',10,{'beam_size':4},**args)
    assert out[0] is old
    return out,report

def test_tight_fallback_recovers_without_context_words(wav):
    m=Model(); out,r=recover(wav,m)
    assert m.calls==[(12000,4),(8000,4),(8000,6)]
    assert [(s.start,s.end) for s in out]==[(0,1),(1,1.5)]
    assert r['tight_retry_queued']==r['tight_retry_checked']==r['tight_retry_accepted']==1
    assert r['audio_seconds']==1.75 and r['unresolved']==r['deferred']==0
    assert can_publish_gap_checkpoint(r,{})

@pytest.mark.parametrize('bad',[[],[row(0,.8)],[row(0,.75,score=-1.2)]])
def test_no_retry_for_weak_empty_or_invalid_primary(wav,bad):
    m=Model(lambda *_:bad); out,r=recover(wav,m)
    assert len(out)==1 and m.calls==[(12000,4)]
    assert r['tight_retry_queued']==0 and r['unresolved']==1

def test_tight_disagreement_still_unresolved(wav):
    m=Model(lambda n,b:[row(0,n/16000,'xin chào' if b==4 else 'tạm biệt')]); out,r=recover(wav,m)
    assert len(out)==1 and len(m.calls)==3 and r['tight_retry_accepted']==0 and r['unresolved']==1

def test_shared_budget_denies_tight_without_overrun(wav):
    d=InferenceDirector(10); d.report['audio_limit']=1.5
    m=Model(); out,r=recover(wav,m,inference=d)
    assert len(out)==1 and m.calls==[(12000,4)] and d.report['audio_seconds']==.75
    assert r['tight_retry_deferred']==1 and r['deferred']==1 and not can_publish_gap_checkpoint(r,{})

def test_original_candidates_before_optional_retry(wav):
    m=Model(); out,r=recover(wav,m,speech_spans=[(0,24000),(32000,48000)],max_candidates=2)
    assert m.calls==[(16000,4),(16000,6),(12000,4)]
    assert [(s.start,s.end) for s in out]==[(0,1),(2,3)]
    assert r['tight_retry_deferred']==1

def test_resume_blocked_evidence_does_not_spend_candidate_again(wav,tmp_path):
    cp=tmp_path/'cache'; m=Model(); out,r=recover(wav,m,checkpoint=cp,max_candidates=1)
    assert len(out)==1 and m.calls==[(12000,4)] and r['tight_retry_deferred']==1
    m=Model(); out,r=recover(wav,m,checkpoint=cp,max_candidates=1)
    assert m.calls==[(8000,4),(8000,6)] and len(out)==2 and r['tight_retry_blocked_hits']==1
    m=Model(lambda *_:pytest.fail('warm cache')); out,r=recover(wav,m,checkpoint=cp,max_candidates=1)
    assert len(out)==2 and r['tight_retry_blocked_hits']==1 and r['pass_hits']==2

def test_cancel_after_blocked_projection(wav):
    e=Event()
    def progress(*_): e.set()
    with pytest.raises(InterruptedError): recover(wav,Model(),cancel=e,progress=progress)

def test_diagnostics_expose_retry(wav):
    from vnvoice.recognition_report import recognition_diagnostics
    _,r=recover(wav,Model())
    d=recognition_diagnostics({'recognition_performance':{'gap_recovery':r}})
    assert 'tight_retry_accepted' in str(d)

def test_blocked_checkpoint_damaged_is_not_evidence(wav,tmp_path):
    cp=tmp_path/'cache'; recover(wav,Model(),checkpoint=cp,max_candidates=1)
    blocked=list(cp.glob('gap-blocked-*.json')); assert len(blocked)==1
    blocked[0].write_text('{',encoding='utf8')
    m=Model(); out,r=recover(wav,m,checkpoint=cp,max_candidates=1)
    assert len(out)==1 and m.calls==[(12000,4)] and r['tight_retry_blocked_hits']==0

def test_blocked_checkpoint_pcm_change_is_not_reused(wav,tmp_path):
    cp=tmp_path/'cache'; recover(wav,Model(),checkpoint=cp,max_candidates=1)
    with wave.open(str(wav),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x00\x20\x00\xe0'*80000)
    m=Model(); out,r=recover(wav,m,checkpoint=cp,max_candidates=1)
    assert len(out)==1 and m.calls==[(12000,4)] and r['tight_retry_blocked_hits']==0

def test_cancel_final_progress_callback(wav):
    e=Event()
    def progress(a,b,_):
        if a==b: e.set()
    with pytest.raises(InterruptedError): recover(wav,Model(),cancel=e,progress=progress)
