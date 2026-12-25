import json
from dataclasses import replace
import pytest
from vnvoice import smart_translation as st, subtitle_ai as ai
from vnvoice.contextual_translation import speech_hint, duration_warning, context_rows
from vnvoice.translation_quality import audit_translation
from vnvoice.video_tools import Cue

@pytest.fixture(autouse=True)
def isolate(monkeypatch,tmp_path):
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path))
    monkeypatch.setattr(st,'MODEL_LIMITS',{})
    monkeypatch.setattr(st,'limit',lambda _:0)

def test_advisory_budget_and_warning():
    c=Cue(0,600,'你好',speaker='A')
    assert speech_hint(c,'vi-VN')=={'soft_syllable_budget':2}
    assert speech_hint(c,'en')=={}
    text='Tôi muốn đi đến nơi đó ngay bây giờ'
    assert duration_warning(c,text,'vi')
    assert not audit_translation([c],[replace(c,text=text)],'zh','vi')
    assert audit_translation([c],[replace(c,text=text)],'zh','vi',duration_aware=True)[0]['row']==0

def test_linked_context_and_dubbing_prompt(monkeypatch):
    cues=[Cue(i*1000,(i+1)*1000,'你好'+str(i),speaker='A' if i%2==0 else 'B') for i in range(12)]
    calls=[]
    def fake(payload,*args,**kwargs):
        content=json.loads(payload['contents'][0]['parts'][0]['text']); calls.append(content)
        assert 'giữ nghĩa' in payload['systemInstruction']['parts'][0]['text']
        return json.dumps([{'id':r['id'],'text':'Xin chào '+str(r['id'])} for r in content['lines']])
    monkeypatch.setattr(ai,'_gemini_generate',fake)
    result=ai.gemini_translate_cues(cues,'zh','vi','key',preset='dubbing',batch_size=4)
    assert len(calls)==3
    assert calls[1]['context_before'][-1]=={'id':3,'speaker':'B','source':'你好3','translation':'Xin chào 3'}
    assert calls[2]['speaker_examples'] and all(r['id']<4 for r in calls[2]['speaker_examples'])
    assert all(r['soft_syllable_budget']==4 for call in calls for r in call['lines'])
    assert result==[replace(c,text='Xin chào '+str(i)) for i,c in enumerate(cues)]

def test_completed_cache_opt_in_and_invalidation(monkeypatch,tmp_path):
    cues=[Cue(0,1000,'你好',speaker='A')]; calls=[]
    def fake(*a,**k):
        calls.append(1); return '[{"id":0,"text":"Xin chào"}]'
    monkeypatch.setattr(ai,'_gemini_generate',fake)
    for _ in range(2): ai.gemini_translate_cues(cues,'zh','vi','key',reuse_completed=True)
    assert len(calls)==1
    assert 'key' not in next(tmp_path.rglob('*.json')).read_text()
    ai.gemini_translate_cues(cues,'zh','vi','key',custom_prompt='new',reuse_completed=True)
    assert len(calls)==2
    ai.gemini_translate_cues(cues,'zh','vi','key',reuse_completed=False)
    assert len(calls)==3

def test_completed_cache_expiry(monkeypatch,tmp_path):
    import os,time
    c=[Cue(0,1000,'你好')]; calls=[]
    def fake(*a,**k):
        calls.append(1);return '[{"id":0,"text":"Xin chào"}]'
    monkeypatch.setattr(ai,'_gemini_generate',fake)
    ai.gemini_translate_cues(c,'zh','vi','key',reuse_completed=True)
    path=next(tmp_path.rglob('*.json')); old=time.time()-8*86400;os.utime(path,(old,old))
    ai.gemini_translate_cues(c,'zh','vi','key',reuse_completed=True)
    assert len(calls)==2

def test_web_export_budget_only_dubbing():
    c=[Cue(0,1000,'你好')]
    assert st.export_bundle(c,'zh','vi','film','')['lines'][0].get('soft_syllable_budget') is None
    assert st.export_bundle(c,'zh','vi','film','',dubbing=True)['lines'][0]['soft_syllable_budget']==4

def test_context_budget_no_unrequested_lines():
    c=[Cue(i*1000,(i+1)*1000,'x'*1000,speaker='A') for i in range(10)]
    rows=context_rows(c,[8],{i:'y'*1000 for i in range(8)})
    assert all(len(r['source'])<=300 and len(r.get('translation',''))<=300 and r['id']!=8 for group in rows.values() for r in group)
