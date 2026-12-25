import pytest
from threading import Event
from vnvoice.character_director import Segment, parse_story, to_turns, story_evidence
from vnvoice.story_global import enrich_global
from vnvoice.story_structure import content_type

def sample(before, quote='"Đi thôi."', after=''):
    text=before+quote+after
    rows=[Segment(0,len(before),before,'narration','Người kể chuyện','rule','confirmed'),Segment(len(before),len(before)+len(quote),quote,'dialogue','Chưa xác định','unknown','pending')]
    if after:rows.append(Segment(len(before)+len(quote),len(text),after,'narration','Người kể chuyện','rule','confirmed'))
    return text,rows

@pytest.mark.parametrize('before,expected,kind',[
 ('La Thiên buông thõng tay, nhún vai nói: ','La Thiên','dialogue'),
 ('Nội tâm La Thiên như núi lửa phun trào, thầm nghĩ: ','La Thiên','thought'),
 ('La Thiên hấp tấp chạy đến bên Mã Thống, thầm nghĩ trong lòng: ','La Thiên','thought'),
 ('La Thiên buông tay, Mã Thống đứng dậy, nói: ','Chưa xác định','dialogue'),
 ('La Thiên buông tay, cô gái đứng dậy, nói: ','Chưa xác định','dialogue'),
 ('La Thiên buông tay, chưa nói: ','Chưa xác định','dialogue'),
 ('La Thiên buông tay, hắn nhìn nàng, nói: ','Chưa xác định','dialogue'),
])
def test_global_attribution(before,expected,kind):
    text,rows=sample(before)
    enrich_global(text,rows,{'la thiên':'La Thiên','mã thống':'Mã Thống'})
    assert rows[1].speaker==expected
    assert content_type(rows[1])==kind
    assert ''.join(r.text for r in rows)==text
    assert ''.join(''.join(t.text.split()) for t in to_turns(rows,{}))==''.join(text.split())
    if expected!='Chưa xác định':
        assert rows[1].review=='suggested'
        assert story_evidence(rows[1])[0]=='Đối chiếu toàn truyện'

def test_global_does_not_overwrite_confirmed_or_conflict():
    for method,review in [('manual','confirmed'),('conflict','pending')]:
        text,rows=sample('La Thiên buông tay, nói: ')
        rows[1].method=method;rows[1].review=review
        enrich_global(text,rows,{'la thiên':'La Thiên'})
        assert rows[1].method==method

def test_global_cancel():
    text,rows=sample('La Thiên buông tay, nói: ')
    event=Event();event.set()
    with pytest.raises(InterruptedError):enrich_global(text,rows,{'la thiên':'La Thiên'},event)

def test_real_pattern_integrated():
    text='La Thiên hấp tấp chạy đến bên Mã Thống, thầm nghĩ trong lòng: "Cái này coi như là giao nhiệm vụ rồi chứ?"'
    rows=parse_story(text,known_names=['La Thiên','Mã Thống'])
    assert next(r for r in rows if r.kind=='dialogue').speaker=='La Thiên'
