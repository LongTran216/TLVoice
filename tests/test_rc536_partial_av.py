from contextlib import nullcontext
from copy import deepcopy
import pytest
from test_rc534_visual_cache import inputs
from test_rc528_av_fusion import fixture
from vnvoice.visual_speaker_workspace import review_visual_project, reusable_windows

@pytest.fixture
def workspace(tmp_path, monkeypatch):
    from vnvoice import visual_active_speaker, visual_speech_probe, resource_runtime
    p,sig,a,v,m,r,w=inputs(tmp_path)
    calls=[]; loads=[]; mode={}
    monkeypatch.setattr(resource_runtime,'model_scope',lambda **kw:nullcontext())
    monkeypatch.setattr(visual_active_speaker,'LightASDCPU',lambda *args:loads.append(1) or object())
    def scan(*args,**kw):
        calls.append((list(args[2]),kw['asd_limit']))
        result=deepcopy(v); result['bursts']=[]; remaining=kw['asd_limit']
        for lo,hi in args[2]:
            kind=mode.get(lo,'scores')
            _, sample=fixture(()) if kind=='none' else fixture()
            b=sample['bursts'][0]; b.update(start_ms=lo,end_ms=hi)
            for i,f in enumerate(b['frames']): f['actual_ms']=lo+i*40
            cost=0 if kind=='none' else 2
            if kind=='deferred' or cost>remaining:
                b['asd']=dict(status='budget_deferred',calls=0,tracks=[])
            else:
                b['asd']['calls']=cost
                if kind=='none': b['asd']['status']='insufficient_evidence'
                remaining-=cost
            result['bursts'].append(b)
        return result
    monkeypatch.setattr(visual_speech_probe,'run',scan)
    def set_rows(starts):
        a['rows']=[dict(row=i+1,start_ms=lo,end_ms=lo+1600,label=f'R{i}',locked=False) for i,lo in enumerate(starts)]
    def run(): return review_visual_project(p,sig,a,m,r,w,cache_path=tmp_path/'cache')
    return set_rows,run,calls,loads,mode,w,a


def test_partial_reuse_and_budget(workspace):
    rows,run,calls,loads,mode,w,a=workspace
    rows([0,2000]); run(); rows([2000,4000]); result=run()
    assert calls==[([(0,1600),(2000,3600)],24), ([(4000,5600)],22)]
    assert result['execution']==dict(reused_windows=1,new_windows=1,new_asd_calls=2)
    assert result['sampling']['asd_calls']==4
    assert result['results'][0]['row']==1 and result['results'][0]['audio_label']=='R0'
    assert run()['execution']==dict(reused_windows=2,new_windows=0,new_asd_calls=0)


def test_subset_skips_model(workspace):
    rows,run,calls,loads,mode,w,a=workspace
    rows([0,2000,4000]); run(); rows([2000]); result=run()
    assert len(calls)==len(loads)==1 and result['execution']['new_windows']==0
    assert result['sampling']['asd_calls']==2


def test_no_face_reuse_and_deferred_retry(workspace):
    rows,run,calls,loads,mode,w,a=workspace
    mode.update({0:'none',2000:'deferred'}); rows([0,2000]); run()
    mode[2000]='scores'; rows([0,2000,4000]); result=run()
    assert calls[-1]==([(2000,3600),(4000,5600)],24)
    assert result['results'][0]['status']=='no_visible_face_audio_retained'
    assert result['execution']['reused_windows']==1


def test_full_cached_budget_falls_back(workspace):
    rows,run,calls,loads,mode,w,a=workspace
    starts=list(range(0,24000,2000)); rows(starts); run()
    rows(starts+[24000]); result=run()
    assert len(calls[-1][0])==13 and calls[-1][1]==24
    assert result['execution']['reused_windows']==0
    assert result['sampling']['asd_calls']==24


def test_model_change_prevents_partial_reuse(workspace):
    rows,run,calls,loads,mode,w,a=workspace
    rows([0,2000]); run(); w.write_bytes(b'new weights'); rows([2000,4000]); result=run()
    assert result['execution']['reused_windows']==0
    assert len(calls[-1][0])==2


def test_malformed_cost_rejected(workspace):
    rows,run,calls,loads,mode,w,a=workspace
    rows([0,2000]); result=run(); result['window_costs'][0]['calls']=-1
    assert reusable_windows(a,[(0,1600)],result)==({}, {})
