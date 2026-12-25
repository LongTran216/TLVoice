from test_rc534_visual_cache import inputs
from vnvoice.visual_speaker_workspace import review_visual_project
import pytest

@pytest.fixture
def workspace(tmp_path, monkeypatch):
    from contextlib import nullcontext
    from vnvoice import visual_active_speaker, visual_speech_probe, resource_runtime
    p,sig,a,v,m,r,w=inputs(tmp_path)
    calls=[]
    monkeypatch.setattr(resource_runtime,'model_scope',lambda **kw:nullcontext())
    monkeypatch.setattr(visual_active_speaker,'LightASDCPU',lambda *args:calls.append(1) or object())
    def scan(*args,**kw):
        v['bursts'][0]['start_ms'],v['bursts'][0]['end_ms']=args[2][0]
        for j,f in enumerate(v['bursts'][0]['frames']): f['actual_ms']=args[2][0][0]+j*40
        return v
    monkeypatch.setattr(visual_speech_probe,'run',scan)
    def run(): return review_visual_project(p,sig,a,m,r,w,cache_path=tmp_path/'cache')
    return a,calls,run

def test_relabel_and_renumber(workspace):
    a,calls,run=workspace
    assert run()['cache_status']=='saved'
    a['rows'][0].update(label='B',row=2,text='edited')
    a['rows'].insert(0,dict(row=1,start_ms=3000,end_ms=3500,label='C',locked=False))
    result=run()
    assert result['cache_status']=='rebound' and calls==[1]
    assert result['results'][0]['row']==2 and result['results'][0]['audio_label']=='B'
    assert result['sampling']['labels']=={'B':dict(eligible=1,selected=1,scored=1)}
    assert result['coverage']['total_cues']==2
    assert run()['cache_status']=='hit'

def test_changed_window_rescans(workspace):
    a,calls,run=workspace
    run(); a['rows'][0]['end_ms']+=200
    assert run()['cache_status']=='saved' and calls==[1,1]

def test_locked_window_not_reused(workspace):
    a,calls,run=workspace
    run(); a['rows'][0]['locked']=True
    with pytest.raises(ValueError): run()
    assert calls==[1]
