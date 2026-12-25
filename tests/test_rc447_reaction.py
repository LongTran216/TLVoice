import pytest
from vnvoice.story_interaction import enrich_reaction_replies
from vnvoice.story_unified import CharacterIndex, UNKNOWN
from vnvoice.character_director import Segment, parse_story
A,B,C='Trương Phàm','Vương Tuệ','Dương Linh'
IDX=CharacterIndex([], {n.casefold():n for n in (A,B,C)},include_anchors=False)
def make(gap,answer='“Vâng.”',post=''):
    texts=[f'{A} hỏi {B}: ', '“Đã về chưa?”',gap,answer,post]
    out=[]; pos=0
    for i,t in enumerate(texts):
        if not t:continue
        out.append(Segment(pos,pos+len(t),t,'dialogue' if i%2 else 'narration',A if i==1 else UNKNOWN,'rule' if i==1 else 'unknown','suggested' if i==1 else 'pending'));pos+=len(t)
    return out
@pytest.mark.parametrize('gap',[f'\n{B} gật đầu.\n',f'\nNghe vậy, {B} khẽ gật đầu.\n'])
def test_reaction(gap):
    r=make(gap);enrich_reaction_replies(r,IDX);assert r[3].speaker==B and r[3].review=='suggested'
@pytest.mark.parametrize('gap,answer,post',[(f'{C} gật đầu.','“Vâng.”',''),(f'{B} định gật đầu.','“Vâng.”',''),(f'{B} gật đầu.','“Vâng.”',f' {C} nói.'),(f'{B} gật đầu.','“Vâng, Dương Linh.”',''),(f'{B} gật đầu.','“Ta không đồng ý!”',''),(f'{B} gật đầu.','“Vâng.”',' Một người lên tiếng.')])
def test_abstain(gap,answer,post):
    r=make(gap,answer,post);enrich_reaction_replies(r,IDX);assert r[3].speaker==UNKNOWN

def test_manual():
    r=make(f'{B} gật đầu.');r[3].review='confirmed';enrich_reaction_replies(r,IDX);assert r[3].speaker==UNKNOWN

def test_pipeline():
    s=f'{A} hỏi {B}: “Đã về chưa?”\n{B} gật đầu.\n“Vâng.”'
    r=parse_story(s,known_names=[A,B,C]);assert ''.join(x.text for x in r)==s;assert [x.speaker for x in r if x.kind=='dialogue']==[A,B]
