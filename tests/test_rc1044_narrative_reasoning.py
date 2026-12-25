"""Scene and relationship evidence must agree without learning from guesses."""
import pytest
from vnvoice.character_director import Segment, parse_story
from vnvoice.story_unified import CharacterIndex, UNKNOWN
from vnvoice.story_interaction import Turn, graph
from vnvoice.story_scene_memory import scene_snapshots
from vnvoice.story_dynamic_relationship import relationship_snapshots
from vnvoice.story_project_memory import ProjectMemory
from vnvoice.story_scene_state import narrative_updates

A,B,C='Lâm Phong','Tô Vân','Trần Hải'
IDX=CharacterIndex([], {n.casefold():n for n in (A,B,C)},include_anchors=False)

def rows(*items):
    result=[]; pos=0
    for kind,text,*sub in items:
        result.append(Segment(pos,pos+len(text),text,kind,UNKNOWN,'unknown','pending',sub[0] if sub else ''))
        pos+=len(text)
    return result

def turn(i,speaker=None,recipient=None,mentioned=(),conflict=False):
    return Turn(i,speaker,recipient,mentioned,(),False,conflict)

@pytest.mark.parametrize('body',[
    f'{B} rời đi.', f'{B} bước ra khỏi phòng.', f'{B} biến mất khỏi tầm mắt.'
])
def test_departure_removes_recent_presence(body):
    r=rows(('dialogue','“Chào.”'),('narration',body),('dialogue','“Chào.”'))
    t={0:turn(0,A,B),2:turn(2,A,B)}
    scene=scene_snapshots(r,IDX,turns=t); rel=relationship_snapshots(r,IDX,turns=t)
    assert B in scene[0].active and B not in scene[1].active
    assert B in scene[1].blocked and B in rel[1].departed
    assert scene[1].recipient==B # recipient is not proof of return

@pytest.mark.parametrize('body',[
    f'{B} định rời đi.',f'{B} không rời đi.', f'{A} nhớ {B} rời đi.',f'Hắn đọc “{B} rời đi.”'
])
def test_no_departure_from_nonactual_event(body):
    r=rows(('dialogue','“Chào.”'),('narration',body),('dialogue','“Chào.”'))
    s=scene_snapshots(r,IDX,turns={0:turn(0,A,B),2:turn(2)})
    assert B in s[1].active and B not in s[1].blocked

def test_return_restores_presence():
    r=rows(('dialogue','“Chào.”'),('narration',f'{B} rời đi.'),('dialogue','“Chào.”'),('narration',f'{B} quay trở lại.'),('dialogue','“Chào.”'))
    t={0:turn(0,A,B),2:turn(2),4:turn(4)}
    s=scene_snapshots(r,IDX,turns=t)
    assert B not in s[1].active and B in s[1].blocked
    assert B in s[2].active and B not in s[2].blocked

def test_direct_speech_can_supersede_departure():
    r=rows(('narration',f'{B} rời đi.'),('dialogue','“Chào.”'),('narration',' '),('dialogue','“Đây rồi.”'))
    s=scene_snapshots(r,IDX,turns={1:turn(1,A,B),3:turn(3,B)})
    assert B in s[0].blocked and B not in s[0].active
    assert B in s[1].active and B not in s[1].blocked

def test_manual_guess_does_not_restore_presence():
    r=rows(('narration',f'{B} rời đi.'),('dialogue','“Chào.”'))
    r[1].speaker=B;r[1].method='manual';r[1].review='confirmed'
    s=scene_snapshots(r,IDX,turns={1:turn(1)})[0]
    assert B in s.blocked and B not in s.active
    assert r[1].speaker==B and r[1].review=='confirmed'

def test_multiple_resets_same_scene_id():
    text=f'{B} rời đi.\n***\n{A} đứng dậy.\nBa ngày sau, {C} rời đi.'
    r=rows(('narration',text),('dialogue','“Chào.”'))
    t={1:turn(1)}
    s=scene_snapshots(r,IDX,turns=t)[0]; rel=relationship_snapshots(r,IDX,turns=t)[0]
    assert s.scene==rel.scene==2 and s.blocked==rel.departed==(C,)

@pytest.mark.parametrize('body',[
    f'Hắn đọc sách “Mở đầu. {A} là anh trai của {B}. Hết.”',
    f'Người chơi: Mở đầu. {A} là anh trai của {B}.',
])
def test_quote_or_attribute_not_relationship(body):
    r=rows(('narration',body),('dialogue','“Chào.”'))
    assert not relationship_snapshots(r,IDX,turns={1:turn(1)})[0].edges

def test_quoted_scene_marker_does_not_clear_real_relationship():
    r=rows(('narration',f'{A} là anh trai của {B}. Hắn đọc sách “Ba ngày sau”.'),('dialogue','“Chào.”'))
    t={1:turn(1)}
    s=scene_snapshots(r,IDX,turns=t)[0];rel=relationship_snapshots(r,IDX,turns=t)[0]
    assert s.scene==rel.scene==0
    assert [(e.source,e.target,e.relation) for e in rel.edges]==[(A,B,'anh trai')]

def test_explicit_info_subtype_cannot_create_departure_or_reset():
    r=rows(('narration',f'{B} rời đi. Ba ngày sau. {C} rời đi.','info'),('dialogue','“Chào.”'))
    t={1:turn(1)}
    s=scene_snapshots(r,IDX,turns=t)[0];rel=relationship_snapshots(r,IDX,turns=t)[0]
    assert s.scene==rel.scene==0 and not s.blocked and not rel.departed

def test_mixed_attribute_line_excluded_from_project_hints():
    text=f'Người chơi: {A}\n{B} đứng dậy.'
    hints=ProjectMemory((A,B),()).hints([{'kind':'narration','text':text}])
    assert hints['known_names']==[B]

def test_info_subtype_cannot_create_title_address():
    r=rows(('narration',f'{A} là anh trai của {B}.','info'),('narration',f'{B} nói:'),('dialogue','“Anh, đợi đã!”'))
    assert graph(r,IDX)[2].recipient is None

def test_movement_spans_after_attribute_still_exact():
    text=f'Người chơi: Ba ngày sau. {A} rời đi.\r\n{B} rời đi.'
    events=list(narrative_updates(text,IDX,offset=50))
    assert len(events)==1 and events[0].actor==B
    e=events[0];assert text[e.start-50:e.end-50]==f'{B} rời đi'

def test_parse_observer_preserves_text_and_confirmed_rows():
    text=f'{A} hỏi {B}: “Đi đâu?”\n{B} rời đi.\n“Vâng.”'
    scenes=[];rels=[]
    r=parse_story(text,known_names=[A,B],scene_observer=scenes.append,relationship_observer=rels.append)
    assert ''.join(x.text for x in r)==text
    assert [s.scene for s in scenes[0]]==[s.scene for s in rels[0]]
    assert B not in scenes[0][-1].active and B in scenes[0][-1].blocked

@pytest.mark.parametrize('cached',[False,True])
@pytest.mark.parametrize('body,subtype',[
    (f'Hắn đọc sách “Mở đầu. {A} thầm nghĩ:”, rồi dừng lại.', ''),
    (f'{A} đang ở một mình trong phòng.', 'info'),
    (f'{A} tỉnh dậy. Hắn chợt nhớ ra.', 'info'),
])
def test_perspective_and_continuity_ignore_false_anchors(body,subtype,cached):
    from copy import copy
    from vnvoice.story_scene_perspective import enrich_scene_perspective
    from vnvoice.story_continuity import enrich_continuity
    from vnvoice.story_context_memory import NarrativeContextMemory
    original=rows(('narration',body,subtype),('dialogue','“Mình phải đi.”'))
    for provider in (enrich_scene_perspective,enrich_continuity):
        r=[copy(x) for x in original]
        m=NarrativeContextMemory(r,IDX) if cached else None
        provider(r,IDX,memory=m)
        assert r[1].speaker==UNKNOWN
        assert r[0].text==body

@pytest.mark.parametrize('cached',[False,True])
def test_perspective_true_solitude_remains_usable(cached):
    from vnvoice.story_scene_perspective import enrich_scene_perspective
    from vnvoice.story_context_memory import NarrativeContextMemory
    r=rows(('narration',f'{A} đang ở một mình trong phòng. Hắn chợt nhớ ra.'),('dialogue','“Mình phải đi.”'))
    enrich_scene_perspective(r,IDX,memory=NarrativeContextMemory(r,IDX) if cached else None)
    assert r[1].speaker==A

@pytest.mark.parametrize('cached',[False,True])
@pytest.mark.parametrize('side',['before','after'])
def test_info_not_independent_speaker_anchor(cached,side):
    from vnvoice.story_clause import ClauseEvidence
    items=[('narration',f'{A} nói:', 'info'),('dialogue','“Chào.”')] if side=='before' else [('dialogue','“Chào.”'),('narration',f'{A} nói.', 'info')]
    r=rows(*items); i=1 if side=='before' else 0
    turns=graph(r,IDX,evidence=ClauseEvidence(r,IDX) if cached else None)
    assert turns[i].speaker is None
    assert scene_snapshots(r,IDX,turns=turns)[0].speaker is None
