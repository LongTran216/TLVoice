import pytest
from vnvoice.character_director import parse_story
from vnvoice.story_unified import UNKNOWN

def parse(s):
    rows=parse_story(s,known_names=['La Thiên','Mã Thống'])
    assert ''.join(r.text for r in rows)==s
    return [r for r in rows if r.kind=='dialogue']

def test_one_sided_elaboration():
    r=parse('La Thiên nói: “Công pháp này rất mạnh.”\n“Hơn nữa công pháp này dễ luyện.”')
    assert r[1].speaker=='La Thiên' and r[1].method=='context-discourse-continuation'

@pytest.mark.parametrize('second,after',[
    ('Công pháp này dễ luyện.',''),
    ('Hơn nữa trời đang mưa.',''),
    ('Hơn nữa công pháp này dễ luyện?',''),
    ('Vâng, công pháp này dễ luyện.',''),
    ('Hơn nữa công pháp này dễ luyện.','\nMã Thống vừa nói xong.'),
    ('Hơn nữa công pháp này dễ luyện, La Thiên.',''),
])
def test_no_unfounded_inheritance(second,after):
    r=parse('La Thiên nói: “Công pháp này rất mạnh.”\n“'+second+'”'+after)
    assert r[1].method!='context-discourse-continuation'

def test_suspended_scene_does_not_license_speech():
    r=parse('La Thiên ngồi một mình trong phòng.\n“Thật kỳ lạ.”\nMưa rơi ngoài hiên.\n“Phải tìm hiểu.”')
    assert r[1].method!='context-continuous-speaker'

def test_reanchor_after_opaque_narration():
    r=parse('La Thiên ngồi một mình trong phòng.\n“Thật kỳ lạ.”\nMưa rơi ngoài hiên.\nLa Thiên thầm nghĩ: “Mình phải tìm hiểu.”\n“Mình cần bình tĩnh.”')
    assert r[-1].speaker=='La Thiên'
