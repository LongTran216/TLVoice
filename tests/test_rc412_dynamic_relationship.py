from vnvoice.story_dynamic_relationship import relationship_snapshots,enrich_dynamic_relationships
from vnvoice.story_interaction import Turn
from vnvoice.story_unified import CharacterIndex,UNKNOWN
from vnvoice.character_director import Segment,parse_story
import pytest
A,B,C='Trương Phàm','Vương Tuệ','Dương Linh'
IDX=CharacterIndex([], {n.casefold():n for n in (A,B,C)},include_anchors=False)
def make(*items):
    pos=0;out=[]
    for kind,text in items:
        out.append(Segment(pos,pos+len(text),text,kind,UNKNOWN,'unknown','pending'));pos+=len(text)
    return out

def test_directed_mentions():
    r=make(('narration',f'{A} hỏi {B}: '),('dialogue',f'“{C} về chưa?”'))
    s=relationship_snapshots(r,IDX)[0]
    assert {(e.source,e.target,e.relation) for e in s.edges}=={(A,B,'addresses'),(A,C,'mentions')}

def test_kinship():
    r=make(('narration',f'{A} là anh trai của {B}. '),('dialogue','“Chào.”'))
    assert [(e.source,e.target,e.relation) for e in relationship_snapshots(r,IDX)[0].edges]==[(A,B,'anh trai')]

@pytest.mark.parametrize('statement,expected',[(f'{B} rời đi.',True),(f'{B} định rời đi.',False),(f'{A} nhớ {B} rời đi.',False),(f'{B} không rời đi.',False)])
def test_departure(statement,expected):
    r=make(('narration',statement),('dialogue','“Chào.”'))
    assert (B in relationship_snapshots(r,IDX)[0].departed)==expected

def test_reset():
    r=make(('narration',f'{B} rời đi. {A} là anh trai của {B}.'),('dialogue','“Chào.”'),('narration','\n***\n'),('dialogue','“Chào.”'))
    s=relationship_snapshots(r,IDX);assert s[0].edges and s[0].departed;assert not s[1].edges and not s[1].departed

def test_reply_no_recursion():
    r=make(('narration',f'{A} hỏi {B}: '),('dialogue','“Đã về chưa?”'),('narration','\n'),('dialogue','“Vâng.”'),('narration','\n'),('dialogue','“Vâng.”'))
    s=enrich_dynamic_relationships(r,IDX,experimental=True);assert r[3].speaker==B and r[5].speaker==UNKNOWN

def test_manual_and_default():
    r=make(('narration',f'{A} hỏi {B}: '),('dialogue','“Đã về chưa?”'),('narration','\n'),('dialogue','“Vâng.”'))
    enrich_dynamic_relationships(r,IDX);assert r[3].speaker==UNKNOWN
    r[3].speaker=C;r[3].review='confirmed';enrich_dynamic_relationships(r,IDX,experimental=True);assert r[3].speaker==C

def test_observer_lossless():
    s=f'{A} hỏi {B}: “{C} về chưa?”'; obs=[]
    r=parse_story(s,known_names=[A,B,C],relationship_observer=obs.append);assert ''.join(x.text for x in r)==s and obs

def test_event_edges():
    r=make(('narration',f'{A} nhìn {B}, rồi {C} hỏi: '),('dialogue','“Chào.”'))
    s=relationship_snapshots(r,IDX)[0]
    assert any(e.source==A and e.target==B and e.relation=='observes' for e in s.edges)

def test_explicit_address():
    r=make(('narration',f'{A} nói với {B}: '),('dialogue','“Chào.”'))
    assert any(e.source==A and e.target==B and e.relation=='addresses' for e in relationship_snapshots(r,IDX)[0].edges)

def test_return_and_expiry():
    r=make(('narration',f'{B} rời đi. {A} là anh trai của {B}.'),('dialogue','“Chào.”'),('narration',f'{B} quay trở lại.'),('dialogue','“Chào.”'))
    s=relationship_snapshots(r,IDX,ttl=2);assert s[0].departed and not s[1].departed and not s[1].edges
