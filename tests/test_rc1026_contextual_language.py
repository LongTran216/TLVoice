import json
from threading import Event
from types import SimpleNamespace
import pytest
from vnvoice import smart_translation as st, local_translation as lt
from vnvoice.contextual_translation import context_rows, speaker_id
from vnvoice.video_tools import Cue

@pytest.mark.parametrize('raw', [
    '{"translations":[{"id":0,"text":"Một"},{"id":1,"text":"chưa',
    '{ "lines" : [{"id":0,"text":"Một"},',
])
def test_wrapped_prefix(raw):
    assert st.parse_rows(raw,{0,1},partial=True)=={0:'Một'}
    assert st.parse_rows(raw,{0,1})=={}

@pytest.mark.parametrize('raw', ['{"other":[{"id":0,"text":"Một"},', 'note {"translations":[{"id":0,"text":"Một"},', '{"translations":[{"id":0,"text":"a"},{"id":0,"text":"b"},'])
def test_reject_ambiguous_prefix(raw):
    assert st.parse_rows(raw,{0},partial=True)=={}

def test_local_truncation_recovers_only_missing(monkeypatch,tmp_path):
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path)); calls=[]; prompts=[]
    monkeypatch.setattr(lt.runtime,'prepare_checkpoint',lambda opts:None)
    class Session:
        def __init__(self,cancel):pass
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def ensure_started(self):return self
        def request(self,fn,*args):return fn(*args)
    monkeypatch.setattr(lt.runtime,'ManagedSession',Session)
    def api(path,body,timeout):
        ids=[r['id'] for r in json.loads(body['messages'][1]['content'])['lines']];calls.append(ids)
        prompts.append(body['messages'][0]['content'])
        text='{"translations":[{"id":0,"text":"Một"},{"id":1,"text":"ha' if len(calls)==1 else json.dumps({'translations':[{'id':i,'text':'Hai'} for i in ids]})
        return {'choices':[{'finish_reason':'length' if len(calls)==1 else 'stop','message':{'content':text}}]}
    monkeypatch.setattr(lt.runtime,'api',api)
    source=[Cue(0,1000,'一'),Cue(1000,2000,'二')]
    out=lt.local_translate_cues(source,'zh','vi')
    assert calls==[[0,1],[1]] and [c.text for c in out]==['Một','Hai']
    assert all('Trả JSON array object' not in p for p in prompts)
    assert [(c.start_ms,c.end_ms) for c in out]==[(c.start_ms,c.end_ms) for c in source]

def test_local_abnormal_stop(monkeypatch):
    monkeypatch.setattr(lt.runtime,'api',lambda *a,**k:{'choices':[{'finish_reason':'content_filter','message':{'content':'[]'}}]})
    with pytest.raises(RuntimeError,match='kết thúc'):
        lt.request_translation({'systemInstruction':{'parts':[{'text':'s'}]},'contents':[{'parts':[{'text':'c'}]}]})

def test_mixed_scene_exact_example_is_terminology_only():
    c=[Cue(i*1000,i*1000+900,'Lặp' if i in (0,6,7) else 'Khác',speaker='A') for i in range(8)]
    c[7].start_ms=30000;c[7].end_ms=30900
    examples=context_rows(c,[6,7],{i:'X' for i in range(6)})['speaker_examples']
    assert examples and all(r.get('prior_block') for r in examples)

def test_blank_speaker_not_identity():
    assert speaker_id(Cue(0,1000,'A',speaker='   '))==''

def test_cancel_from_final_progress(monkeypatch,tmp_path):
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path)); event=Event();n=0
    def progress(done,total,msg):
        nonlocal n
        if done==total:
            n+=1
            if n==2:event.set()
    with pytest.raises(InterruptedError):
        st.translate([Cue(0,1000,'一')],'zh','vi','key','model','film','',1,progress,event,lambda *a:'[{"id":0,"text":"Một"}]',{'film':'Dịch'},reuse_completed=True)
    saved=json.loads(next(tmp_path.rglob('*.json')).read_text());assert saved['completed'] is False

def test_atomic_checkpoint_retry(monkeypatch,tmp_path):
    from vnvoice import atomic_storage
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path)); original=atomic_storage.os.replace; calls=[]
    def replace(a,b):
        calls.append(1)
        if len(calls)==1:
            error=PermissionError('locked');error.winerror=32;raise error
        return original(a,b)
    monkeypatch.setattr(atomic_storage.os,'replace',replace)
    out=st.translate([Cue(0,1000,'一')],'zh','vi','key','model','film','',1,None,None,lambda *a:'[{"id":0,"text":"Một"}]',{'film':'Dịch'},reuse_completed=True)
    assert out[0].text=='Một' and len(calls)==3

def test_truncated_response_rechecks_model_before_checkpoint(monkeypatch,tmp_path):
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path)); checks=[]
    def check():
        checks.append(1)
        if len(checks)==3:raise RuntimeError('model changed')
    monkeypatch.setattr(lt.runtime,'prepare_checkpoint',lambda opts:SimpleNamespace(key='model-a',check=check))
    class Session:
        def __init__(self,cancel):pass
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def ensure_started(self):return self
        def request(self,fn,*args):return fn(*args)
    monkeypatch.setattr(lt.runtime,'ManagedSession',Session)
    monkeypatch.setattr(lt.runtime,'api',lambda *a,**k:{'choices':[{'finish_reason':'length','message':{'content':'{"translations":[{"id":0,"text":"Một"},'}}]})
    with pytest.raises(RuntimeError,match='model changed'):
        lt.local_translate_cues([Cue(0,1000,'一'),Cue(1000,2000,'二')],'zh','vi')
    assert not list(tmp_path.rglob('*.json'))

@pytest.mark.parametrize('source,target,expected', [('价格12.34','Giá 12 34',True),('价格12.34','Giá 12,34',False),('价格1.234.567','Giá 1,234,567',False),('价格1.234.567','Giá 1,234 567',True)])
def test_numeric_separator_advisory(source,target,expected):
    from vnvoice.translation_quality import audit_translation
    from dataclasses import replace
    cue=Cue(0,1000,source)
    warnings=[w for x in audit_translation([cue],[replace(cue,text=target)],'zh','vi') for w in x['warnings']]
    assert any('Dấu số' in w for w in warnings)==expected

def test_word_boundary_consistency():
    from vnvoice.translation_quality import audit_translation
    source=[Cue(0,1000,'你好',speaker='A'),Cue(1200,2200,'你好',speaker='A')]
    from dataclasses import replace
    out=[replace(source[0],text='không ăn'),replace(source[1],text='khôngăn')]
    assert any('Cùng câu nguồn' in w for x in audit_translation(source,out,'zh','vi') for w in x['warnings'])
