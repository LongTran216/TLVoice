import pytest
from vnvoice.character_director import parse_story

@pytest.mark.parametrize('source,expected',[
 ('La Thiên đứng dậy. Hắn thở dài. Hắn nói: “Đi thôi.”','La Thiên'),
 ('Lan gật đầu. Cô ấy im lặng. Cô ấy nhắm mắt. Cô ấy nói: “Được.”','Lan'),
 ('La Thiên đứng dậy. Hắn nhìn Mã Thống. Hắn nói: “Đi thôi.”','Chưa xác định'),
 ('La Thiên đứng dậy. Hắn thở dài. Nàng nói: “Đi thôi.”','Chưa xác định'),
 ('La Thiên đứng dậy. Hắn thở dài.\n\nHắn nói: “Đi thôi.”','Chưa xác định'),
])
def test_scene(source,expected):
 rows=parse_story(source); r=next(x for x in rows if x.kind=='dialogue'); assert r.speaker==expected
 assert r.review!='confirmed'; assert ''.join(x.text for x in rows)==source
 if expected!='Chưa xác định': assert r.method=='context-scene-chain'

def test_alias_case_and_title():
 rows=parse_story('TIỂU DẠ nói: “A.”\nđại sư nói: “B.”',aliases={'Tiểu Dạ':'Vương Dạ','Đại Sư':'Lâm Phong'})
 assert [r.speaker for r in rows if r.kind=='dialogue']==['Vương Dạ','Lâm Phong']

def test_alias_conflict():
 rows=parse_story('TIỂU DẠ nói: “A.”',aliases={'Tiểu Dạ':'Vương Dạ','tiểu dạ':'Lâm Phong'})
 assert rows[-1].speaker=='Chưa xác định'
