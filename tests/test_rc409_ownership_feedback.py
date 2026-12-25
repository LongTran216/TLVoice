import hashlib
import pytest
from vnvoice.story_role_ownership import ownership
from vnvoice.story_clause import enrich_clauses as enrich_ownership
from vnvoice.story_interaction import graph
from vnvoice.story_unified import CharacterIndex,UNKNOWN
from vnvoice.character_director import Segment
from vnvoice.story_feedback import confirmed_feedback
A,B='Tần Dịch','Tần Minh'
IDX=CharacterIndex([],{x.casefold():x for x in (A,B)},include_anchors=False)
@pytest.mark.parametrize('s,after,expected',[(f'{B}, người nhỏ tuổi hơn một chút, lên tiếng trước',True,B),(f'Giọng của {B} tràn ngập sự tức giận',True,B),(f'Sắc mặt {A} có chút khó coi, ngữ khí không vui',False,A),(f'Nha hoàn {B} khẽ nói',False,B),(f'{A} nhớ tới {B}',False,None),(f'Giọng {B} run rẩy',False,None),(f'Giọng {B} không vang lên',True,None),(f'{A}, người nhỏ tuổi hơn một chút, định nói',False,None)])
def test_ownership(s,after,expected):
    r=ownership(s,IDX,after=after);assert (r.speaker if r else None)==expected

def test_protect_and_direction():
    rows=[Segment(0,5,'“A.”','dialogue',UNKNOWN,'unknown','pending'),Segment(5,30,f' {B}, người nhỏ tuổi hơn một chút, lên tiếng trước.\n','narration','Người kể chuyện','rule','confirmed'),Segment(30,35,'“B.”','dialogue',UNKNOWN,'unknown','pending')]
    enrich_ownership(rows,IDX);assert rows[0].speaker==B and rows[2].speaker==UNKNOWN
    assert graph(rows,IDX)[0].speaker==B and graph(rows,IDX)[2].speaker is None
    rows[0].speaker=A;rows[0].method='manual';rows[0].review='confirmed';enrich_ownership(rows,IDX);assert rows[0].speaker==A

def test_feedback_only_manual():
    s='“A.”'; p=dict(schema=1,source_hash=hashlib.sha256(s.encode()).hexdigest(),current=[dict(start=0,end=len(s),kind='dialogue',review='suggested',method='rule',speaker=A)])
    assert confirmed_feedback(s,p)=={}
    p['current'][0].update(review='confirmed',method='manual');assert confirmed_feedback(s,p)=={(0,len(s)):A}
    with pytest.raises(ValueError):confirmed_feedback(s+'!',p)
