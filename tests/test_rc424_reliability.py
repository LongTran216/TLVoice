import pytest
from vnvoice.character_director import parse_story
from vnvoice.story_clause import post_roles, before_roles
from vnvoice.story_unified import CharacterIndex

@pytest.mark.parametrize('separator',[' ','\n','\r\n'])
def test_named_thought(separator):
    text='“Đi thôi.”'+separator+'Tần Dịch không khỏi tiếc nuối nghĩ.'
    rows=parse_story(text,known_names=['Tần Dịch'])
    assert ''.join(r.text for r in rows)==text
    q=next(r for r in rows if r.kind=='dialogue')
    assert (q.speaker,q.subtype)==('Tần Dịch','thought')

@pytest.mark.parametrize('tag',['\n\nTần Dịch thầm nghĩ.','\nTần Dịch thầm nghĩ: ','\nTần Dịch định thầm nghĩ.'])
def test_thought_boundary(tag):
    from vnvoice.character_director import Segment
    from vnvoice.story_perspective import enrich_perspective
    rows=[Segment(0,10,'“Đi thôi.”','dialogue','Chưa xác định','unknown','pending'),Segment(10,10+len(tag),tag,'narration')]
    enrich_perspective(rows,CharacterIndex([],{'tần dịch':'Tần Dịch'}),resolve_owner=True)
    assert rows[0].subtype!='thought' and rows[0].speaker=='Chưa xác định'

@pytest.mark.parametrize('tag',['mở miệng','thản nhiên mở miệng','bỗng nhiên mở miệng'])
def test_speech(tag):
    index=CharacterIndex([],{'tần dịch':'Tần Dịch'})
    assert post_roles(' Tần Dịch '+tag+'.',index).speaker=='Tần Dịch'
    assert before_roles('Tần Dịch '+tag+':',index).speaker=='Tần Dịch'

@pytest.mark.parametrize('tag',['định mở miệng','không mở miệng','chưa mở miệng','mở miệng:'])
def test_no_speech(tag):
    index=CharacterIndex([],{'tần dịch':'Tần Dịch'})
    assert post_roles(' Tần Dịch '+tag+'.',index) is None

def test_incomplete_next_thought_not_previous():
    rows=parse_story('“Đi thôi.”\nTần Dịch thầm nghĩ: ',known_names=['Tần Dịch'])
    assert rows[0].speaker=='Chưa xác định'
