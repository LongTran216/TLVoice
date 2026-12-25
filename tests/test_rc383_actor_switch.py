import pytest
from vnvoice.character_director import parse_story, Segment, retain_confirmed
from vnvoice.story_unified import guard_actor_switch

@pytest.mark.parametrize('actor',['người kia','người còn lại','một người khác','một kẻ khác','người đối diện','đối phương','người bên cạnh'])
def test_other_actor(actor):
    text=f'La Thiên nói: “A.”\nLa Thiên đứng dậy, {actor} khẽ nói: “B.”'
    rows=parse_story(text)
    a,b=[r for r in rows if r.kind=='dialogue']
    assert a.speaker=='La Thiên'
    assert (b.speaker,b.method,b.review)==('Chưa xác định','conflict','pending')
    assert ''.join(r.text for r in rows)==text
    assert all(text[r.start:r.end]==r.text for r in rows)

@pytest.mark.parametrize('body',['La Thiên nhìn người kia rồi nói: ','La Thiên nói với người kia: ','La Thiên đứng dậy, nói: '])
def test_not_subject_switch(body):
    rows=[Segment(0,len(body),body,'narration'),Segment(len(body),len(body)+3,'“A”','dialogue','La Thiên','rule','suggested')]
    guard_actor_switch(rows)
    assert rows[1].speaker=='La Thiên'

@pytest.mark.parametrize('method,review',[('manual','confirmed'),('external-import','suggested'),('structure-system','suggested')])
def test_protected(method,review):
    body='La Thiên đứng dậy, người kia nói: '
    rows=[Segment(0,len(body),body,'narration'),Segment(len(body),len(body)+3,'“A”','dialogue','Mai',method,review)]
    guard_actor_switch(rows)
    assert rows[1].speaker=='Mai'

def test_restore_confirmed():
    text='La Thiên nói: “A.”\nLa Thiên đứng dậy, người kia nói: “B.”'
    rows=parse_story(text);b=[r for r in rows if r.kind=='dialogue'][1]
    retain_confirmed(rows,[(b.start,b.end,b.text,'Mai')])
    guard_actor_switch(rows)
    assert b.speaker=='Mai' and b.review=='confirmed'
