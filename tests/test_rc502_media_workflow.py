import json
from threading import Event
import pytest
from vnvoice import smart_translation as st, subtitle_dubbing as d, service, db
from vnvoice.video_tools import Cue


def test_resume_budget_excludes_completed(monkeypatch,tmp_path):
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path))
    monkeypatch.setattr(st,'MODEL_LIMITS',{'m':{'input':12000,'output':1000}})
    monkeypatch.setattr(st,'limit',lambda _:0)
    cues=[Cue(i*1000,(i+1)*1000,'字'*300) for i in range(4)]
    calls=[]
    def generate(payload,*args):
        ids=[r['id'] for r in json.loads(payload['contents'][0]['parts'][0]['text'])['lines']]
        calls.append(ids)
        if len(calls)>2: raise RuntimeError('interrupted')
        return json.dumps([{'id':i,'text':'ok'} for i in ids])
    args=(cues,'zh','vi','key','m','film','',None,None,None)
    with pytest.raises(RuntimeError,match='interrupted'):
        st.translate(*args,generate,{'film':'film'})
    progress=[]; seen=[]
    def finish(payload,*args):
        ids=[r['id'] for r in json.loads(payload['contents'][0]['parts'][0]['text'])['lines']]
        seen.extend(ids)
        return json.dumps([{'id':i,'text':'ok'} for i in ids])
    out=st.translate(*args[:8],lambda *p: progress.append(p),None,finish,{'film':'film'})
    assert seen==[2,3] and len(out)==4 and progress[0][:2]==(2,4)


def test_unique_voice_remap_rejected(monkeypatch,tmp_path):
    a=tmp_path/'a.wav'; b=tmp_path/'b.wav'; a.write_bytes(b'a'); b.write_bytes(b'b')
    binding=[a]; calls=[]
    monkeypatch.setattr(db,'get_voice',lambda _: {'reference_path':str(binding[0])})
    def synth(*args,**kwargs):
        calls.append(1); binding[0]=b
    monkeypatch.setattr(service,'synthesize',synth)
    target=tmp_path/'out.wav'; target.write_bytes(b'old')
    with pytest.raises(RuntimeError,match='Mẫu giọng đã thay đổi'):
        d.render_subtitle_dubbing([Cue(0,1000,'unique')],str(target),voice='custom')
    assert calls==[1] and target.read_bytes()==b'old'


def test_cancel_after_synthesis_skips_filter(monkeypatch,tmp_path):
    cancel=Event()
    monkeypatch.setattr(service,'synthesize',lambda *a,**k: cancel.set())
    monkeypatch.setattr(d,'run_audio_filter',lambda *a,**k: pytest.fail('filter after cancel'))
    with pytest.raises(InterruptedError):
        d.render_subtitle_dubbing([Cue(0,1000,'unique')],str(tmp_path/'out.wav'),cancel=cancel)
