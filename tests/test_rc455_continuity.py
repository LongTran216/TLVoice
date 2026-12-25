import pytest
from vnvoice.character_director import parse_story
from vnvoice.story_structure import classify_quote

def run(s):
    r=parse_story(s,known_names=['La Thiên','Mã Thống'])
    assert ''.join(x.text for x in r)==s
    return [x.speaker for x in r if x.kind=='dialogue']

def test_solitude_continuity():
    assert run('La Thiên ngồi một mình trong phòng.\n“Thật kỳ lạ.”\n“Không thể nào!”\nHắn nhớ đến Mã Thống.\n“Phải tìm hiểu.”\nHắn thở dài.\n“Chuyện này khó thật.”')==['La Thiên']*4

@pytest.mark.parametrize('barrier',['Mã Thống bước vào phòng.','Một người bước vào.','***','Nếu hắn gặp Mã Thống.'])
def test_break(barrier):
    assert run('La Thiên ngồi một mình trong phòng.\n“Thật kỳ lạ.”\n'+barrier+'\n“Phải tìm hiểu.”')[-1]!='La Thiên'

def test_open_scene():
    assert run('La Thiên đứng cạnh Mã Thống.\n“Ngươi là ai?”\n“Ta không biết.”')[-1]=='Chưa xác định'

@pytest.mark.parametrize('s',['Nét mặt hắn như muốn nói “Ngươi chết chắc rồi”.','Công pháp: “Lôi Hổ Quyền”'])
def test_narrative_quote(s):
    assert run(s)==[]

def test_direct_speech():
    assert run('La Thiên nói: “Ta hiểu rồi.”')==['La Thiên']

def test_figurative_expression():
    assert run('Bọ hung lộ ra vẻ mặt như thể “tôi chỉ đi ngang qua mua xì dầu thôi”.')==[]

def test_long_chain():
    assert run('La Thiên ngồi một mình trong phòng.\n'+'\n'.join('“Thật kỳ lạ.”' for _ in range(12)))==['La Thiên']*12
