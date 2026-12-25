import wave
import threading
from types import SimpleNamespace as S
import numpy as np
import pytest
from vnvoice import acoustic_rescue as ar
from vnvoice.recovery_policy import DecodeBudget
from vnvoice.video_tools import Cue

def pcm(tmp_path,samples):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes((samples*32768).astype('<i2').tobytes())
    return p

def test_views_preserve_sample_count_and_quiet_signal():
    t=np.arange(32000)/16000
    x=(.001*np.sin(t*4000)+.002*np.sin(t*2200)).astype(np.float32)
    for view in (ar.level_view(x),ar.noise_view(x)):
        assert view.shape==x.shape and view.dtype==np.float32 and np.isfinite(view).all()
        assert np.max(np.abs(view))<=1
    assert np.linalg.norm(ar.level_view(x))>np.linalg.norm(x)*5
    assert not np.any(ar.level_view(np.zeros_like(x)))
    assert not np.any(ar.noise_view(np.zeros_like(x)))

def test_consensus_rejects_conflicts_and_ambiguous_times():
    c=Cue(100,500,'你好')
    assert ar.consensus([c],[Cue(120,510,'你好')])==[c]
    assert ar.consensus([c],[Cue(100,500,'你坏')])==[]
    assert ar.consensus([c],[Cue(350,750,'你好')])==[]
    assert ar.consensus([c],[Cue(100,500,'你好'),Cue(110,510,'你好')])==[]

def test_adjacent_targets_remain_distinct_and_zero_not_speech(tmp_path,monkeypatch):
    p=pcm(tmp_path,np.concatenate([np.ones(32000)*.005,np.zeros(16000)]))
    called=[]
    def decode(model,stream,x,lo,target,language,opts,budget,cancel,beam):
        assert budget.claim(len(x)/16000);called.append(target)
        a,b=target
        return [Cue(a+100,a+300,'你好')]
    monkeypatch.setattr(ar,'_decode',decode)
    monkeypatch.setattr(ar,'vad_support',lambda *a:True)
    with wave.open(str(p),'rb') as f:
        out,r=ar.rescue(None,f,[(0,1000),(1000,2000),(2000,3000)],[],'zh',dict(beam_size=3,patience=1),DecodeBudget(6,20))
    assert len(out)==2 and set(called)=={(0,1000),(1000,2000)}
    assert any(t['status']=='no_pcm_signal' for t in r['targets'])
    assert r['calls']==4

def test_failed_first_route_can_switch_and_confirm(tmp_path,monkeypatch):
    p=pcm(tmp_path,np.sin(np.arange(32000)/10)*.003)
    calls=[]
    def decode(model,stream,x,lo,target,lang,opts,budget,cancel,beam):
        assert budget.claim(len(x)/16000);calls.append(x.copy())
        return [] if len(calls)==1 else [Cue(600,900,'你好')]
    monkeypatch.setattr(ar,'_decode',decode)
    monkeypatch.setattr(ar,'vad_support',lambda *a:True)
    with wave.open(str(p),'rb') as f:
        out,r=ar.rescue(None,f,[(500,1000)],[],'zh',dict(beam_size=3,patience=1),DecodeBudget(3,10))
    assert len(out)==1 and r['calls']==3

def test_cancellation_and_denied_budget(tmp_path):
    p=pcm(tmp_path,np.ones(16000)*.005); stop=threading.Event()
    with wave.open(str(p),'rb') as f:
        out,r=ar.rescue(None,f,[(0,1000)],[],'vi',dict(beam_size=3,patience=1),DecodeBudget(1,10))
        assert not out and r['deferred']==1 and r['calls']==0
        stop.set()
        with pytest.raises(InterruptedError):ar.rescue(None,f,[(0,1000)],[],'vi',{},DecodeBudget(3,10),stop)

def test_native_pcm_word_gate(tmp_path):
    x=np.ones(16000)*.04;x[3200:8000]=0;p=pcm(tmp_path,x)
    class Model:
        def transcribe(self,*args,**kwargs):
            return [S(start=.2,end=.5,text='你好',words=[S(start=.2,end=.5,word='你好',probability=.99)],avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.)],None
    with wave.open(str(p),'rb') as f:
        assert ar._decode(Model(),f,x.astype(np.float32),0,(0,1000),'zh',dict(patience=1),DecodeBudget(1,3),None,3)==[]

def test_vad_disagreement_is_pending_not_silence(tmp_path,monkeypatch):
    p=pcm(tmp_path,np.sin(np.arange(16000)/10)*.01)
    monkeypatch.setattr(ar,'vad_support',lambda *a:False)
    with wave.open(str(p),'rb') as f:
        out,r=ar.rescue(None,f,[(0,1000)],[],'vi',dict(beam_size=3,patience=1),DecodeBudget(4,10))
        assert not out and r['calls']==0
        assert r['targets'][0]['status']=='vad_unconfirmed_pending'

def test_negative_alternate_vad_stops_after_empty_supported_view(tmp_path,monkeypatch):
    p=pcm(tmp_path,np.sin(np.arange(32000)/10)*.003)
    # Exercise the legacy alternative route without any background witness.
    from vnvoice import contextual_denoise
    monkeypatch.setattr(contextual_denoise,'contextual_view',lambda f,a,b,**kw:(np.zeros((b-a)*16,dtype=np.float32),'raw'))
    votes=iter([False,True]); calls=[]
    monkeypatch.setattr(ar,'vad_support',lambda *a:next(votes))
    def decode(model,stream,x,lo,target,language,opts,budget,cancel,beam):
        assert budget.claim(len(x)/16000);calls.append(lo);return []
    monkeypatch.setattr(ar,'_decode',decode)
    with wave.open(str(p),'rb') as f:
        result,r=ar.rescue(None,f,[(500,1000)],[],'vi',dict(beam_size=3,patience=1),DecodeBudget(6,20))
    assert not result and r['calls']==1 and r['deferred']==1
    assert calls==[0] # wide alternative had speech vote; decoded first
    assert r['targets'][0]['status']=='alternate_deferred_no_candidate'

def test_partial_coverage_empty_first_does_not_spend_alternate(tmp_path,monkeypatch):
    p=pcm(tmp_path,np.sin(np.arange(32000)/10)*.003)
    monkeypatch.setattr(ar,'vad_support',lambda *a:True)
    def decode(model,stream,x,lo,target,language,opts,budget,cancel,beam):
        assert budget.claim(len(x)/16000);return []
    monkeypatch.setattr(ar,'_decode',decode)
    with wave.open(str(p),'rb') as f:
        result,r=ar.rescue(None,f,[(500,1600)],[Cue(500,1100,'đã có')],'vi',dict(beam_size=3,patience=1),DecodeBudget(6,20))
    assert not result and r['calls']==1 and r['deferred']==1
    assert r['targets'][0]['partial_target']

def test_timing_digital_edges_keep_every_nonzero_sample_and_text(tmp_path):
    from vnvoice.selected_timing import tighten_proposals
    # Nonzero cells at fractional-ms boundaries must remain inside the cue.
    samples=np.zeros(32000); samples[8001:15999]=.02
    p=pcm(tmp_path,samples)
    c=Cue(0,2000,'你好',speaker='A')
    with wave.open(str(p),'rb') as f:
        result,changes=tighten_proposals(f,[c])
    assert (result[0].start_ms,result[0].end_ms)==(500,1000)
    assert result[0].text==c.text and result[0].speaker==c.speaker
    assert (c.start_ms,c.end_ms,c.text) in changes
    with wave.open(str(p),'rb') as f:
        result,changes=tighten_proposals(f,[c],protected=[(0,2000,'你好')])
    assert result==[c] and not changes

def test_nonzero_low_amplitude_edges_are_not_trimmed(tmp_path):
    from vnvoice.selected_timing import tighten_proposals
    p=pcm(tmp_path,np.ones(32000)/32768)
    c=Cue(0,2000,'tiếng nhỏ')
    with wave.open(str(p),'rb') as f:
        result,changes=tighten_proposals(f,[c])
    assert result==[c] and not changes


def test_timing_preserves_evidence_receipts(tmp_path):
    from vnvoice.selected_timing import evidence_bound_keys,tighten_proposals
    from vnvoice.verified_strategy_memory import cue_key
    samples=np.zeros(48000); samples[8000:16000]=.02
    p=pcm(tmp_path,samples)
    original=Cue(0,2000,'原文')
    conflict=Cue(2000,3000,'different')
    deep={'verified_strategy_candidates':[{'keys':[cue_key(original)]}],
          'conflict_verification':{'examples':[{'start_ms':2000,'end_ms':3000,'kept_text':'old'}]}}
    protected=evidence_bound_keys([original,conflict],deep)
    assert protected=={(0,2000,'原文'),(2000,3000,'different')}
    with wave.open(str(p),'rb') as f:
        result,changes=tighten_proposals(f,[original,conflict],protected=protected)
    assert result==[original,conflict] and not changes
