import json
from dataclasses import replace
from threading import Event
from types import SimpleNamespace
import pytest
from vnvoice import hymt_translation as mt
from vnvoice.video_tools import Cue

@pytest.fixture
def rig(monkeypatch,tmp_path):
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path))
    state=SimpleNamespace(calls=[],starts=0,stops=0,key='mt-a',fail_at=None,finish='stop',mutated=False)
    class Identity:
        def __init__(self,*args): self.key=state.key
        def check(self):
            if state.mutated: raise RuntimeError('changed')
    class Session:
        def __init__(self,cancel):self.started=False
        def __enter__(self):return self
        def __exit__(self,*args):state.stops+=int(self.started)
        def ensure_started(self):
            if not self.started:state.starts+=1;self.started=True
            return self
        def request(self,fn,*args):return fn(*args)
    def api(path,body,timeout):
        assert path=='/v1/chat/completions' and body['model']==mt.ALIAS
        assert len(body['messages'])==1 and 'response_format' not in body
        state.calls.append(body['messages'][0]['content'])
        if state.fail_at==len(state.calls):raise OSError('interrupted')
        return {'choices':[{'finish_reason':state.finish,'message':{'content':'Bản dịch '+str(len(state.calls))}}]}
    monkeypatch.setattr(mt,'Identity',Identity)
    monkeypatch.setattr(mt,'Session',Session)
    monkeypatch.setattr(mt.runtime,'api',api)
    return state

def cues(n=3):return [Cue(i*1000,(i+1)*1000,f'你好{i}',speaker='A',x=300,y=800,karaoke=True) for i in range(n)]

def test_single_cue_plain_prompt_and_metadata(rig):
    src=cues();out=mt.translate_cues(src,'zh','vi')
    assert out==[replace(c,text=f'Bản dịch {i+1}') for i,c in enumerate(src)]
    assert len(rig.calls)==3 and rig.starts==rig.stops==1
    assert all('越南语' in p and p.endswith(c.text) for p,c in zip(rig.calls,src))
    assert '你好1' not in rig.calls[0]

def test_english_prompt():assert 'Vietnamese' in mt.make_prompt('en','vi','Hello')

@pytest.mark.parametrize('src,dst',[('auto','vi'),('zh','xx'),('vi','vi'),('xx','vi')])
def test_invalid_language_before_runtime(rig,src,dst):
    with pytest.raises(ValueError):mt.translate_cues(cues(),src,dst)
    assert not rig.calls and not rig.starts

def test_checkpoint_resume(rig):
    rig.fail_at=2
    with pytest.raises(OSError):mt.translate_cues(cues(),'zh','vi')
    rig.calls.clear();rig.fail_at=None
    result=mt.translate_cues(cues(),'zh','vi')
    assert len(result)==3 and len(rig.calls)==2 and rig.calls[0].endswith('你好1')

def test_complete_reuse_model_identity(rig):
    for _ in range(2):mt.translate_cues(cues(),'zh','vi',reuse_completed=True)
    assert len(rig.calls)==3 and rig.starts==1
    rig.key='mt-b';mt.translate_cues(cues(),'zh','vi',reuse_completed=True)
    assert len(rig.calls)==6 and rig.starts==2

@pytest.mark.parametrize('finish',['length','content_filter',None])
def test_invalid_completion(rig,finish,tmp_path):
    rig.finish=finish
    with pytest.raises(RuntimeError):mt.translate_cues(cues(),'zh','vi')
    assert len(rig.calls)==1 and not list(tmp_path.rglob('*.json'))

def test_cancel(rig):
    event=Event();event.set()
    with pytest.raises(InterruptedError):mt.translate_cues(cues(),'zh','vi',cancel=event)
    assert not rig.calls

def test_source_snapshot(rig):
    src=cues()
    def progress(*args):src[1].text='changed'
    mt.translate_cues(src,'zh','vi',progress=progress)
    assert rig.calls[1].endswith('你好1')

def test_changed_model_rejected(rig):
    def progress(done,*args):
        if done==1:rig.mutated=True
    with pytest.raises(RuntimeError,match='changed'):mt.translate_cues(cues(),'zh','vi',progress=progress)
    assert len(rig.calls)==1

def test_no_foreign_service(monkeypatch):
    monkeypatch.setattr(mt.runtime,'start',lambda **kw:None)
    with pytest.raises(RuntimeError):mt.Session()._start()

def test_distinct_identity_files(tmp_path):
    assert mt.model_path(tmp_path)!=mt.runtime.model_path(tmp_path)
    obj=mt.Identity.__new__(mt.Identity);obj.root=tmp_path
    assert obj.artifacts()[0]==mt.model_path(tmp_path)

def test_gui_wiring():
    from pathlib import Path
    s=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    assert "'HY-MT · Offline CPU (thử nghiệm)', 'hymt'" in s
    assert 'self.enqueue(hymt_translate_cues, cues, source, target,' in s
    assert 'if fn is hymt_translate_cues:' in s

def test_pinned_install_without_qwen(monkeypatch,tmp_path):
    from unittest.mock import Mock
    monkeypatch.setattr(mt.runtime,'install_runtime',Mock())
    monkeypatch.setattr(mt.runtime,'download',Mock())
    # Avoid globally changing os.name (would change pathlib behavior).
    import os
    if os.name!='nt':
        with pytest.raises(RuntimeError,match='Windows'):mt.install(tmp_path)
        mt.runtime.download.assert_not_called()
    assert '/resolve/0d49e6cb9e01f6c0896186fc3c6f261cac94f9dd/' in mt.MODEL_URL
    assert len(mt.MODEL_SHA)==64

def test_actual_model_identity_rejects_wrong_weights(tmp_path):
    for p in (mt.model_path(tmp_path),mt.runtime.executable(tmp_path)):
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'not the official model')
    with pytest.raises(ValueError,match='SHA-256 HY-MT'):mt.Identity(tmp_path)
