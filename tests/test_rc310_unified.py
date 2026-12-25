from threading import Event
import pytest
from vnvoice.character_director import Segment,parse_story,to_turns
from vnvoice.story_unified import unify_evidence, CharacterIndex
from vnvoice.story_structure import content_type

NAMES={'la thiên':'La Thiên','mã thống':'Mã Thống','phùng lôi':'Phùng Lôi'}

def sample(before='',after='',speaker='Chưa xác định',method='unknown',review='pending'):
    quote='"Đi thôi."'; a=len(before);b=a+len(quote)
    return before+quote+after,[Segment(0,a,before,'narration','Người kể chuyện','rule','confirmed'),Segment(a,b,quote,'dialogue',speaker,method,review),Segment(b,b+len(after),after,'narration','Người kể chuyện','rule','confirmed')]

@pytest.mark.parametrize('before,after,want',[
 ('Phùng Lôi cũng không hiểu ra sao, hỏi: ','','Phùng Lôi'),
 ('La Thiên mặt đầy ánh sáng đỏ, hưng phấn cười ha hả, nói: ','','La Thiên'),
 ('Mã Thống hai mắt trừng lớn, chỉ vào La Thiên, quát lớn: ','','Mã Thống'),
 ('',' La Thiên ngang ngược vô cùng nói.','La Thiên'),
 ('La Thiên đứng dậy, nàng nói: ','','Chưa xác định'),
 ('La Thiên đứng dậy, Mã Thống đứng dậy, nói: ','','Chưa xác định'),
 ('La Thiên định nói: ','','Chưa xác định'),
 ('',' La Thiên nói: ','Chưa xác định'),
 ('',' La Thiên nói','Chưa xác định'),
 ('','\nLa Thiên nói.','Chưa xác định'),
 ('',' La Thiên nghe xong nói.','Chưa xác định'),
 ('La Thiên đứng dậy.\n***\nNói: ','','Chưa xác định'),
])
def test_unified_clauses(before,after,want):
    text,rows=sample(before,after);unify_evidence(text,rows,NAMES)
    assert rows[1].speaker==want
    assert ''.join(s.text for s in rows)==text
    assert ''.join(''.join(t.text.split()) for t in to_turns(rows,{}))==''.join(text.split())

@pytest.mark.parametrize('speaker,method,review,want',[
 ('Mã Thống','context-scene-focus','suggested','Chưa xác định'),
 ('Mã Thống','manual','confirmed','Mã Thống'),
 ('Chưa xác định','conflict','pending','Chưa xác định'),
 ('Mã Thống','external-import','suggested','Mã Thống'),
])
def test_existing_role_audit(speaker,method,review,want):
    text,rows=sample('La Thiên cũng nói: ',speaker=speaker,method=method,review=review)
    unify_evidence(text,rows,NAMES);assert rows[1].speaker==want
    if method=='context-scene-focus':assert rows[1].method=='conflict'

def test_two_sides_conflict():
    text,rows=sample('La Thiên cũng nói: ',' Mã Thống ngang ngược nói.')
    unify_evidence(text,rows,NAMES);assert rows[1].method=='conflict'

def test_thought():
    text,rows=sample('La Thiên cũng không hiểu, thầm nghĩ: ')
    unify_evidence(text,rows,NAMES);assert content_type(rows[1])=='thought'

def test_cancel():
    text,rows=sample();e=Event();e.set()
    with pytest.raises(InterruptedError):unify_evidence(text,rows,NAMES,e)

def test_conflicted_alias():
    text,rows=sample('La Thiên cũng nói: ')
    unify_evidence(text,rows,{'la thiên':None});assert rows[1].speaker=='Chưa xác định'
