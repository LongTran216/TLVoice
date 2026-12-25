import hashlib
import json
import numpy as np
import soundfile as sf
import pytest
from vnvoice import subtitle_dubbing as d, smart_translation as st, service, narration_content_cache as nc
from vnvoice.video_tools import Cue
from vnvoice.contextual_translation import context_rows


def test_sparse_completed_context():
    cues=[Cue(i*1000,(i+1)*1000,str(i),speaker='A') for i in range(24)]
    ids=list(range(0,24,2)); done={i:f'vi{i}' for i in range(1,24,2)}
    rows=context_rows(cues,ids,done)['context_between']
    assert len(rows)==8 and all(r['id'] not in ids and r['translation']==done[r['id']] for r in rows)


def test_partial_retry_keeps_internal_translations(monkeypatch,tmp_path):
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path)); monkeypatch.setattr(st,'limit',lambda _:0)
    calls=[]
    def gen(payload,*args):
        data=json.loads(payload['contents'][0]['parts'][0]['text']); calls.append(data)
        ids=[r['id'] for r in data['lines']]
        if len(calls)==1: ids=[1,3]
        return json.dumps([{'id':i,'text':f'vi{i}'} for i in ids])
    cues=[Cue(i*1000,(i+1)*1000,str(i)) for i in range(5)]
    out=st.translate(cues,'zh','vi','key','m','film','',5,None,None,gen,{'film':'film'})
    assert [r['id'] for r in calls[1]['lines']]==[0,2,4]
    assert [r['id'] for r in calls[1]['context_between']]==[1,3]
    assert [c.text for c in out]==[f'vi{i}' for i in range(5)]


def test_inventory_separates_cache(monkeypatch,tmp_path):
    profile=['a']; monkeypatch.setattr(nc,'local_model_profile',lambda:profile[0]); calls=[]
    def synth(text,output,**kw):
        calls.append(profile[0]); sf.write(output,np.full(4800,.2),24000)
    monkeypatch.setattr(service,'synthesize',synth)
    cache=tmp_path/'cache'; out=tmp_path/'out.wav'; cue=[Cue(0,1000,'one')]
    for _ in range(2): d.render_subtitle_dubbing(cue,str(out),checkpoint_dir=cache)
    profile[0]='b'; d.render_subtitle_dubbing(cue,str(out),checkpoint_dir=cache)
    assert calls==['a','b']


def test_inventory_change_before_checkpoint(monkeypatch,tmp_path):
    profile=['a']; monkeypatch.setattr(nc,'local_model_profile',lambda:profile[0])
    def synth(text,output,**kw):
        sf.write(output,np.full(4800,.2),24000); profile[0]='b'
    monkeypatch.setattr(service,'synthesize',synth)
    cache=tmp_path/'cache'; out=tmp_path/'out.wav'; out.write_bytes(b'old')
    with pytest.raises(RuntimeError,match='Danh tính model TTS'):
        d.render_subtitle_dubbing([Cue(0,1000,'one')],str(out),checkpoint_dir=cache)
    assert out.read_bytes()==b'old' and not list(cache.glob('*.wav'))
