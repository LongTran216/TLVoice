import pytest
from vnvoice.character_director import parse_story
from vnvoice.story_retrospective import action_intro, completion_owner
from vnvoice.story_unified import CharacterIndex

KNOWN={'la thiên':'La Thiên','mã thống':'Mã Thống','phùng lôi':'Phùng Lôi'}
IDX=CharacterIndex([],KNOWN,include_anchors=False)

@pytest.mark.parametrize('lead',[
    'La Thiên chân phải đạp mạnh, nhảy vọt lên, trực tiếp rơi xuống, cười dữ tợn nói:',
    'La Thiên nở nụ cười, trong lòng nói:',
    'Ngay cả La Thiên cũng vẻ mặt giận dữ, hung hăng nói:',
    'La Thiên khinh thường cười, tiến lên một bước nói:',
])
def test_action_chain(lead):
    assert action_intro(lead,IDX,KNOWN)=='La Thiên'
    text=lead+' “Ta hiểu rồi.”'
    rows=parse_story(text,known_names=list(KNOWN.values()))
    assert ''.join(r.text for r in rows)==text
    assert next(r for r in rows if r.kind=='dialogue').speaker=='La Thiên'

@pytest.mark.parametrize('lead',[
    'La Thiên nở nụ cười, Mã Thống tiến lên nói:',
    'La Thiên nở nụ cười, nàng hung hăng nói:',
    'La Thiên nở nụ cười, muốn nói:',
    'Nếu La Thiên nở nụ cười, tiến lên nói:',
])
def test_action_chain_rejects_switch_or_hypothesis(lead):
    assert action_intro(lead,IDX,KNOWN) is None

@pytest.mark.parametrize('after,expected',[
    ('\nLa Thiên vừa nói xong.\nHắn đứng dậy.','La Thiên'),
    ('\nChưa đợi Phùng Lôi nói xong, La Thiên đứng dậy.','Phùng Lôi'),
    ('\nLa Thiên vừa nói xong: ',None),
    ('\n***\nLa Thiên vừa nói xong.',None),
    ('\nLa Thiên chưa nói xong.',None),
    ('\nLa Thiên định nói xong.',None),
])
def test_completion(after,expected):
    assert completion_owner(after,IDX,KNOWN)==expected

def test_completion_in_pipeline():
    text='“Ta hiểu rồi.”\nLa Thiên vừa nói xong.\nHắn đứng dậy.'
    rows=parse_story(text,known_names=list(KNOWN.values()))
    assert ''.join(r.text for r in rows)==text
    assert rows[0].speaker=='La Thiên'
