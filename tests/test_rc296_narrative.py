import pytest
from vnvoice.character_director import parse_story, infer_delivery

SOURCE='La Thiên khẽ cắn răng, dưới ống tay áo hai nắm đấm siết chặt rồi lại siết chặt, nhưng không lên tiếng.\nMã Thống cười lạnh một tiếng, khinh thường nói:\n"Nhìn cái dáng phế vật của mày kia, thật mẹ nó mất mặt, không biết mày sống còn có ý nghĩa gì nữa."\n\n"Sống như vậy đúng là không có ý nghĩa."\nLa Thiên trong lòng cười khổ thầm nghĩ.'

def test_reported_screenshot():
    rows=parse_story(SOURCE)
    a,b=[s for s in rows if s.kind=='dialogue']
    assert (a.speaker,a.method)==('Mã Thống','context-compound')
    assert (b.speaker,b.method)==('La Thiên','context-thought')
    assert 'Khinh thường' in infer_delivery(a,SOURCE)
    assert 'Độc thoại nội tâm' in infer_delivery(b,SOURCE)
    assert ''.join(s.text for s in rows)==SOURCE
    assert all(s.review=='suggested' for s in (a,b))

@pytest.mark.parametrize('source,expected',[
 ('Lâm Phong hừ lạnh một tiếng, mỉa mai nói: “A”','Lâm Phong'),
 ('Lan trong lòng thầm nghĩ: “A”','Lan'),
 ('“A”\nLan tự nhủ.','Lan'),
 ('“A”, Lan cười khổ thầm nghĩ.','Lan'),
 ('Lan nhìn Mai, khinh thường nói: “A”','Chưa xác định'),
 ('Lan không cười lạnh, khinh thường nói: “A”','Chưa xác định'),
 ('“A”\nLan cười lạnh một tiếng, khinh thường nói: “B”','Chưa xác định'),
 ('Lan cười lạnh một tiếng, khinh thường nói: “A”, Mai đáp.','Chưa xác định'),
 ('“A”\nLan thầm nghĩ: “B”','Chưa xác định'),
 ('Hắn cười lạnh một tiếng, khinh thường nói: “A”','Chưa xác định'),
])
def test_bounded_context(source,expected):
    rows=parse_story(source)
    assert next(s for s in rows if s.kind=='dialogue').speaker==expected
    assert ''.join(s.text for s in rows)==source
