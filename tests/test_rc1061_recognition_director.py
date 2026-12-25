"""Shared budget admission with actual PCM and deterministic fake engines."""
import wave
from threading import Event
from types import SimpleNamespace as S
import pytest
from vnvoice.adaptive_asr import retry_segments
from vnvoice.asr_recovery import verify_recovered
from vnvoice.inference_director import InferenceDirector
from vnvoice.recognition_recovery_state import can_publish_gap_checkpoint

@pytest.fixture
def pcm(tmp_path):
    p=tmp_path/'source.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(b'\x01\x02'*480000)
    return p

def row(a,b,text='hello',score=-1.5):
    return S(start=a,end=b,text=text,avg_logprob=score,no_speech_prob=.1,compression_ratio=1.,words=[])

class Model:
    def __init__(self, output=()): self.calls=[]; self.output=output
    def transcribe(self,audio,**kw):
        self.calls.append(len(audio)); return iter(self.output),None

class Verifier:
    def __init__(self,text='hello'): self.calls=[]; self.text=text
    def create_stream(self):
        s=S(result=S(text=self.text)); s.accept_waveform=lambda rate,x:self.calls.append(len(x)); return s
    def decode_stream(self,s): pass

def director(remaining):
    d=InferenceDirector(30)
    with d.attempt('prior',12-remaining): pass
    return d

@pytest.mark.parametrize('remaining,expected',[(1.5,19200),(1.,16000)])
def test_retry_uses_shared_budget_before_quota(pcm,remaining,expected):
    rows=[row(1,4,'long',-2),row(8,9)]
    m=Model([row(.2, .8,score=-.1)] if remaining>1 else [row(0,1,score=-.1)])
    d=director(remaining); r={}
    out=retry_segments(m,pcm,rows,'vi',{'beam_size':3},30,inference=d,report=r)
    # Padded short core is 1.4s, trimmed to 1s if required.
    assert m.calls==[22400 if remaining>1 else expected]
    assert out[0] is rows[0] and out[1] is not rows[1]
    assert r['shared_budget_limited'] and r['shared_budget_deferred']==1
    assert r['planned']==r['accepted']==r['deferred']==1
    assert d.report['audio_seconds']<=12

@pytest.mark.parametrize('remaining',[.1,.5])
def test_retry_no_affordable_core(pcm,remaining):
    rows=[row(1,2),row(4,5)]; d=director(remaining); m=Model(); r={}
    assert retry_segments(m,pcm,rows,'vi',{'beam_size':3},30,inference=d,report=r)==rows
    assert not m.calls and r['shared_budget_deferred']==2 and r['deferred']==2
    assert r['planned']==0 and d.report['calls']==1

def test_full_budget_keeps_original_planner(pcm):
    m=Model(); r={}; rows=[row(1,4,'long',-2),row(8,9)]
    retry_segments(m,pcm,rows,'vi',{'beam_size':3},30,inference=InferenceDirector(30),report=r)
    assert m.calls==[54400] and not r['shared_budget_limited']

def test_verifier_continues_to_affordable_window(pcm):
    old=row(0,.5); long=row(1,4); short=row(8,9); v=Verifier(); r={}; d=director(1.5)
    assert verify_recovered([old,long,short],[old],pcm,v,inference=d,report=r)==[old,short]
    assert v.calls==[16000] and r['oversized_deferred']==1 and r['budget_denied']==1
    assert not can_publish_gap_checkpoint(dict(status='checked',deferred=0,unresolved=0,budget_denied=0),{},r)

def test_verifier_affordable_disagreement_not_accepted(pcm):
    long=row(1,4); short=row(8,9); v=Verifier('different'); r={}
    assert verify_recovered([long,short],[],pcm,v,inference=director(1.5),report=r)==[]
    assert v.calls==[16000] and r['unresolved']==1

def test_verifier_exhausted_budget(pcm):
    d=director(0); v=Verifier(); r={}
    assert verify_recovered([row(1,4),row(8,9)],[],pcm,v,inference=d,report=r)==[]
    assert not v.calls and r['budget_denied']==2 and r['oversized_deferred']==0

@pytest.mark.parametrize('stage',['retry','verifier'])
def test_cancel_in_final_callback(pcm,stage):
    e=Event(); cb=lambda *args:e.set(); rows=[row(1,2)]
    with pytest.raises(InterruptedError):
        if stage=='retry':
            retry_segments(Model(),pcm,rows,'vi',{'beam_size':3},30,cancel=e,progress=lambda done,total,msg: e.set() if done==total else None)
        else: verify_recovered(rows,[],pcm,Verifier(),cancel=e,progress=cb)

def test_cancel_without_candidates(pcm):
    e=Event(); e.set()
    with pytest.raises(InterruptedError): retry_segments(Model(),pcm,[],'vi',{'beam_size':3},30,cancel=e)

def test_diagnostics_reports_budget_details():
    from vnvoice.recognition_report import recognition_diagnostics
    out=recognition_diagnostics({'recognition_performance':{'retry_selection':{'shared_budget_deferred':2,'planning_samples_limit':24000},'gap_verifier':{'oversized_deferred':1}}})['recognition_performance']
    assert out['retry_selection']['shared_budget_deferred']==2 and out['gap_verifier']['oversized_deferred']==1

@pytest.mark.parametrize('limited',[True,False])
def test_retry_stage_not_published_when_shared_budget_limited(tmp_path,monkeypatch,limited):
    import sys
    from vnvoice import subtitle_ai, model_manager, asr_runtime, adaptive_asr
    source=tmp_path/'source.mp4'; source.write_bytes(b'fake')
    model=tmp_path/'model'; model.mkdir(); (model/'model.bin').write_bytes(b'm')
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(model)})
    def extract(source,target,cancel=None):
        with wave.open(str(target),'wb') as f:
            f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(64000))
        return {}
    monkeypatch.setattr(asr_runtime,'extract_audio',extract)
    class Engine:
        def __init__(self,*a,**k): pass
        def transcribe(self,*a,**k): return iter([row(.1,1,'hello',-.1)]),S(language='en')
    monkeypatch.setitem(sys.modules,'faster_whisper',S(WhisperModel=Engine))
    calls=[]
    def retry(model,wav,rows,*args,**kw):
        calls.append(1); kw['report'].update(shared_budget_limited=limited,deferred=int(limited),budget_denied=0); return rows
    monkeypatch.setattr(adaptive_asr,'retry_segments',retry)
    cache=tmp_path/'cache'
    opts=dict(language='en',recognition_mode='precise',alignment_mode='fast',gap_recovery=False,checkpoint_dir=cache)
    subtitle_ai.transcribe_video(str(source),**opts)
    assert bool(list(cache.rglob('retry-rc727.json'))) is not limited
    subtitle_ai.transcribe_video(str(source),**opts)
    assert len(calls)==(2 if limited else 1)
