import numpy as np
import soundfile as sf
import pytest
from vnvoice import service, narration_content_cache as nc
from vnvoice.subtitle_dubbing import render_subtitle_dubbing
from vnvoice.video_tools import Cue
from vnvoice.dialogue_model import new_id

@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setenv('HF_HUB_OFFLINE','1')
    monkeypatch.setattr(nc,'local_model_profile',lambda:'model-a')
    monkeypatch.setattr('vnvoice.db.get_voice',lambda name:None)
    calls=[]
    def fake(text,output,voice=''):
        calls.append((text,voice))
        sf.write(output,.2*np.sin(np.arange(24000)*.1),24000)
    monkeypatch.setattr(service,'synthesize',fake)
    ids=[new_id(),new_id()]
    def run(speed=1., **kw):
        report={}
        opts=dict(checkpoint_dir=tmp_path/'cache',cue_ids=ids, timing_out=report)
        opts.update(kw)
        render_subtitle_dubbing([Cue(0,2000,'one',speaker='A'),Cue(2000,4000,'two',speaker='B')],str(tmp_path/'out.wav'),speed=speed,**opts)
        return report
    return run,calls,tmp_path

def test_speed_reuse(setup):
    run,calls,root=setup
    run(); before=sf.info(root/'out.wav').frames
    assert run(1.5)['unity_speed_reuses']==2
    assert len(calls)==2
    assert sf.info(root/'out.wav').frames<before
    assert run(.8)['unity_speed_reuses']==2
    assert len(calls)==2
    assert sf.info(root/'out.wav').frames>before
    assert run(1.5)['base_cache_hits']==2

def test_forced_and_voice_change(setup):
    run,calls,_=setup
    run()
    r=run(1.2,regenerate_rows=[0])
    assert r['unity_speed_reuses']==1 and len(calls)==3
    r=run(.9,voice_map={'A':'different'})
    assert r['unity_speed_reuses']==1 and len(calls)==4

def test_requires_offline(setup,monkeypatch):
    run,calls,_=setup
    run(); monkeypatch.delenv('HF_HUB_OFFLINE')
    assert run(1.2)['unity_speed_reuses']==0 and len(calls)==4

def test_custom_unity_not_replaced(setup):
    run,calls,_=setup
    run(); run(regenerate_rows=[0])
    assert run(1.2)['unity_speed_reuses']==1 and len(calls)==4

def test_inventory_change(setup,monkeypatch):
    run,calls,_=setup
    run(); monkeypatch.setattr(nc,'local_model_profile',lambda:'model-b')
    assert run(1.2)['unity_speed_reuses']==0 and len(calls)==4

def test_invalid_unity_audio(setup):
    run,calls,root=setup
    run()
    for path in (root/'cache').glob('*.wav'):
        path.write_bytes(b'invalid')
    assert run(1.2)['unity_speed_reuses']==0 and len(calls)==4

def test_first_nonunity_seeds_raw(setup):
    run,calls,root=setup
    assert run(1.5)['unity_speed_seeds']==2
    assert len(calls)==2
    assert run()['base_cache_hits']==2
    assert run(.8)['unity_speed_reuses']==2
    assert len(calls)==2
    assert not list((root/'cache').glob('*.partial.wav'))

def test_forced_nonunity_does_not_seed(setup):
    run,calls,_=setup
    assert run(1.5,regenerate_rows=[0])['unity_speed_seeds']==1
    assert run()['base_cache_hits']==1
    assert len(calls)==3

def test_nonunity_seed_incompatible_pcm(setup,monkeypatch):
    run,calls,_=setup
    def fake(text,output,voice=''):
        calls.append(text)
        sf.write(output,.2*np.sin(np.arange(16000)*.1),16000)
    monkeypatch.setattr(service,'synthesize',fake)
    assert run(1.5)['unity_speed_seeds']==0
    assert run()['base_cache_hits']==0
    assert len(calls)==4

def test_seed_no_clobber(setup,monkeypatch):
    run,calls,root=setup
    import os
    def fail_link(*a): raise OSError('no hard links')
    monkeypatch.setattr(os,'link',fail_link)
    assert run(1.5)['unity_speed_seeds']==0
    assert run(1.5)['base_cache_hits']==2
    assert not list((root/'cache').glob('*.partial.wav'))
