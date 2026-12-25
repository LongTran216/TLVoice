import numpy as np
import soundfile as sf
import pytest
from vnvoice import service, db, narration_content_cache as nc
from vnvoice.subtitle_dubbing import render_subtitle_dubbing
from vnvoice.video_tools import Cue
from vnvoice.dialogue_model import new_id

@pytest.mark.parametrize('offline,profile,same,expected',[(True,'model-a',True,1),(False,'model-a',True,2),(True,None,True,2),(True,'model-a',False,2)])
def test_checkpoint_alias(tmp_path,monkeypatch,offline,profile,same,expected):
    if offline: monkeypatch.setenv('HF_HUB_OFFLINE','1')
    else: monkeypatch.delenv('HF_HUB_OFFLINE',raising=False)
    monkeypatch.setattr(nc,'local_model_profile',lambda:profile)
    a=tmp_path/'a.wav'; b=a if same else tmp_path/'b.wav'
    a.write_bytes(b'a'); b.write_bytes(b'a')
    monkeypatch.setattr(db,'get_voice',lambda v:{'reference_path':str({'A':a,'B':b}[v])})
    calls=[]
    def synth(text,out,**kw):
        calls.append(kw['voice']); sf.write(out,np.full(4800,.2),24000)
    monkeypatch.setattr(service,'synthesize',synth)
    cues=[Cue(0,1000,'same',speaker='A'),Cue(1000,2000,'same',speaker='B')]
    ids=[new_id(),new_id()]; cache=tmp_path/'cache'
    opts=dict(voice_map={'A':'A','B':'B'},checkpoint_dir=cache,cue_ids=ids,target_duration_ms=2000,review_only=True)
    r=render_subtitle_dubbing(cues,str(tmp_path/'out.wav'),**opts)
    assert len(calls)==expected
    assert r['checkpoint_alias_reuses']==2-expected
    assert len(list(cache.glob('*.wav')))==2
    r=render_subtitle_dubbing(cues,str(tmp_path/'out.wav'),**opts)
    assert len(calls)==expected and r['base_cache_hits']==2
    opts.update(review_only=False,regenerate_rows=[1])
    render_subtitle_dubbing(cues,str(tmp_path/'out.wav'),**opts)
    assert len(calls)==expected+1 and calls[-1]=='B'
