import pytest
from vnvoice.character_director import Segment,parse_story
from vnvoice.story_unified import CharacterIndex,UNKNOWN
from vnvoice.story_sequence_reasoning import collect_sequence,enrich_sequence
A,B,C='Trương Phàm','Vương Tuệ','Dương Linh'
IDX=CharacterIndex([], {n.casefold():n for n in (A,B,C)},include_anchors=False)
def make(gap='\n\n',tail=None,reply='“Chưa, Dương Linh chưa về.”'):
    texts=[f'{A} hỏi {B}: ', '“Dương Linh đã về chưa?”',gap,reply,tail or f'\n{A} hỏi {B}: ', '“Vậy à?”']
    out=[];pos=0
    for i,t in enumerate(texts):
        out.append(Segment(pos,pos+len(t),t,'dialogue' if i%2 else 'narration',A if i in (1,5) else UNKNOWN,'rule' if i in (1,5) else 'unknown','suggested' if i in (1,5) else 'pending'));pos+=len(t)
    return out

def test_directed_reply_mentions():
    r=make(); e=collect_sequence(r,IDX);assert len(e)==1 and e[0].speaker==B and e[0].anchors==(1,5)
    enrich_sequence(r,IDX);assert r[3].speaker==UNKNOWN
    enrich_sequence(r,IDX,experimental=True);assert r[3].speaker==B

@pytest.mark.parametrize('gap,tail,reply',[('\n***\n',None,'“Chưa.”'),('\nDương Linh bước tới.\n',None,'“Chưa.”'),('\n',f'\n{C} nói: ','“Chưa.”'),('\n',None,'“Tại sao?”'),('\n',f'\n{A} nói. ','“Chưa.”')])
def test_abstain(gap,tail,reply):assert not collect_sequence(make(gap,tail,reply),IDX)

def test_continuation():
    r=make(tail=f'\n{A} nói tiếp: ',reply='“Ta sẽ đợi.”');e=collect_sequence(r,IDX);assert e[0].speaker==A

def test_manual():
    r=make();r[3].speaker=C;r[3].review='confirmed';enrich_sequence(r,IDX,experimental=True);assert r[3].speaker==C

def test_observer():
    s=''.join(x.text for x in make());e=[];r=parse_story(s,known_names=[A,B,C],sequence_observer=e.append);assert r==parse_story(s,known_names=[A,B,C]);assert ''.join(x.text for x in r)==s;assert len(e)==1
