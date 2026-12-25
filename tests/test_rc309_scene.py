import pytest
from threading import Event
from vnvoice.character_director import Segment,parse_story,to_turns,story_evidence
from vnvoice.story_scene import enrich_scene
from vnvoice.story_structure import content_type

@pytest.mark.parametrize('before,after,expected,kind',[
 ('Giờ phút này, nội tâm La Thiên lập tức trở nên mạnh mẽ, thầm nghĩ: ','','La Thiên','thought'),
 ('',' La Thiên trong lòng kích động khôn tả, điên cuồng cười lớn.','La Thiên','dialogue'),
 ('',' Lý Tuyết Nhi hét lên một tiếng.','Lý Tuyết Nhi','dialogue'),
 ('','\nLý Tuyết Nhi hét lên một tiếng.','Chưa xác định','dialogue'),
 ('',' Lý Tuyết Nhi hét lên: ','Chưa xác định','dialogue'),
 ('',' Lý Tuyết Nhi nghe xong hét lên.','Chưa xác định','dialogue'),
 ('Nội tâm La Thiên sôi trào, nàng thầm nghĩ: ','','Chưa xác định','dialogue'),
 ('Nội tâm La Thiên sôi trào, thầm nghĩ: ',' Lý Tuyết Nhi hét lên một tiếng.','Chưa xác định','dialogue'),
])
def test_scene_evidence(before,after,expected,kind):
    q='"Đi thôi."'; text=before+q+after; a=len(before);b=a+len(q)
    rows=[Segment(0,a,before,'narration','Người kể chuyện','rule','confirmed'),Segment(a,b,q,'dialogue','Chưa xác định','unknown','pending'),Segment(b,len(text),after,'narration','Người kể chuyện','rule','confirmed')]
    enrich_scene(text,rows,{'la thiên':'La Thiên','lý tuyết nhi':'Lý Tuyết Nhi'})
    assert rows[1].speaker==expected
    assert content_type(rows[1])==kind
    assert ''.join(r.text for r in rows)==text
    assert ''.join(''.join(t.text.split()) for t in to_turns(rows,{}))==''.join(text.split())

@pytest.mark.parametrize('gap,answer,expected',[('\n','Vâng!','La Thiên'),('\n***\n','Vâng!','Chưa xác định'),('\n','Ai đó?','Chưa xác định')])
def test_system_reply(gap,answer,expected):
    prompt='"Chúc mừng người chơi \'La Thiên\' đã nhận công pháp. Có muốn tu luyện không?"'; q='"'+answer+'"'; a=len(prompt);b=a+len(gap); text=prompt+gap+q
    rows=[Segment(0,a,prompt,'dialogue','Hệ thống','structure-system','suggested'),Segment(a,b,gap,'narration','Người kể chuyện','rule','confirmed'),Segment(b,len(text),q,'dialogue','Chưa xác định','unknown','pending')]
    enrich_scene(text,rows,{'la thiên':'La Thiên'})
    assert rows[-1].speaker==expected

def test_scene_cancel():
    event=Event();event.set()
    with pytest.raises(InterruptedError):enrich_scene('a',[Segment(0,1,'a','narration','Người kể chuyện','rule','confirmed')],{},event)
