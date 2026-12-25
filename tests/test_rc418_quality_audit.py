import pytest
from vnvoice.character_director import parse_story
from vnvoice.story_adaptive import evaluate
from test_rc417_adaptive import fixture,S

@pytest.mark.parametrize('text,expected,subtype',[
 ('Tần Dịch buột miệng: “Đi tới.”','Tần Dịch','dialogue'),
 ('Bị đôi mắt sáng như sao của nàng nhìn chằm chằm, Tần Dịch buột miệng: “Đi tới.”','Tần Dịch','dialogue'),
 ('Bị ánh mắt của Tiểu Hi nhìn chằm chằm, Tần Dịch hỏi: “Sao?”','Tần Dịch','dialogue'),
 ('Tần Dịch định buột miệng: “Đi tới.”','Chưa xác định','dialogue'),
 ('Tần Dịch không buột miệng: “Đi tới.”','Chưa xác định','dialogue'),
 ('“Đi thôi.” Tần Dịch tiếc nuối nghĩ.','Tần Dịch','thought'),
 ('“Đi thôi.” Ý nghĩ này vừa lóe lên trong đầu.','Chưa xác định','thought'),
])
def test_audit_cases(text,expected,subtype):
    rows=parse_story(text,known_names=['Tần Dịch','Tiểu Hi'])
    assert ''.join(r.text for r in rows)==text
    quote=next(r for r in rows if r.kind=='dialogue')
    assert (quote.speaker,quote.subtype)==(expected,subtype)

def test_external_evaluation_rejected():
    rows,p=fixture();rows[0].method='external-import'
    with pytest.raises(ValueError):evaluate(S,rows,p)

def test_fronted_location_speech():
    rows=parse_story('Một bên, Tần Minh nói giọng quái gở: “Đi thôi.”',known_names=['Tần Minh'])
    assert rows[-1].speaker=='Tần Minh'

def test_audit_offsets():
    from AUDIT_STORY_QUALITY import audit
    rows,p=fixture(); report=audit(S,rows,p)
    assert report['assigned']==2 and report['eligible']==3
    assert report['unresolved'][0]['start']==10
    assert report['evaluation']['correct']==1
    rows[0].text='bad'
    with pytest.raises(ValueError):audit(S,rows)
