from dataclasses import replace
from types import SimpleNamespace as NS
import json
import pytest
from vnvoice.ai_memory_profile import select_profile, admission_bytes, GIB
from vnvoice.story_disk_evidence import DiskEvidence
from vnvoice.story_reader_author import Fact
from vnvoice import story_scene_ai as scene
from test_rc466_scene_ai import fixture, reply
from test_rc1066_cognitive_scene import build

HELP='--batch-size --ubatch-size --cache-ram --cache-type-k --cache-type-v --flash-attn q8_0 --no-context-shift'

def test_auto_and_safe_context():
    low=select_profile(6*GIB,'auto','f16'); normal=select_profile(8*GIB,'auto','f16')
    assert (low.name,low.batch,low.microbatch,low.prompt_cache_mib)==('low',128,64,0)
    assert (normal.context,normal.kv,normal.prompt_cache_mib)==(8192,'f16',256)
    assert admission_bytes(3*GIB,low)==5*GIB and admission_bytes(6*GIB,normal)==8*GIB

def test_runtime_flags_checked():
    low=select_profile(6*GIB,'low','f16')
    assert low.flags('--batch-size')==['--batch-size','128']
    assert low.flags(HELP)==['--batch-size','128','--ubatch-size','64','--cache-ram','0','--no-context-shift']
    assert not low.flags('--batch-size-draft')

def test_q8_optin_and_invalid_config():
    profile=select_profile(6*GIB,'low','q8_0',4096)
    assert profile.context==4096 and '--cache-type-v' in profile.flags(HELP)
    with pytest.raises(ValueError):profile.flags('--cache-type-k q8_0')
    with pytest.raises(ValueError):select_profile(None,'low','q4_0')
    with pytest.raises(ValueError):select_profile(None,'low','f16',2048)

def reading(scene,facts,conflict=False):return NS(scene=scene,evidence=tuple(facts),conflict=conflict)

def test_disk_evidence_scoped_prior_and_exact(tmp_path):
    source='La Thiên nói. Mã Thống đi. La Thiên quay lại.'
    a=Fact('La Thiên','speaker',0,13,'direct'); b=Fact('Mã Thống','departed',14,25,'move'); c=Fact('La Thiên','speaker',26,len(source),'direct')
    db=DiskEvidence(tmp_path/'facts.db',source,[],{1:reading(0,[a]),2:reading(0,[a,b,c]),3:reading(1,[c])})
    assert db.count==4
    hints=db.hints(3,0,['La Thiên','Mã Thống'],before_offset=26)
    assert {x['actor'] for x in hints}=={'La Thiên','Mã Thống'}
    assert all(x['end']<=26 and x['quote']==source[x['start']:x['end']] for x in hints)
    assert not db.hints(3,1,['La Thiên'],before_offset=len(source))
    assert not db.hints(3,0,['Không liên quan'],before_offset=26)
    assert not db.hints(3,0,['La Thiên'],before_offset=26,max_chars=1)

def test_disk_conflict_and_rebuild(tmp_path):
    path=tmp_path/'facts.db';f=Fact('La Thiên','speaker',0,8,'direct')
    db=DiskEvidence(path,'La Thiên nói',[],{1:reading(0,[f],True)})
    assert db.count==0
    db=DiskEvidence(path,'La Thiên nói',[],{1:reading(0,[f])})
    assert db.count==1
    other=DiskEvidence(path,'Other source',[],{})
    assert not other.hints(3,0,['La Thiên'],before_offset=100)
    assert db.hints(3,0,['La Thiên'],before_offset=100)

def test_disk_cancel_atomic(tmp_path):
    from threading import Event
    e=Event();path=tmp_path/'facts.db';f=Fact('La Thiên','speaker',0,8,'direct')
    db=DiskEvidence(path,'La Thiên nói',[],{1:reading(0,[f])});e.set()
    with pytest.raises(InterruptedError):DiskEvidence(path,'La Thiên nói',[],{1:reading(0,[f])},e)
    assert db.hints(3,0,['La Thiên'],before_offset=100)

def test_chronological_switch_and_small_context(tmp_path):
    rows=build([('dialogue','“A.”'),('narration','***'),('dialogue','“B.”'),('dialogue','“C.”')]);rows[0].speaker='La Thiên';source=''.join(r.text for r in rows)
    first=[]
    for chronological in (False,True):
        order=[]
        out,stats=scene.scene_review(source,rows,endpoint='x',model='x',probe=False,request=lambda e,m,p,**k:(order.append(p['targets']) or {'results':[]}),chronological=chronological,evidence_path=tmp_path/'ev.db',context_limit=4096)
        first.append(order[0]);assert stats['completed_targets']==3 and ''.join(r.text for r in out)==source
    assert first==[[2,3],[0]]

def test_context_4k_never_cuts_long_target():
    rows=build([('dialogue','“'+'x'*2500+'”'),('dialogue','“Đi.”')]);source=''.join(r.text for r in rows)
    out,stats=scene.scene_review(source,rows,endpoint='x',model='x',probe=False,request=lambda *a,**k:{'results':[]},context_limit=4096)
    assert stats['skipped_targets']==1 and stats['completed_targets']==1 and out==rows

def test_preflight_rejects_before_inference(monkeypatch):
    from vnvoice import local_ai_runtime as rt
    calls=[]
    def api(path,data,**kw):
        calls.append(path)
        return {'prompt':'rendered'} if path=='/apply-template' else {'tokens':[1]*4000}
    from vnvoice import story_local_client
    monkeypatch.setattr(story_local_client,'api',api)
    monkeypatch.setattr(scene,'build_opener',lambda *a:pytest.fail('Inference must not run'))
    with pytest.raises(scene.ContextTooLarge):scene.request_scene(rt.ENDPOINT+'/v1/chat/completions','qwen',{'targets':[1]},context_limit=4096)
    assert calls==['/apply-template','/tokenize']

def test_preflight_failure_keeps_rows_and_does_not_count_call():
    source,rows=fixture()
    def refuse(*a,**k):raise scene.ContextTooLarge(4000,4096)
    out,stats=scene.scene_review(source,rows,endpoint='x',model='x',probe=False,request=refuse,context_limit=4096)
    assert out==rows and stats['failed'] and stats['calls']==0 and stats['remaining_targets']==2

def test_profile_different_cache_identity(tmp_path,monkeypatch):
    from vnvoice import local_ai_runtime as rt
    from unittest.mock import Mock
    from contextlib import contextmanager
    from vnvoice import resource_runtime
    source,rows=fixture()
    monkeypatch.setattr(rt,'prepare_checkpoint',lambda options:NS(key='fixed',check=lambda:None))
    monkeypatch.setattr(rt,'start',lambda **kw:Mock(pid=None))
    monkeypatch.setattr(rt,'stop',lambda proc:None)
    monkeypatch.setattr(scene,'request_scene',lambda *a,**k:reply())
    @contextmanager
    def scope(**kw):yield
    monkeypatch.setattr(resource_runtime,'model_scope',scope)
    for mode,expected in [('low',2),('balanced',2),('balanced',0)]:
        _,stats=rt.managed_review(source,rows,checkpoint=tmp_path/'check.db',memory_mode=mode,kv='f16',context=8192)
        assert stats['calls']==expected

def test_low_ram_guard_does_not_call_model(monkeypatch):
    from vnvoice import local_ai_runtime as rt
    from unittest.mock import Mock
    monkeypatch.setattr(rt,'available_ram',lambda:300*1024**2)
    session=rt.ManagedSession(memory_mode='low',kv='f16')
    session.started=True;session.proc=Mock(pid=None)
    fn=Mock()
    with pytest.raises(OSError,match='RAM thấp'):session.request(fn)
    assert session.metrics['memory_guard_triggered'] and not fn.called

def test_token_preflight_allows_complete_prompt(monkeypatch):
    from vnvoice import local_ai_runtime as rt
    from unittest.mock import Mock
    def api(path,data,**kw):return {'prompt':'rendered'} if path=='/apply-template' else {'tokens':[1]*500}
    from vnvoice import story_local_client
    monkeypatch.setattr(story_local_client,'api',api)
    class Response:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def read(self,*args):return json.dumps({'choices':[{'finish_reason':'stop','message':{'content':'{"results": []}'}}]}).encode()
    opener=Mock();opener.open.return_value=Response()
    monkeypatch.setattr(scene,'build_opener',lambda *a:opener)
    assert scene.request_scene(rt.ENDPOINT+'/v1/chat/completions','qwen',{'targets':[1]},context_limit=4096)=={'results':[]}
    assert opener.open.call_count==1
