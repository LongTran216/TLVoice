import pytest
from vnvoice.story_retrospective import action_intro
from vnvoice.story_unified import CharacterIndex
from vnvoice.character_director import parse_story

NAMES={'la thiên':'La Thiên','la lâm':'La Lâm','phùng lôi':'Phùng Lôi'}
INDEX=CharacterIndex([],NAMES,include_anchors=False)

@pytest.mark.parametrize('lead,owner',[
 ('Sắc mặt La Lâm biến đổi, đột nhiên quát lớn:', 'La Lâm'),
 ('Ánh mắt La Lâm siết chặt, quát:', 'La Lâm'),
 ('Tinh thần La Thiên chấn động, hạ giọng nói:', 'La Thiên'),
 ('La Thiên đứng dậy, trầm giọng nói:', 'La Thiên'),
 ('La Thiên phẫn nộ quát:', 'La Thiên'),
 ('La Thiên nở nụ cười, lẩm bẩm:', 'La Thiên'),
])
def test_explicit_owner(lead,owner):
    assert action_intro(lead,INDEX,NAMES)==owner
    text=lead+' “Ta hiểu rồi.”'
    rows=parse_story(text,known_names=list(NAMES.values()))
    assert ''.join(r.text for r in rows)==text
    assert next(r for r in rows if r.kind=='dialogue').speaker==owner

@pytest.mark.parametrize('lead',[
 'Sắc mặt La Lâm biến đổi, La Thiên quát lớn:',
 'Sắc mặt La Lâm biến đổi, hắn quát lớn:',
 'Sắc mặt La Lâm biến đổi, muốn quát:',
 'Sắc mặt La Lâm biến đổi, nhìn La Thiên, quát:',
 'Nếu sắc mặt La Lâm biến đổi, quát lớn:',
 'Sắc mặt La Lâm biến đổi, nghe người khác nói:',
])
def test_reject_ambiguous_body_owner(lead):
    assert action_intro(lead,INDEX,NAMES) is None

def test_explicit_body_post():
    text='“Cùng ai cùng một chỗ?” Ánh mắt La Lâm siết chặt, quát.'
    rows=parse_story(text,known_names=list(NAMES.values()))
    assert ''.join(r.text for r in rows)==text
    assert rows[0].speaker=='La Lâm'
