import pytest
from vnvoice.character_director import parse_story, Segment
from vnvoice.story_clause import continuation_roles, enrich_clauses, ClauseEvidence
from vnvoice.story_unified import CharacterIndex, UNKNOWN
from vnvoice.story_interaction import graph

IDX=CharacterIndex([],{'tần dịch':'Tần Dịch','tiểu hi':'Tiểu Hi'},include_anchors=False)

def rows(tag, first='“Ta hiểu rồi.”', second='“Ta sẽ đi.”', left='', right=''):
    result=[]; pos=0
    for text,kind in [(left,'narration'),(first,'dialogue'),(tag,'narration'),(second,'dialogue'),(right,'narration')]:
        if not text:continue
        result.append(Segment(pos,pos+len(text),text,kind,UNKNOWN if kind=='dialogue' else 'Người kể chuyện','unknown' if kind=='dialogue' else 'rule','pending' if kind=='dialogue' else 'confirmed'));pos+=len(text)
    return result

@pytest.mark.parametrize('tag',[' Tần Dịch nói tiếp, ',' Tần Dịch tiếp tục nói, ',' Tần Dịch khẽ nói tiếp， '])
def test_bridge(tag):
    r=rows(tag); assert continuation_roles(r,1,IDX).speaker=='Tần Dịch'
    enrich_clauses(r,IDX,evidence=ClauseEvidence(r,IDX)); assert r[0].speaker==r[2].speaker=='Tần Dịch'
    assert all(t.speaker=='Tần Dịch' for t in graph(r,IDX).values())

@pytest.mark.parametrize('tag',[' Tần Dịch tiếp lời, ',' Tần Dịch định nói tiếp, ',' Tần Dịch không nói tiếp, ',' Tần Dịch nói tiếp: ','\nTần Dịch nói tiếp, ',' Tần Dịch nhìn Tiểu Hi nói tiếp, ',' Tần Dịch nói tiếp. '])
def test_reject(tag):assert continuation_roles(rows(tag),1,IDX) is None

@pytest.mark.parametrize('left,right',[('Tiểu Hi nói: ',''),('',' Tiểu Hi nói.')])
def test_outer_conflict(left,right):
    r=rows(' Tần Dịch nói tiếp, ',left=left,right=right)
    assert continuation_roles(r,2 if left else 1,IDX) is None

def test_manual_veto():
    r=rows(' Tần Dịch nói tiếp, '); r[0].speaker,r[0].method,r[0].review='Tiểu Hi','manual','confirmed'
    enrich_clauses(r,IDX,evidence=ClauseEvidence(r,IDX));assert r[0].speaker=='Tiểu Hi' and r[2].speaker==UNKNOWN

def test_vocative_veto():assert continuation_roles(rows(' Tần Dịch nói tiếp, ',first='“Tần Dịch, ngươi đi đi.”'),1,IDX) is None

def test_thought_veto():
    r=rows(' Tần Dịch nói tiếp, ');r[0].subtype='thought';assert continuation_roles(r,1,IDX) is None

def test_parse_and_observer():
    text='“Ta hiểu rồi.” Tần Dịch nói tiếp, “Ta sẽ đi.”'
    a=parse_story(text,known_names=['Tần Dịch']); b=parse_story(text,known_names=['Tần Dịch'],relationship_observer=lambda _:None)
    assert ''.join(r.text for r in a)==text
    assert [(r.speaker,r.method) for r in a]==[(r.speaker,r.method) for r in b]
    assert all(r.speaker=='Tần Dịch' for r in a if r.kind=='dialogue')
