import pytest
from vnvoice.character_director import parse_story, to_turns, story_evidence

@pytest.mark.parametrize('source,expected',[
 ('Nghe tiếng chuông, La Thiên chuyển màn hình ra ngoài, hài lòng cười cười, lẩm bẩm: "Xong rồi."','La Thiên'),
 ('La Thiên nuốt một ngụm nước bọt, lẩm bẩm nói: "Đi thôi."','La Thiên'),
 ('"Chuyện tốt!" La Thiên hưng phấn nói.','La Thiên'),
 ('La Thiên đứng dậy. Hắn nhìn Mã Thống. Hắn nói: "Đi!"','Chưa xác định'),
 ('La Thiên đứng dậy.\n***\nHắn nói: "Đi!"','Chưa xác định'),
 ('La Thiên đứng dậy. Hắn thở dài. Nàng nói: "Đi!"','Chưa xác định'),
])
def test_memory(source,expected):
    rows=parse_story(source,known_names=['La Thiên','Mã Thống'])
    assert next(r for r in rows if r.kind=='dialogue').speaker==expected
    assert ''.join(r.text for r in rows)==source
    assert ''.join(''.join(t.text.split()) for t in to_turns(rows,{}))==''.join(source.split())

def test_memory_evidence():
    rows=parse_story('La Thiên nuốt một ngụm nước bọt, lẩm bẩm nói: "Đi thôi."',known_names=['La Thiên'])
    r=next(r for r in rows if r.kind=='dialogue')
    assert r.review=='suggested'
    assert story_evidence(r)[0]=='Bộ nhớ hội thoại'
