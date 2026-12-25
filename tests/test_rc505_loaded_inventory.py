import sys
import types
import pytest
import numpy as np
import soundfile as sf
from vnvoice import engine, resource_runtime as r, tts_idle, narration_content_cache as nc

@pytest.fixture
def fake(monkeypatch,tmp_path):
    state={'profile':'A','loads':0,'infer':[],'change_on_load':False}
    class SDK:
        def __init__(self,**kw):
            state['loads']+=1
            self.profile=state['profile']
            if state['change_on_load']: state['profile']='changed'
        def infer(self,text,**kw):
            state['infer'].append(self.profile)
            return np.ones(800,dtype='float32')*.1
        def save(self,audio,path): sf.write(path,audio,24000)
    monkeypatch.setitem(sys.modules,'vieneu',types.SimpleNamespace(Vieneu=SDK))
    monkeypatch.setattr(nc,'local_model_profile',lambda:state['profile'])
    monkeypatch.setattr(r,'memory_snapshot',lambda:{'available':10*2**30,'total':16*2**30})
    e=engine.VieNeuEngine()
    yield e,state,str(tmp_path/'audio.wav')
    with r.MODEL_LOCK: tts_idle.release(e)


def test_unbound_warm_model_reloaded_once(fake):
    e,s,out=fake
    e.synthesize('one',out)
    with engine.require_tts_inventory('A'):
        e.synthesize('two',out)
        e.synthesize('three',out)
    assert s['loads']==2 and s['infer']==['A','A','A']


def test_stale_loaded_model_reloaded(fake):
    e,s,out=fake
    with engine.require_tts_inventory('A'): e.synthesize('one',out)
    s['profile']='B'
    with engine.require_tts_inventory('B'): e.synthesize('two',out)
    assert s['loads']==2 and s['infer']==['A','B']


def test_inventory_changes_during_load(fake):
    e,s,out=fake
    s['change_on_load']=True
    with engine.require_tts_inventory('A'),pytest.raises(engine.TTSInventoryChanged): e.synthesize('one',out)
    assert not e.ready and not s['infer']


def test_inventory_mismatch_before_load(fake):
    e,s,out=fake
    with engine.require_tts_inventory('wrong'),pytest.raises(engine.TTSInventoryChanged): e.synthesize('one',out)
    assert s['loads']==0 and not e.ready
    e.synthesize('ordinary',out)
    assert s['loads']==1


def test_dubbing_binds_inventory(monkeypatch,tmp_path):
    from vnvoice import subtitle_dubbing as d, service
    from vnvoice.video_tools import Cue
    monkeypatch.setattr(nc,'local_model_profile',lambda:'A')
    seen=[]
    def synth(text,out,**kw):
        seen.append(engine._expected_inventory.get())
        sf.write(out,np.full(4800,.2),24000)
    monkeypatch.setattr(service,'synthesize',synth)
    d.render_subtitle_dubbing([Cue(0,1000,'one')],str(tmp_path/'out.wav'),checkpoint_dir=tmp_path/'cache')
    assert seen==['A'] and engine._expected_inventory.get() is None


def test_cache_only_does_not_load_or_bind(monkeypatch,tmp_path):
    from vnvoice import subtitle_dubbing as d, service
    from vnvoice.video_tools import Cue
    monkeypatch.setattr(nc,'local_model_profile',lambda:'A')
    calls=[]
    def synth(text,out,**kw):
        calls.append(text)
        sf.write(out,np.full(4800,.2),24000)
    monkeypatch.setattr(service,'synthesize',synth)
    args=([Cue(0,1000,'one')],str(tmp_path/'out.wav'))
    d.render_subtitle_dubbing(*args,checkpoint_dir=tmp_path/'cache')
    d.render_subtitle_dubbing(*args,checkpoint_dir=tmp_path/'cache')
    assert calls==['one']


def test_fragment_inference_bound_to_inventory(monkeypatch,tmp_path):
    from vnvoice import subtitle_dubbing as d, service
    from vnvoice.video_tools import Cue
    text='Xin chào, chúng ta đi thôi!'
    monkeypatch.setattr(nc,'local_model_profile',lambda:'A')
    seen=[]
    def synth(t,out,**kw):
        seen.append(engine._expected_inventory.get())
        sf.write(out,np.full(96000 if t==text else 24000,.2),24000)
    monkeypatch.setattr(service,'synthesize',synth)
    result=d.render_subtitle_dubbing([Cue(0,2500,text)],str(tmp_path/'out.wav'),target_duration_ms=2500,alignment_mode='safe',checkpoint_dir=tmp_path/'cache',review_only=True,verify_fit=True)
    assert result['rows'][0]['clause_recovery']=='shorter'
    assert seen==['A','A','A']
