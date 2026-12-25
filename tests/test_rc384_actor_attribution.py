import pytest
from vnvoice.character_director import parse_story, Segment
from vnvoice.story_unified import guard_actor_switch, other_actor_tag

@pytest.mark.parametrize('tag', ['mỉm cười nói','lạnh giọng nói','cất tiếng nói','cất giọng hỏi','không nói','chưa nói','định nói','muốn nói','suýt nói','đáp lời','nói rằng','cười lạnh nói','lầm bầm','tự nhủ'])
def test_extended_actor_switch(tag):
    text=f'La Thiên nói: “A.”\nLa Thiên đứng dậy, người kia {tag}: “B.”'
    rows=parse_story(text)
    a,b=[r for r in rows if r.kind=='dialogue']
    assert a.speaker=='La Thiên'
    assert (b.speaker,b.method,b.review)==('Chưa xác định','conflict','pending')
    assert ''.join(r.text for r in rows)==text
    assert all(text[r.start:r.end]==r.text for r in rows)

@pytest.mark.parametrize('tag',['La Thiên nhìn người kia rồi nói: ','La Thiên nói với người kia: ','La Thiên mỉm cười nói: '])
def test_object_and_named_subject(tag):
    assert not other_actor_tag(tag)

def test_truncation_does_not_invent_boundary():
    tag='người kia nói: '
    assert not other_actor_tag('x'*600+tag+' '*(501-len(tag)))
    assert other_actor_tag('x'*600+', '+tag)

def test_cancel():
    from threading import Event
    flag=Event();flag.set()
    with pytest.raises(InterruptedError):
        guard_actor_switch([Segment(0,1,'a','narration')],flag)
