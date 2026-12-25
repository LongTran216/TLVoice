import pytest
from vnvoice.story_scene_state import movement_events,narrative_updates
from vnvoice.story_unified import CharacterIndex
from vnvoice.story_dynamic_relationship import relationship_snapshots
from vnvoice.character_director import Segment
A='Tần Dịch'; B='Tiểu Hi'
IDX=CharacterIndex([], {n.casefold():n for n in (A,B)},include_anchors=False)
@pytest.mark.parametrize('s,state',[(f'{A} đã rời đi.','departed'),(f'{A} bước nhanh rời đi.','departed'),(f'Không đợi hai huynh đệ phản ứng lại, {A} đã rẽ qua hành lang dài, biến mất khỏi tầm mắt của họ.','departed'),(f'{A} quay trở lại.','returned'),(f'{A} định rời đi.',None),(f'{A} không rời đi.',None),(f'{B} nhớ {A} rời đi.',None),(f'Nếu {A} rời đi.',None),(f'{A} sẽ rời đi.',None),(f'“{A} rời đi.”',None)])
def test_movement(s,state):
    e=movement_events(s,IDX,10)
    assert (e[0].state if e else None)==state
    if e:assert e[0].actor==A and s[e[0].start-10:e[0].end-10].startswith(A)
def test_reset_order():
    s=f'{A} rời đi.\n***\n{B} rời đi.'
    assert [(x.actor,x.state) for x in narrative_updates(s,IDX)]==[(A,'departed'),('','reset'),(B,'departed')]
def test_graph_reset():
    s=f'{A} rời đi.\n***\n{B} rời đi.'; q='“Chào.”'
    rows=[Segment(0,len(s),s,'narration','Chưa xác định','unknown','pending'),Segment(len(s),len(s)+len(q),q,'dialogue','Chưa xác định','unknown','pending')]
    assert relationship_snapshots(rows,IDX)[0].departed==(B,)
