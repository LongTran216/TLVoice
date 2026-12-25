import pytest
from vnvoice.character_director import Segment
from vnvoice.story_unified import CharacterIndex, UNKNOWN
from vnvoice.story_event_bridge import enrich_thought_episodes

def row(t,kind='narration',speaker='Người kể chuyện',method='rule',review='confirmed'):
    return Segment(0,len(t),t,kind,speaker,method,review)
def q(t):return row(t,'dialogue',UNKNOWN,'unknown','pending')
@pytest.mark.parametrize('end,notice,expected',[
 ('La Thiên trong lòng vui vẻ.','Có muốn tiếp nhận không? Phần thưởng 50 điểm kinh nghiệm.', 'La Thiên'),
 ('La Thiên trong lòng vui vẻ.','Có muốn tiếp nhận không? Phần thưởng 60 điểm kinh nghiệm.',UNKNOWN),
 ('La Thiên trong lòng vui vẻ.','Chúc mừng người chơi \'Mã Thống\'. Có muốn tiếp nhận không? Phần thưởng 50 điểm kinh nghiệm.',UNKNOWN),
 ('La Thiên sẽ vui vẻ.','Có muốn tiếp nhận không? Phần thưởng 50 điểm kinh nghiệm.',UNKNOWN),
])
def test_system_episode(end,notice,expected):
    rows=[row(notice,'dialogue','Hệ thống','structure-system','suggested'),row('\n'),q('"Phải tiếp nhận chứ."'),row('\n'),q('"50 điểm kinh nghiệm."'),row('\n'),q('"Thăng cấp thôi."'),row(end)]
    index=CharacterIndex([],{'la thiên':'La Thiên','mã thống':'Mã Thống'},include_anchors=False)
    enrich_thought_episodes(rows,index)
    assert [rows[k].speaker for k in (2,4,6)]==[expected]*3

def test_thought_episode():
    rows=[row('La Thiên thầm nghĩ:'),q('"Ta hiểu rồi."'),row('\n'),q('"Không thể nào."'),row('La Thiên lắc đầu.')]
    index=CharacterIndex([],{'la thiên':'La Thiên'},include_anchors=False)
    enrich_thought_episodes(rows,index)
    assert rows[1].speaker==rows[3].speaker=='La Thiên'

def test_competing_actor():
    rows=[row('La Thiên thầm nghĩ:'),q('"Ta hiểu rồi."'),row('\n'),q('"Không thể nào."'),row('Mã Thống lắc đầu.')]
    index=CharacterIndex([],{'la thiên':'La Thiên','mã thống':'Mã Thống'},include_anchors=False)
    enrich_thought_episodes(rows,index)
    assert rows[1].speaker==rows[3].speaker==UNKNOWN
