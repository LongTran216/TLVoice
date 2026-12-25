import json
from dataclasses import replace
from threading import Event
from types import SimpleNamespace
import pytest
from vnvoice import local_translation as lt
from vnvoice import subtitle_ai as ai
from vnvoice.video_tools import Cue

@pytest.fixture
def rig(monkeypatch,tmp_path):
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path))
    state=SimpleNamespace(calls=[],starts=0,stops=0,identity='artifact-A',fail_at=None,partial=False,foreign=False)
    def prepare(options):
        return SimpleNamespace(key=state.identity,check=lambda:None) if state.identity else None
    class Session:
        def __init__(self,cancel):self.started=False
        def __enter__(self):return self
        def __exit__(self,*args):state.stops+=int(self.started)
        def ensure_started(self):
            if not self.started: state.starts+=1;self.started=True
            return None if state.foreign else self
        def request(self,fn,*args):return fn(*args)
    def api(path,body,timeout):
        assert path=='/v1/chat/completions' and body['model']==lt.runtime.ALIAS
        assert body['max_tokens']==2500 and not body['chat_template_kwargs']['enable_thinking']
        content=json.loads(body['messages'][1]['content']);state.calls.append(content)
        if state.fail_at==len(state.calls):raise OSError('test interruption')
        ids=[r['id'] for r in content['lines']]
        if state.partial and len(ids)>1:ids=ids[:1]
        return {'choices':[{'message':{'content':json.dumps({'translations':[{'id':i,'text':f'Bản dịch {i}'} for i in ids]})}}]}
    monkeypatch.setattr(lt.runtime,'prepare_checkpoint',prepare)
    monkeypatch.setattr(lt.runtime,'ManagedSession',Session)
    monkeypatch.setattr(lt.runtime,'api',api)
    monkeypatch.setattr(ai,'_gemini_generate',lambda *a,**k:pytest.fail('Network fallback'))
    return state

def cues(n=25):return [Cue(i*1000,(i+1)*1000,f'你好{i}',speaker='A',x=.2,y=.8,karaoke=True) for i in range(n)]

def test_context_metadata_and_bound(rig):
    source=cues();out=lt.local_translate_cues(source,'zh','vi','dubbing')
    assert out==[replace(c,text=f'Bản dịch {i}') for i,c in enumerate(source)]
    assert all(0<len(c['lines'])<=12 for c in rig.calls)
    assert rig.calls[1]['context_before'][-1]['translation'].startswith('Bản dịch')
    assert all(r['soft_syllable_budget']==4 for c in rig.calls for r in c['lines'])
    assert rig.starts==rig.stops==1

def test_completed_reuse_and_identity(rig,tmp_path):
    source=cues(2)
    for _ in range(2):lt.local_translate_cues(source,'zh','vi',reuse_completed=True)
    assert len(rig.calls)==1 and rig.starts==1
    assert list(tmp_path.rglob('local_translation_checkpoints/*.json'))
    rig.identity='artifact-B';lt.local_translate_cues(source,'zh','vi',reuse_completed=True)
    assert len(rig.calls)==2
    lt.local_translate_cues(source,'zh','vi',custom_prompt='new',reuse_completed=True)
    assert len(rig.calls)==3

def test_resume_only_missing(rig):
    source=cues();rig.fail_at=2
    with pytest.raises(OSError):lt.local_translate_cues(source,'zh','vi')
    first={r['id'] for r in rig.calls[0]['lines']};rig.calls.clear();rig.fail_at=None
    result=lt.local_translate_cues(source,'zh','vi')
    assert len(result)==len(source)
    assert all(r['id'] not in first for c in rig.calls for r in c['lines'])

def test_unverified_service_never_cache(rig,tmp_path):
    rig.identity=None;rig.foreign=True
    for _ in range(2):lt.local_translate_cues(cues(1),'zh','vi',reuse_completed=True)
    assert len(rig.calls)==2 and not list(tmp_path.rglob('*.json'))

def test_service_race_rejected(rig,tmp_path):
    rig.foreign=True
    with pytest.raises(RuntimeError,match='chưa xác minh'):lt.local_translate_cues(cues(1),'zh','vi')
    assert not rig.calls and not list(tmp_path.rglob('*.json'))

def test_partial_repair(rig):
    rig.partial=True
    assert len(lt.local_translate_cues(cues(4),'zh','vi'))==4
    assert [len(c['lines']) for c in rig.calls]==[4,3,2,1]

def test_cancel_before_start(rig):
    cancel=Event();cancel.set()
    with pytest.raises(InterruptedError):lt.local_translate_cues(cues(1),'zh','vi',cancel=cancel)
    assert not rig.calls and rig.starts==0

def test_oversized_single_cue_fails_before_call(rig):
    with pytest.raises(RuntimeError,match='vượt ngân sách'):lt.local_translate_cues([Cue(0,1000,'你'*4000)],'zh','vi')
    assert not rig.calls

def test_duplicate_ids_not_accepted(rig,monkeypatch):
    monkeypatch.setattr(lt,'request_translation',lambda p:'[{"id":0,"text":"a"},{"id":0,"text":"b"}]')
    with pytest.raises(RuntimeError,match='thiếu ID'):lt.local_translate_cues(cues(1),'zh','vi')

def test_gui_wiring():
    from pathlib import Path
    s=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    assert 'translation.addWidget(self.video_translate_mode)' in s
    assert 'if not local and not self._effective_gemini_key()' in s
    assert 'self.enqueue(local_translate_cues, cues, source, target,' in s
    assert 'if fn in (gemini_translate_cues, local_translate_cues):' in s
