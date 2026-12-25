import pytest
from vnvoice.character_director import parse_story, Segment
from vnvoice.story_continuity import enrich_continuity
from vnvoice.story_unified import CharacterIndex, UNKNOWN

A,B='La Thiên','Mã Thống'
BASE=f'{A} ngồi một mình trong phòng.\n'
@pytest.mark.parametrize('punct',[',','，','!','！'])
def test_named_address_revokes_solitude(punct):
    text=BASE+f'“{B}{punct} Đã về rồi.”\n“Thật kỳ lạ.”'
    rows=parse_story(text,known_names=[A,B])
    assert ''.join(r.text for r in rows)==text
    assert all(r.method!='context-continuous-speaker' for r in rows if r.kind=='dialogue')

def test_mention_is_not_address():
    text=BASE+f'“Phải tìm {B}.”\n“Thật kỳ lạ.”'
    rows=parse_story(text,known_names=[A,B])
    assert [r.speaker for r in rows if r.kind=='dialogue']==[A,A]

def test_confirmed_unknown_breaks_inheritance():
    rows=[Segment(0,len(BASE),BASE,'narration'),Segment(0,0,'“Thật kỳ lạ.”','dialogue',UNKNOWN,'unknown','confirmed'),Segment(0,0,'\n','narration'),Segment(0,0,'“Phải tìm hiểu.”','dialogue',UNKNOWN,'unknown','pending')]
    index=CharacterIndex([], {n.casefold():n for n in (A,B)},include_anchors=False)
    enrich_continuity(rows,index)
    assert rows[1].speaker==rows[3].speaker==UNKNOWN
    assert rows[1].review=='confirmed'
