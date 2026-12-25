import wave
import numpy as np
from vnvoice.subtitle_completion import completion_groups, completion_dashboard
from vnvoice.recovery_strategy import materially_distinct_view
from vnvoice.deep_gap_recovery import recover_residual
from vnvoice.recovery_policy import DecodeBudget
from test_rc356_deep_recall import Model,row

ACTIONS=[(k,k,'detail') for k in ('recover','auto','deep','full','timing','audit','export')]

def test_groups_keep_every_action_and_extension():
    actions=ACTIONS+[('future','Tác vụ mới','hint')]
    grouped=completion_groups(actions)
    assert len(grouped)==5
    assert [item[0] for _,items in grouped for item in items]==[a[0] for a in actions]
    assert all(len(label)<30 for _,items in grouped for _,label,_ in items)


def test_recommendation_does_not_hide_mixed_gaps_or_auto_export():
    def run(status,groups=None,plan=None,audit=None,evidence=None,timing=None):
        return completion_dashboard(status,groups,plan or {},audit or {},evidence or {},timing,ACTIONS)
    assert run(dict(stage='scan',gaps=None))['recommended_action']=='recover'
    status=dict(stage='recover',gaps=[(0,100),(200,400)],missing_ms=300)
    assert run(status,dict(edge=1,isolated=1))['recommended_action']=='recover'
    assert run(status,dict(edge=2,isolated=0))['recommended_action']=='timing'
    assert run(status,dict(edge=2,isolated=0),timing={'unchanged':2})['recommended_action']=='recover'
    status=dict(stage='verify',gaps=[],total_ms=1000)
    assert run(status,plan={'regions':[1]},timing={'unchanged':1})['recommended_action']=='deep'
    assert run(status,timing={'unchanged':1})['recommended_action']=='audit'
    assert run(status,audit={'error_count':1})['recommended_action']=='audit'


def test_distinct_gate_rejects_gain_and_silence():
    a=np.sin(np.arange(32000)*.02).astype('f')*.2
    assert not materially_distinct_view(a,a*2)
    assert not materially_distinct_view(a,np.zeros_like(a))
    assert not materially_distinct_view(np.ones(32000),a)
    assert materially_distinct_view(a,np.cos(np.arange(32000)*.04).astype('f'))


def source(path):
    # Low-frequency + speech-band signal; not a DC-only fixture.
    t=np.arange(160000)/16000
    x=.25*np.sin(2*np.pi*30*t)+.20*np.sin(2*np.pi*450*t)
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes((x*32767).astype('<i2').tobytes())
    return path


def test_raw_retry_recovers_and_reuses_without_budget(tmp_path):
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cache'
    def run(m,budget):
        with wave.open(str(p),'rb') as f:
            return recover_residual(m,f,[(1000,1500)],[],'zh',{'beam_size':3,'patience':1},mode='deep',checkpoint=cp,budget=budget)
    m=Model([[],[row(.6,1.1,'raw')]])
    out=run(m,DecodeBudget(2,10))
    assert len(m.calls)==2 and out[0].text=='raw'
    assert out.deep_report['raw_retry_calls']==out.deep_report['raw_retry_recovered']==1
    m=Model([]); again=run(m,DecodeBudget(0,0))
    assert out==again and not m.calls and again.deep_report['raw_retry_hits']==1


def test_retry_budget_and_success_protection(tmp_path):
    p=source(tmp_path/'a.wav')
    def run(m,budget):
        with wave.open(str(p),'rb') as f:
            return recover_residual(m,f,[(1000,1500),(2000,2500)],[],'zh',{'beam_size':3,'patience':1},mode='deep',budget=budget)
    m=Model([[row(.6,1.1,'keep')]])
    out=run(m,DecodeBudget(1,10))
    assert [c.text for c in out]==['keep'] and out.deep_report['raw_retry_deferred']==1
    m=Model([[row(.6,1.1,'keep')],[row(.6,1.1,'overwrite'),row(1.6,2.1,'new')]])
    out=run(m,DecodeBudget(2,10))
    assert [c.text for c in out]==['keep','new']


def test_primary_success_no_second_decode(tmp_path):
    p=source(tmp_path/'a.wav'); m=Model([[row(.6,1.1,'ok')]])
    with wave.open(str(p),'rb') as f:
        out=recover_residual(m,f,[(1000,1500)],[],'zh',{'beam_size':3,'patience':1},mode='deep')
    assert len(m.calls)==1 and out.deep_report['raw_retry_calls']==0


def test_progress_reserves_final_phase(tmp_path):
    p=source(tmp_path/'a.wav'); updates=[]
    m=Model([[],[row(.6,1.1,'ok')]])
    with wave.open(str(p),'rb') as f:
        recover_residual(m,f,[(1000,1500)],[],'zh',{'beam_size':3,'patience':1},mode='deep',progress=lambda a,b,s: updates.append((a/b,s)))
    assert [x[0] for x in updates]==sorted(x[0] for x in updates)
    assert updates[-1][0]==1 and all(x[0]<1 for x in updates[:-1])
    assert any('PCM gốc' in x[1] for x in updates)


def test_raw_empty_cache_and_cancellation(tmp_path):
    import pytest
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cache'
    def run(m):
        with wave.open(str(p),'rb') as f:
            return recover_residual(m,f,[(1000,1500)],[],'zh',{'beam_size':3,'patience':1},mode='deep',checkpoint=cp)
    class Broken(Model):
        def transcribe(self,*args,**kwargs):
            if len(self.calls):
                raise InterruptedError('stop')
            return super().transcribe(*args,**kwargs)
    with pytest.raises(InterruptedError): run(Broken([[]]))
    assert not list(cp.glob('*raw-v1.json'))
    m=Model([[]]); out=run(m)
    assert len(m.calls)==1 and not out and out.deep_report['raw_retry_calls']==1
    m=Model([]); out=run(m)
    assert not m.calls and not out and out.deep_report['raw_retry_hits']==1


def test_raw_cache_stage_participates_in_pruning(tmp_path):
    from vnvoice.asr_checkpoint import prune_cache
    old=tmp_path/('a'*64); old.mkdir()
    active=tmp_path/('b'*64); active.mkdir()
    stage=old/('gap-context-'+'c'*64+'-raw-v1.json'); stage.write_text('{}')
    unrelated=old/'user.txt'; unrelated.write_text('keep')
    assert prune_cache(tmp_path,active,max_bytes=0,max_entries=0)==1
    assert not stage.exists() and unrelated.exists()
