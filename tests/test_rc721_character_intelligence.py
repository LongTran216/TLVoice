from vnvoice.story_interaction import graph, enrich_interactions, enrich_relational_turns
from vnvoice.story_unified import CharacterIndex, UNKNOWN
from vnvoice.character_director import Segment
from vnvoice.story_roles import Roles
import pytest
A,B,C='La Thiên','Mã Thống','Phùng Lôi'
IDX=CharacterIndex([], {n.casefold():n for n in (A,B,C)},include_anchors=False)
def rows(body,after=''):
    parts=[f'{A} hỏi {B}: ',f'“{body}”','\n','“Vâng.”',after]
    out=[];pos=0
    for i,t in enumerate(parts):
        if not t:continue
        out.append(Segment(pos,pos+len(t),t,'dialogue' if i%2 else 'narration',A if i==1 else UNKNOWN,'rule' if i==1 else 'unknown','suggested' if i==1 else 'pending'));pos+=len(t)
    return out
@pytest.mark.parametrize('body,recipient,conflict',[(f'{B}, đã về chưa?',B,False),(f'{C}, đã về chưa?',None,True),(f'{C} đã về chưa?',B,False)])
def test_vocative(body,recipient,conflict):
    r=rows(body);t=graph(r,IDX)[1];assert (t.speaker,t.recipient,t.conflict)==(A,recipient,conflict)
    enrich_interactions(r,IDX,experimental=True)
    assert r[3].speaker==(UNKNOWN if conflict else B)
def test_independent_tags_disagree():
    class Evidence:
        def pair(self,i):
            return (Roles(A,B,(),pattern='addressed'),Roles(A,C,(),pattern='addressed')) if i==1 else (None,None)
    r=rows(f'{B}, đã về chưa?');t=graph(r,IDX,evidence=Evidence())[1]
    assert t.conflict and t.recipient is None and t.speaker==A

def test_relational_conflict_no_guess():
    r=rows(f'{C}, đã về chưa?',f' {B} gật đầu.')
    enrich_relational_turns(r,IDX)
    assert r[3].speaker==UNKNOWN

def test_reaction_conflict_no_guess():
    from vnvoice.story_interaction import enrich_reaction_replies
    r=rows(f'{C}, đã về chưa?')
    r[2].text=f' {B} gật đầu.'
    enrich_reaction_replies(r,IDX)
    assert r[3].speaker==UNKNOWN
