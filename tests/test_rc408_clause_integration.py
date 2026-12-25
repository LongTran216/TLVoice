import pytest
from vnvoice.story_clause import before_roles,post_roles,enrich_clauses
from vnvoice.story_interaction import graph
from vnvoice.story_scene_memory import scene_snapshots
from vnvoice.story_unified import CharacterIndex,UNKNOWN
from vnvoice.character_director import Segment,parse_story
A,B,C='Tiêu Động Trần','Diệp Tử Thiến','Đường Lạc Tâm'
IDX=CharacterIndex([], {n.casefold():n for n in (A,B,C)},include_anchors=False)

def test_chain():
    r=before_roles(f'{A} nhìn {B}, rồi nhớ tới {C}, sau đó khẽ nói:',IDX)
    assert r.speaker==A and C in r.mentioned

def test_post_completed():
    r=post_roles(f'\n{A} không hề để ý đến lời nói của {B}, thản nhiên đáp một tiếng rồi định rời đi.',IDX)
    assert r.speaker==A and r.mentioned==(B,)

@pytest.mark.parametrize('s',[f'{A} định nói.',f'{A} chưa nói.',f'{A} nghe {B} nói.',f'{A} nhìn {B} nói.',f'{A} nói:',f'\n\n{A} ngơ ngác hỏi.'])
def test_post_abstains(s):assert post_roles(s,IDX) is None

def test_direction():
    assert not before_roles(f'{A} nói.\n',IDX)
    assert post_roles(f'\n{A} ngơ ngác hỏi.\n{B} nói:',IDX).speaker==A

def test_graph_uses_shared_post():
    s=f'“Xin chào.”\n{A} ngơ ngác hỏi.\n“Vâng.”';r=parse_story(s,known_names=(A,B,C));t=graph(r,IDX)
    assert list(t.values())[0].speaker==A and list(t.values())[1].speaker is None
    assert ''.join(x.text for x in r)==s

def test_conflict():
    s=f'{A} hỏi {B}: “Chào.”\n{C} ngơ ngác hỏi.';r=parse_story(s,known_names=(A,B,C));ss=scene_snapshots(r,IDX)
    assert ss[0].conflict and ss[0].speaker is None

def test_protected():
    rows=[Segment(0,4,'“A.”','dialogue',B,'manual','confirmed'),Segment(4,4+len(A)+15,f'\n{A} ngơ ngác hỏi.','narration','Người kể chuyện','rule','confirmed')]
    enrich_clauses(rows,IDX);assert rows[0].speaker==B

def test_gesture_not_speech():
    assert post_roles(f'{A} gật đầu, xem như đáp lại.',IDX) is None

def test_non_speech_negation():
    r=before_roles(f'{A} không hề nương tay, nói thẳng:',IDX)
    assert r and r.speaker==A

def test_subject_and_mentions_in_quote():
    s=f'“{B}, {C} đâu rồi?”\n{A} ngơ ngác hỏi.'
    rows=parse_story(s,known_names=(A,B,C)); t=next(iter(graph(rows,IDX).values()))
    assert t.speaker==A and t.recipient==B and t.mentioned==(C,)
