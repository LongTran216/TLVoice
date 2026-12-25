"""HY-MT exact prompt scheduling and opt-in conservative local memory."""
import json
from dataclasses import replace
from threading import Event
import pytest
from vnvoice import hymt_translation as mt, smart_translation as st
from vnvoice.video_tools import Cue


@pytest.fixture
def rig(monkeypatch,tmp_path):
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path))
    state={'calls':[], 'starts':0, 'answer':'Xin chào', 'key':'model-a', 'invalid':False, 'fail':None}
    class Identity:
        def __init__(self,*args): self.key=state['key']
        def check(self):
            if state['invalid']:raise RuntimeError('model changed')
    class Session:
        def __init__(self,cancel):self.started=False
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def ensure_started(self):
            if not self.started:state['starts']+=1;self.started=True
        def request(self,fn,*args):return fn(*args)
    def api(path,body,timeout):
        state['calls'].append(body['messages'][0]['content'])
        if state['fail']==len(state['calls']):raise OSError('interrupted')
        return {'choices':[{'finish_reason':'stop','message':{'content':state['answer']}}]}
    monkeypatch.setattr(mt,'Identity',Identity)
    monkeypatch.setattr(mt,'Session',Session)
    monkeypatch.setattr(mt.runtime,'api',api)
    return state


def make_cues(texts, speaker='A'):
    return [Cue(i*1000,(i+1)*1000,t,speaker=speaker,x=100+i,y=200,karaoke=bool(i%2)) for i,t in enumerate(texts)]


def test_no_unused_context(rig,monkeypatch):
    def forbidden(*a,**kw):raise AssertionError('context not sent to HY-MT')
    monkeypatch.setattr(st,'ContextHistory',forbidden)
    monkeypatch.setattr(st,'context_rows',forbidden)
    monkeypatch.setattr(st,'trim_context',forbidden)
    src=make_cues(['你好','再见'])
    assert mt.translate_cues(src,'zh','vi')==[replace(c,text='Xin chào') for c in src]
    assert len(rig['calls'])==2


def test_long_actual_prompt_not_rejected_by_unused_context(rig):
    # 2500 CJK characters fit the actual heuristic budget, but the old
    # system/context overhead exceeds the planner's ceiling.
    src=make_cues(['你好'*1250])
    assert mt.translate_cues(src,'zh','vi')[0].text=='Xin chào'
    assert len(rig['calls'])==1


def test_actual_prompt_over_budget(rig):
    with pytest.raises(RuntimeError,match='ngân sách'):
        mt.translate_cues(make_cues(['你'*4000]),'zh','vi')
    assert not rig['calls'] and not rig['starts']


def test_exact_opt_in_preserves_metadata(rig):
    src=make_cues(['你好','你好','再见','你好'])
    result=mt.translate_cues(src,'zh','vi',reuse_completed=True)
    assert result==[replace(c,text='Xin chào') for c in src]
    assert len(rig['calls'])==2 and rig['starts']==1


def test_no_opt_in_no_reuse(rig):
    mt.translate_cues(make_cues(['你好']*3),'zh','vi')
    assert len(rig['calls'])==3


@pytest.mark.parametrize('speaker',['','Nam','Nữ','unknown','Chưa xác định'])
def test_uncertain_speaker_no_reuse(rig,speaker):
    mt.translate_cues(make_cues(['你好']*2,speaker),'zh','vi',reuse_completed=True)
    assert len(rig['calls'])==2


@pytest.mark.parametrize('change',[{'speaker':'B'},{'start_ms':14000,'end_ms':15000},{'text':'你好 '},{'text':'你好！'}])
def test_scope_and_exact_bytes(rig,change):
    src=make_cues(['你好']*2);src[1]=replace(src[1],**change)
    mt.translate_cues(src,'zh','vi',reuse_completed=True)
    assert len(rig['calls'])==2


@pytest.mark.parametrize('text,answer',[('你好','你好'),('你好','你好 Xin chào'),('温度-5','Nhiệt độ 5'),('比例5%','Tỷ lệ 5'),('现在12:30','Bây giờ 1230')])
def test_warned_result_not_reused(rig,text,answer):
    rig['answer']=answer
    mt.translate_cues(make_cues([text]*2),'zh','vi',reuse_completed=True)
    assert len(rig['calls'])==2


def test_partial_resume_reuses_previous_exact_row(rig):
    src=make_cues(['你好','再见','你好'])
    rig['fail']=2
    with pytest.raises(OSError):mt.translate_cues(src,'zh','vi',reuse_completed=True)
    rig['calls'].clear();rig['fail']=None
    assert len(mt.translate_cues(src,'zh','vi',reuse_completed=True))==3
    assert len(rig['calls'])==1 and rig['calls'][0].endswith('再见')


def test_prior_conflicting_observations_block_reuse(rig,tmp_path):
    src=make_cues(['你好']*4)
    # Seed a partial checkpoint generated without in-task reuse.
    rig['fail']=3
    def progress(done,total,msg):
        if done==1:rig['answer']='Chào bạn'
    with pytest.raises(OSError):mt.translate_cues(src,'zh','vi',progress=progress)
    rig['fail']=None;rig['calls'].clear()
    mt.translate_cues(src,'zh','vi',reuse_completed=True)
    assert len(rig['calls'])==2


def test_cancel_during_reuse_keeps_partial(rig,tmp_path):
    event=Event()
    def progress(done,total,msg):
        if done==2:event.set()
    with pytest.raises(InterruptedError):mt.translate_cues(make_cues(['你好']*3),'zh','vi',reuse_completed=True,progress=progress,cancel=event)
    assert len(rig['calls'])==1
    checkpoint=json.loads(next(tmp_path.rglob('*.json')).read_text())
    assert not checkpoint['completed'] and len(checkpoint['translations'])==2


def test_model_change_before_reuse_rejected(rig,tmp_path):
    def progress(done,total,msg):
        if done==1:rig['invalid']=True
    with pytest.raises(RuntimeError,match='model changed'):
        mt.translate_cues(make_cues(['你好']*2),'zh','vi',reuse_completed=True,progress=progress)
    assert len(rig['calls'])==1
    checkpoint=json.loads(next(tmp_path.rglob('*.json')).read_text())
    assert not checkpoint['completed'] and len(checkpoint['translations'])==1


def test_bounded_memory(rig):
    src=make_cues(['你好']+['不同'+chr(0x4e00+i) for i in range(128)]+['你好'])
    mt.translate_cues(src,'zh','vi',reuse_completed=True)
    assert len(rig['calls'])==130


def test_model_identity_separates_sessions(rig):
    src=make_cues(['你好']*3)
    for key in ('model-a','model-b'):
        rig['key']=key
        mt.translate_cues(src,'zh','vi',reuse_completed=True)
    assert len(rig['calls'])==2 and rig['starts']==2
