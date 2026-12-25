import pytest
from dataclasses import replace
from threading import Event
from vnvoice.character_director import Segment,parse_story
from vnvoice.story_unified import CharacterIndex, UNKNOWN
from vnvoice.story_reader_author import collect, resolve, rejection, audit, require_confirmed

NAMES={'an nhiên':'An Nhiên','bạch vân':'Bạch Vân','trần phong':'Trần Phong'}

def make(*items):
    rows=[];p=0
    for kind,text in items:
        rows.append(Segment(p,p+len(text),text,kind,UNKNOWN if kind=='dialogue' else 'Người kể chuyện','unknown' if kind=='dialogue' else 'rule','pending' if kind=='dialogue' else 'confirmed',kind));p+=len(text)
    return rows

def idx(rows):return CharacterIndex(rows,NAMES,include_anchors=False)

def test_roles_and_presence_separate():
    r=make(('narration','Trần Phong đã rời đi. An Nhiên đang ở đây. Bạch Vân đang ở trong phòng. An Nhiên nói với Bạch Vân về Trần Phong: '),('dialogue','“Trần Phong rất giỏi.”'))
    f=collect(r,idx(r))[1]
    assert f.speaker_candidates==('An Nhiên',) and f.addressee_candidates==('Bạch Vân',) and f.explicit_topics==('Trần Phong',)
    assert f.named_in_utterance==('Trần Phong',) and f.departed==('Trần Phong',) and set(f.action_evidence)=={'An Nhiên','Bạch Vân'}
    assert rejection(f,'Trần Phong') and rejection(f,'Bạch Vân') and not rejection(f,'An Nhiên')
    assert resolve(r,idx(r))=={1:'An Nhiên'}
    assert r[1].review=='suggested'
    for e in f.evidence:assert 0<=e.start<e.end<=len(''.join(x.text for x in r))

def test_mention_not_presence():
    r=make(('narration','An Nhiên nói: '),('dialogue','“Bạch Vân đang ở đây.”'))
    f=collect(r,idx(r))[1];assert f.named_in_utterance==('Bạch Vân',) and not f.action_evidence
    assert rejection(f,'Bạch Vân')

def test_quoted_presence_never_updates():
    r=make(('narration','An Nhiên nói: '),('dialogue','“Trần Phong đã rời đi.”'),('narration',' Bạch Vân hỏi: '),('dialogue','“Thật sao?”'))
    assert not collect(r,idx(r))[3].departed

def test_scene_reset():
    r=make(('narration','Trần Phong đã rời đi.\nChương 2\n'),('dialogue','“Ai vậy?”'))
    assert not collect(r,idx(r))[1].departed

def test_return():
    r=make(('narration','Trần Phong đã rời đi. Trần Phong đã quay lại. '),('dialogue','“Ai vậy?”'))
    f=collect(r,idx(r))[1];assert not f.departed and f.action_evidence==('Trần Phong',)

def test_hypothesis_is_not_presence():
    r=make(('narration','Nếu Trần Phong đang ở đây. An Nhiên nhớ lại Bạch Vân. '),('dialogue','“Ai vậy?”'))
    f=collect(r,idx(r))[1];assert not f.action_evidence and not f.departed

def test_departed_candidate_guard():
    r=make(('narration','Trần Phong đã rời đi. '),('dialogue','“Ai vậy?”'))
    f=collect(r,idx(r))[1];assert rejection(f,'Trần Phong')=='departure_without_new_speech_evidence';assert not rejection(f,'Bạch Vân')

def test_direct_speech_after_departure_can_be_remote():
    r=make(('narration','Trần Phong đã rời đi. Trần Phong nói: '),('dialogue','“Ai vậy?”'))
    f=collect(r,idx(r))[1];assert not rejection(f,'Trần Phong') and not resolve(r,idx(r))

def test_conflict():
    r=make(('narration','An Nhiên nói: '),('dialogue','“Đi thôi.”'),('narration',' Bạch Vân nói.'))
    assert collect(r,idx(r))[1].conflict;assert not resolve(r,idx(r))

def test_author_chain():
    r=make(('narration','Chợt, An Nhiên gật đầu, cười làm lành nói: '),('dialogue','“Đi thôi.”'))
    assert resolve(r,idx(r))=={1:'An Nhiên'}

@pytest.mark.parametrize('lead',['An Nhiên định nói: ','An Nhiên không nói: ','Nếu An Nhiên nói: ','An Nhiên muốn nói: '])
def test_unreal_tag(lead):
    r=make(('narration',lead),('dialogue','“Đi thôi.”'));assert not resolve(r,idx(r))

def test_lock_and_audit():
    r=make(('narration','An Nhiên nói: '),('dialogue','“Đi thôi.”'));r[1].speaker='Bạch Vân';r[1].review='confirmed';r[1].method='manual'
    assert not resolve(r,idx(r)) and r[1].speaker=='Bạch Vân'
    a=audit(r,idx(r));assert a[0]['warning']=='different_explicit_speaker' and a[0]['verification']=='confirmed_by_user'

def test_final_export_confirmation():
    r=make(('narration','An Nhiên nói: '),('dialogue','“Đi thôi.”'));src=''.join(x.text for x in r)
    with pytest.raises(ValueError,match='1 câu chưa rõ vai'):require_confirmed(src,r)
    resolve(r,idx(r))
    with pytest.raises(ValueError,match='1 câu chưa xác nhận'):require_confirmed(src,r)
    r[1].review='confirmed';require_confirmed(src,r)
    with pytest.raises(ValueError):require_confirmed(src+'!',r)

def test_cancellation():
    e=Event();e.set();r=make(('narration','An Nhiên nói: '),('dialogue','“Đi thôi.”'))
    with pytest.raises(InterruptedError):collect(r,idx(r),e)

def test_ai_reject_departed_even_when_both_passes_agree():
    from vnvoice.story_scene_ai import scene_review
    r=make(('narration','Trần Phong đã rời đi. An Nhiên nhìn Bạch Vân.\n'),('dialogue','“Đi thôi.”'),('narration','\nAn Nhiên gật đầu.'))
    r[1].speaker='An Nhiên';r[1].review='suggested';r[1].method='context-continuation'
    # One occurrence of the departed name in a literal citation is not speech evidence.
    def req(*a,**k):return {'results':[{'id':1,'speaker':'Trần Phong','evidence':[{'id':0,'quote':'Trần Phong đã rời đi.'},{'id':2,'quote':'An Nhiên gật đầu.'}]}]}
    # Force independent identity discovery in this short fixture with a second source occurrence.
    r[0].text='Trần Phong nhíu mày. '+r[0].text
    p=0
    for x in r:x.start=p;x.end=p+len(x.text);p=x.end
    out,stats=scene_review(''.join(x.text for x in r),r,endpoint='x',model='x',probe=False,request=req)
    assert stats['accepted']==0 and out[1].speaker=='An Nhiên'
