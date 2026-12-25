import pytest
from vnvoice.character_director import parse_story

NAMES=['La Thiên','Mã Thống','Phùng Lôi']
BASE='La Thiên ngồi một mình trong phòng.\nMã Thống bước vào phòng.\n'
def run(s):
    rows=parse_story(s,known_names=NAMES)
    assert ''.join(r.text for r in rows)==s
    return [r for r in rows if r.kind=='dialogue']

@pytest.mark.parametrize('departed,remaining',[('Mã Thống','La Thiên'),('La Thiên','Mã Thống')])
def test_roster_returns_to_one(departed,remaining):
    rows=run(BASE+departed+' rời đi.\n“Thật kỳ lạ.”\n“Phải tìm hiểu.”')
    assert [r.speaker for r in rows]==[remaining]*2

@pytest.mark.parametrize('barrier',['Một người bước vào.','Phùng Lôi xuất hiện.','***','Nếu Mã Thống rời đi.','Phùng Lôi rời đi.','“Ai đó?”'])
def test_unknown_event_invalidates_roster(barrier):
    assert run(BASE+barrier+'\nMã Thống rời đi.\n“Thật kỳ lạ.”')[-1].method!='context-continuous-speaker'

def test_open_world_not_closed():
    assert run('La Thiên đứng cạnh Mã Thống.\nMã Thống rời đi.\n“Thật kỳ lạ.”')[-1].method!='context-continuous-speaker'

def test_known_mental_reference_not_entry():
    assert run(BASE+'Mã Thống nhớ đến Phùng Lôi.\nMã Thống rời đi.\n“Thật kỳ lạ.”')[-1].speaker=='La Thiên'

def test_multiple_entries_and_exits():
    assert run(BASE+'Phùng Lôi bước vào phòng.\nMã Thống rời đi.\nLa Thiên rời đi.\n“Thật kỳ lạ.”')[-1].speaker=='Phùng Lôi'

def test_two_remaining_no_inheritance():
    assert run(BASE+'Phùng Lôi bước vào phòng.\nMã Thống rời đi.\n“Thật kỳ lạ.”')[-1].method!='context-continuous-speaker'

def test_known_speech_does_not_invalidate_roster():
    assert run(BASE+'Mã Thống nói: “Ta hiểu rồi.”\nMã Thống rời đi.\n“Thật kỳ lạ.”')[-1].speaker=='La Thiên'
