import pytest
from vnvoice.character_director import parse_story, story_evidence

@pytest.mark.parametrize('source,expected',[
 ('Lan hỏi Mai: “Khỏe không?”\nCô ấy đáp: “Khỏe.”\nLan nói: “Tốt.”','Mai'),
 ('Lan hỏi Mai: “Khỏe không?”\nCô ấy trả lời: “Khỏe.”\nLan nói: “Tốt.”','Mai'),
 ('Lan hỏi Mai: “Khỏe không?”\n\nCô ấy đáp: “Khỏe.”\nLan nói: “Tốt.”','Chưa xác định'),
 ('Lan hỏi Mai: “Khỏe không?”\n“Khỏe.”\n\nLan nói: “Tốt.”','Chưa xác định'),
 ('Lan hỏi Mai: “Khỏe không?”\nCô ấy đáp: “Khỏe.”\nHoa nói: “Tốt.”','Chưa xác định'),
 ('Lan hỏi Mai: “Khỏe không?”\n***\nCô ấy đáp: “Khỏe.”\nLan nói: “Tốt.”','Chưa xác định'),
])
def test_reply(source,expected):
 rows=parse_story(source); r=[x for x in rows if x.kind=='dialogue'][1]
 assert r.speaker==expected
 assert r.review!='confirmed'
 assert ''.join(x.text for x in rows)==source
 if expected=='Mai': assert story_evidence(r)[0]=='Đối chiếu hội thoại'

def test_alias_registered_conflict():
 rows=parse_story('Lan nói: “A.”',known_names=['Lan'],aliases={'lan':'Mai'})
 assert rows[-1].speaker=='Chưa xác định'
