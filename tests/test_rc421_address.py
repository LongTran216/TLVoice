import pytest
from vnvoice.story_address import AddressContext
from vnvoice.story_unified import CharacterIndex
from vnvoice.story_interaction import graph
from vnvoice.character_director import Segment
A,B,C='Tần Dịch','Tần Trinh','Tần Tường'
IDX=CharacterIndex([], {n.casefold():n for n in (A,B,C)},include_anchors=False)
@pytest.fixture
def ctx():return AddressContext(IDX)
def test_direction(ctx):
    ctx.narration(f'{B} là đại tỷ của {A}.')
    assert ctx.recipient(A,'Đại tỷ, chào.')==B
    assert ctx.recipient(B,'Đệ đệ, chào.')==A
    assert ctx.recipient(C,'Đại tỷ, chào.') is None
@pytest.mark.parametrize('text',[f'{B} không phải là đại tỷ của {A}.',f'Nếu {B} là đại tỷ của {A}.',f'{B} là đại tỷ của {A} và {C}.'])
def test_invalid(ctx,text):
    ctx.narration(text); assert ctx.recipient(A,'Đại tỷ, chào.') is None
def test_ambiguity(ctx):
    ctx.narration(f'{B} là đại tỷ của {A}. {C} là đại tỷ của {A}.'); assert ctx.recipient(A,'Đại tỷ, chào.') is None
def test_reset(ctx):
    ctx.narration(f'{B} là đại tỷ của {A}.');ctx.narration('\n***\n');assert ctx.recipient(A,'Đại tỷ, chào.') is None
def test_expiry(ctx):
    ctx.narration(f'{B} là đại tỷ của {A}.')
    for _ in range(9):ctx.advance()
    assert ctx.recipient(A,'Đại tỷ, chào.') is None
def test_graph():
    a=f'{B} là đại tỷ của {A}. {A} nói: ';b='“Đại tỷ, Tần Tường đâu?”'
    rows=[Segment(0,len(a),a,'narration','Người kể chuyện','unknown','pending'),Segment(len(a),len(a)+len(b),b,'dialogue','Chưa xác định','unknown','pending')]
    t=graph(rows,IDX)[1];assert t.speaker==A and t.recipient==B and C in t.mentioned
