import pytest
from vnvoice.character_director import Segment
from vnvoice.story_unified import CharacterIndex
from vnvoice.story_event_bridge import enrich_event_bridges


def run(parts, confirmed=False):
    rows=[];pos=0
    for kind,text in parts:
        rows.append(Segment(pos,pos+len(text),text,kind,'Người kể chuyện' if kind=='narration' else 'Chưa xác định','rule' if kind=='narration' else 'unknown','confirmed' if kind=='narration' or confirmed else 'pending'));pos+=len(text)
    index=CharacterIndex(rows,{'la thiên':'La Thiên','mã thống':'Mã Thống'},include_anchors=False)
    enrich_event_bridges(rows,index)
    assert ''.join(r.text for r in rows)==''.join(t for _,t in parts)
    return rows

@pytest.mark.parametrize('lead,expected', [('Trong chuồng, một thiếu niên càu nhàu rồi tỉnh dậy. La Thiên trợn tròn hai mắt.','La Thiên'),('Trong chuồng, một thiếu niên định càu nhàu rồi tỉnh dậy. La Thiên trợn tròn hai mắt.','Chưa xác định'),('Trong chuồng, một thiếu niên càu nhàu rồi tỉnh dậy. La Thiên nhìn Mã Thống.','Chưa xác định')])
def test_intro(lead,expected):
    assert run([('dialogue','"Mùi gì thế?"'),('narration',lead)])[0].speaker==expected

@pytest.mark.parametrize('after,expected',[('La Thiên siết chặt hai nắm đấm.','La Thiên'),('Mã Thống siết chặt hai nắm đấm.','Chưa xác định'),('La Thiên sẽ siết chặt hai nắm đấm.','Chưa xác định'),('\n***\nLa Thiên siết chặt hai nắm đấm.','Chưa xác định')])
def test_thought(after,expected):
    rows=run([('narration','Giờ phút này, nội tâm La Thiên trở nên mạnh mẽ, thầm nghĩ: '),('dialogue','"Ta phải cố gắng."'),('narration','\n'),('dialogue','"Mã Thống, cứ chờ lão tử!"'),('narration',after)])
    assert rows[3].speaker==expected

def test_auditory():
    parts=[('narration','La Thiên nghe thấy âm thanh kỳ lạ.'),('dialogue','"Tiếng gì?"'),('narration','Mã Thống mắng: '),('dialogue','"Im đi!"'),('narration','\n'),('dialogue','"Chẳng lẽ mình nghe lầm?"'),('narration','La Thiên lắc đầu.')]
    assert run(parts)[5].speaker=='La Thiên'
    assert run(parts,confirmed=True)[5].speaker=='Chưa xác định'
    parts[0]=('narration','Mã Thống nghe thấy âm thanh kỳ lạ.')
    assert run(parts)[5].speaker=='Chưa xác định'
