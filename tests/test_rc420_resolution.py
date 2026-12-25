import pytest
from vnvoice.character_director import parse_story
from vnvoice.story_unified import CharacterIndex
from vnvoice.story_resolution import resolve_before

@pytest.fixture
def index():
    return CharacterIndex([],{'tiểu hi':'Tiểu Hi','tần dịch':'Tần Dịch','tần trinh':'Tần Trinh'})

@pytest.mark.parametrize('text,actor',[
 ('Nha hoàn Tiểu Hi khẽ hỏi:', 'Tiểu Hi'),
 ('Đại tỷ Tần Trinh xua tay:', 'Tần Trinh'),
 ('Tần Dịch gật đầu. Hắn liền nói:', 'Tần Dịch'),
 ('Tần Dịch thở dài. Hắn xua tay:', 'Tần Dịch'),
])
def test_resolution(index,text,actor):
    assert resolve_before(text,index).speaker==actor

@pytest.mark.parametrize('text',[
 'Nha hoàn Tiểu Hi định nói:', 'Nha hoàn Tiểu Hi nhìn Tần Dịch nói:',
 'Tần Dịch nhìn Tiểu Hi. Hắn nói:', 'Tần Dịch gật đầu.\nHắn nói:',
 'Tần Dịch gật đầu. Hắn định nói:', 'Tần Dịch gật đầu. Nàng thở dài. Hắn nói:',
 'Tần Dịch gật đầu. Hắn hỏi Tiểu Hi:', 'Nha hoàn nói:',
])
def test_abstain(index,text):
    assert resolve_before(text,index) is None

def test_integration():
    text='Nha hoàn Tiểu Hi khẽ hỏi: “Có chuyện gì?”'
    rows=parse_story(text,known_names=['Tiểu Hi'])
    assert ''.join(r.text for r in rows)==text
    assert next(r for r in rows if r.kind=='dialogue').speaker=='Tiểu Hi'

def test_deictic_owner(index):
    from vnvoice.story_resolution import resolve_after
    assert resolve_after(' Lời nói này của Tần Dịch là thật lòng.',index).speaker=='Tần Dịch'
    for body in [' Lời nói của Tần Dịch là thật lòng.', ' Lời nói này của Tần Dịch và Tiểu Hi là thật lòng.', '\n\nLời nói này của Tần Dịch là thật lòng.', ' Lời nói này của Tần Dịch không phải là thật lòng.']:
        assert resolve_after(body,index) is None

def test_post_integration():
    text='“Ta đã nghĩ kỹ.” Lời nói này của Tần Dịch là thật lòng.'
    rows=parse_story(text,known_names=['Tần Dịch'])
    assert next(r for r in rows if r.kind=='dialogue').speaker=='Tần Dịch'
