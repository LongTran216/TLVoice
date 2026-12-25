import pytest
from vnvoice.character_director import Segment
from vnvoice.story_unified import CharacterIndex
from vnvoice.story_event_bridge import enrich_event_bridges

@pytest.mark.parametrize('after,expected',[
 ('Liên tiếp những âm thanh điện tử dễ nghe vang lên trong đầu, La Thiên đờ ra, theo bản năng gật đầu, nói: ','La Thiên'),
 ('Tinh thần La Thiên chấn động.','La Thiên'),
 ('La Thiên ngây người.','La Thiên'),
 ('Mã Thống ngây người.','Chưa xác định'),
 ('La Thiên sẽ ngây người.','Chưa xác định'),
 ('La Thiên ngây người nhìn Mã Thống.','Chưa xác định'),
])
def test_system_reaction(after,expected):
    texts=[('dialogue', '\"Chúc mừng người chơi \'La Thiên\' tấn cấp.\"','structure-system','Hệ thống'),('narration','\n','rule','Người kể chuyện'),('dialogue','\"Cái gì?\"','unknown','Chưa xác định'),('narration',after,'rule','Người kể chuyện')]
    rows=[];p=0
    for k,t,m,s in texts:
        rows.append(Segment(p,p+len(t),t,k,s,m,'pending'));p+=len(t)
    idx=CharacterIndex(rows,{'la thiên':'La Thiên','mã thống':'Mã Thống'},include_anchors=False)
    enrich_event_bridges(rows,idx)
    assert rows[2].speaker==expected
    assert ''.join(r.text for r in rows)==''.join(t for _,t,_,_ in texts)
