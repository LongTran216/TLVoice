import wave
from types import SimpleNamespace as S
from vnvoice.asr_recovery import recover_gaps, verify_recovered
from vnvoice.inference_director import InferenceDirector
from vnvoice.recognition_recovery_state import can_publish_gap_checkpoint
from vnvoice.recognition_report import recognition_diagnostics, completion_text, diagnostic_issues


def audio(tmp_path):
    p=tmp_path/'audio.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes((12000).to_bytes(2,'little')*160000)
    return p


def row(a,b,text='xin chào'):
    return S(start=a,end=b,text=text,words=[],avg_logprob=-.2,no_speech_prob=.05,compression_ratio=1.)


class Model:
    def __init__(self, partial=False): self.calls=0; self.partial=partial
    def transcribe(self,samples,**opts):
        self.calls+=1
        return iter([row(0,len(samples)/16000*(.5 if self.partial else 1))]),None


def test_resume_advances_past_cached_candidates(tmp_path):
    wav=audio(tmp_path); checkpoint=tmp_path/'cache'; spans=[(i*16000,i*16000+12000) for i in range(6)]
    outputs=[]; calls=[]; reports=[]
    for _ in range(4):
        m=Model(); report={}
        result=recover_gaps(m,wav,[],'vi',10,{'beam_size':4},fraction=2,max_candidates=2,speech_spans=spans,checkpoint=checkpoint,report=report)
        outputs.append(len(result)); calls.append(m.calls); reports.append(report)
    assert outputs==[2,4,6,6]
    assert calls==[4,4,4,0]
    assert [r['deferred'] for r in reports]==[4,2,0,0]
    assert [r['status'] for r in reports]==['partial','partial','checked','checked']
    assert [r['pass_hits'] for r in reports]==[0,4,8,12]
    assert not can_publish_gap_checkpoint(reports[0],{})
    assert can_publish_gap_checkpoint(reports[2],{})
    print('RC1010 synthetic bounded resume: rows',outputs,'new calls',calls,'cache hits',[r['pass_hits'] for r in reports])


def test_partial_agreement_remains_unresolved(tmp_path):
    report={}
    result=recover_gaps(Model(partial=True),audio(tmp_path),[],'vi',10,{'beam_size':4},speech_spans=[(0,16000)],report=report)
    assert len(result)==1 and report['accepted']==1
    assert report['unresolved_regions']==[{'start':.5,'end':1.,'reason':'partial_agreement'}]
    assert not can_publish_gap_checkpoint(report,{})


def test_verifier_cache_replays_later_hit_after_denial(tmp_path):
    wav=audio(tmp_path); folder=tmp_path/'cache'; a,b=row(0,1),row(2,3)
    class V:
        def __init__(self): self.calls=0
        def create_stream(self): return S(accept_waveform=lambda *x:None,result=S(text='xin chào'))
        def decode_stream(self,stream): self.calls+=1
    v=V(); opts=dict(checkpoint=folder,language='vi')
    assert verify_recovered([b],[],wav,v,**opts)==[b]
    d=InferenceDirector(10)
    with d.attempt('earlier',4): pass
    report={}
    assert verify_recovered([a,b],[],wav,v,inference=d,report=report,**opts)==[b]
    assert v.calls==1 and report['cache_hits']==1 and report['budget_denied']==1
    # Text or language change invalidates evidence.
    assert verify_recovered([row(2,3,'khác')],[],wav,v,**opts)==[]
    assert v.calls==2
    assert verify_recovered([b],[],wav,v,checkpoint=folder,language='zh')==[b]
    assert v.calls==3


def test_publication_gate_rejects_missing_or_partial_evidence():
    good=dict(status='checked',deferred=0,unresolved=0,budget_denied=0)
    assert can_publish_gap_checkpoint(good,{},dict(budget_denied=0,unresolved=0))
    for broken in ({},dict(good,deferred=1),dict(good,unresolved=1),dict(good,budget_denied=1),dict(good,deferred=False)):
        assert not can_publish_gap_checkpoint(broken,{})
    assert not can_publish_gap_checkpoint(good,{'deferred':1})
    assert not can_publish_gap_checkpoint(good,{},dict(status='unavailable'))
    assert not can_publish_gap_checkpoint(good,{},dict(budget_denied=0,unresolved=1))


def test_diagnostics_distinguish_pending_from_completed():
    d=recognition_diagnostics({'recognition_performance':{'gap_recovery':{'status':'partial','deferred':3,'unresolved':2,'pass_hits':4,'unresolved_regions':[{'text':'private'}]},'gap_verifier':{'status':'unavailable'}}})
    assert 'private' not in str(d)
    assert 'Còn vùng chưa xác minh' in completion_text(10,0,d)
    assert len(diagnostic_issues(d))==3


def test_verifier_rejects_out_of_pcm(tmp_path):
    report={}
    assert verify_recovered([row(9,11)],[],audio(tmp_path),None,report=report)==[]
    assert report['unresolved']==1 and report['calls']==0
