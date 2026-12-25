import pytest
from vnvoice.story_clause import post_roles, before_roles
from vnvoice.story_unified import CharacterIndex
from vnvoice.character_director import parse_story

@pytest.fixture
def index():
    return CharacterIndex([], {'tần dịch':'Tần Dịch','tiểu hi':'Tiểu Hi'})

@pytest.mark.parametrize('tag', ['giải thích','lớn tiếng phản bác','vội vàng truy vấn','trực tiếp kinh hô','dứt khoát hỏi','nhàn nhạt mở lời','không chút biểu cảm hỏi','cố ý hỏi'])
def test_post(index,tag):
    assert post_roles(f' Tần Dịch {tag}.',index).speaker=='Tần Dịch'
    assert before_roles(f'Tần Dịch {tag}:',index).speaker=='Tần Dịch'

@pytest.mark.parametrize('tag', ['định giải thích','không giải thích','nghe Tiểu Hi giải thích','nhớ lại Tiểu Hi phản bác','vội vàng truy vấn Tiểu Hi về chuyện cũ','gật đầu','giải thích:'])
def test_abstain(index,tag):
    assert post_roles(f' Tần Dịch {tag}.',index) is None

def test_direction(index):
    assert post_roles(' Tần Dịch giải thích: ',index) is None
    assert post_roles('\n\nTần Dịch giải thích.',index) is None
    assert post_roles(' Tần Dịch giải thích, Tiểu Hi lặng im.',index).speaker=='Tần Dịch'

def test_integration():
    text='“Chuyện này rất đơn giản.” Tần Dịch giải thích.'
    rows=parse_story(text,known_names=['Tần Dịch'])
    assert ''.join(r.text for r in rows)==text
    assert next(r for r in rows if r.kind=='dialogue').speaker=='Tần Dịch'
