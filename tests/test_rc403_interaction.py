from vnvoice.story_interaction import graph,enrich_interactions
from vnvoice.story_unified import CharacterIndex,UNKNOWN
from vnvoice.character_director import Segment,parse_story
import pytest
A,B,C='Trương Phàm','Vương Tuệ','Dương Linh'
IDX=CharacterIndex([], {n.casefold():n for n in (A,B,C)},include_anchors=False)
def rows(reply='“Vâng.”',gap='\n\n',post=''):
    texts=[f'{A} hỏi {B}: ',f'“{C} đã về chưa?”',gap,reply,post]
    out=[]; pos=0
    for i,s in enumerate(texts):
        if not s:continue
        out.append(Segment(pos,pos+len(s),s,'dialogue' if i%2 else 'narration',A if i==1 else UNKNOWN,'rule' if i==1 else 'unknown','suggested' if i==1 else 'pending'));pos+=len(s)
    return out

def test_graph():
    r=rows();t=graph(r,IDX)[1];assert (t.speaker,t.recipient,t.mentioned)==(A,B,(C,))

def test_reply():
    r=rows();enrich_interactions(r,IDX,experimental=True);assert r[3].speaker==B

@pytest.mark.parametrize('reply,gap,post', [('“Vâng.”','\n***\n',''),('“Vâng.”','\n',' Dương Linh nói.'),('“Vâng, Dương Linh.”','\n',''),('“Ta không đồng ý!”','\n','')])
def test_abstain(reply,gap,post):
    r=rows(reply,gap,post);enrich_interactions(r,IDX,experimental=True);assert r[3].speaker==UNKNOWN

def test_manual():
    r=rows();r[3].speaker=C;r[3].review='confirmed';enrich_interactions(r,IDX,experimental=True);assert r[3].speaker==C

def test_integrated_lossless():
    s=f'{A} hỏi {B}: “{C} đã về chưa?”\n\n“Vâng.”';r=parse_story(s,known_names=[A,B,C]);assert ''.join(x.text for x in r)==s


def test_default_no_speculation():
    r=rows();t=enrich_interactions(r,IDX);assert t[1].recipient==B;assert r[3].speaker==UNKNOWN
