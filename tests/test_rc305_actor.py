import pytest
from vnvoice.character_director import parse_story, to_turns
from vnvoice.story_structure import content_type

@pytest.mark.parametrize('source,names,expected',[
 ('La Thiên cố sức đứng dậy, cúi đầu đi ra chuồng ngựa. Mã Thống lại là một cước đạp vào mông La Thiên, quát: "Đi nhanh!"', ['La Thiên','Mã Thống'], 'Mã Thống'),
 ('"Ơ a, tỉnh rồi à?"\nĐột nhiên, bên ngoài chuồng ngựa vang lên một giọng nói đầy bất ngờ. Hắn là quản sự của chuồng ngựa này tên là Mã Thống.', [], 'Mã Thống'),
 ('La Thiên âm thầm chấn động, đưa mắt nhìn quanh quất, lẩm bẩm: "Tiếng gì thế nhỉ?"',['La Thiên'],'La Thiên'),
 ('La Thiên nhìn Mã Thống. Hắn nói: "Đi!"',['La Thiên','Mã Thống'],'Chưa xác định'),
 ('La Thiên đứng dậy.\n***\nHắn nói: "Đi!"',['La Thiên'],'Chưa xác định'),
 ('"A."\nMã Thống lầm bầm: "B."',['Mã Thống'],'Chưa xác định'),
])
def test_actor(source,names,expected):
    rows=parse_story(source,known_names=names)
    assert next(r for r in rows if r.kind=='dialogue').speaker==expected
    assert ''.join(r.text for r in rows)==source
    assert ''.join(''.join(t.text.split()) for t in to_turns(rows,{}))==''.join(source.split())

def test_thought():
    r=next(r for r in parse_story('La Thiên trong lòng vô cùng kinh ngạc, thầm nghĩ: "A."',known_names=['La Thiên']) if r.kind=='dialogue')
    assert r.speaker=='La Thiên' and content_type(r)=='thought' and r.review=='suggested'
