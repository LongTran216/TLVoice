import pytest
from vnvoice.story_events import analyze_events
from vnvoice.story_clause import before_roles, enrich_clauses
from vnvoice.story_unified import CharacterIndex, UNKNOWN
from vnvoice.character_director import Segment
IDX=CharacterIndex([], {n.casefold():n for n in ['Tần Dịch','Tiểu Hi','Tần Chiếu','Tần Minh','Tần Trinh']},include_anchors=False)
@pytest.mark.parametrize('text,actor',[
('Nhìn bóng lưng Tần Dịch càng lúc càng xa, nha hoàn Tiểu Hi tay nắm chặt chuôi kiếm, không nhịn được hỏi:', 'Tiểu Hi'),
('Tần Dịch nhìn Tiểu Hi, Tiểu Hi đáp:', 'Tiểu Hi'),
('Tần Dịch định nói, nhưng Tiểu Hi đáp:', 'Tiểu Hi'),
('Tần Dịch nhớ tới Tần Minh, rồi Tiểu Hi hỏi:', 'Tiểu Hi'),
('Tần Chiếu, người lớn tuổi hơn một chút, thấy Tần Dịch không nói gì, cười như không cười nói:', 'Tần Chiếu'),
('Tần Trinh sốt ruột, liên tục giậm chân, gắt gỏng:', 'Tần Trinh'),
])
def test_events(text,actor):
    events,roles=analyze_events(text,IDX); assert roles and roles.speaker==actor
    assert events[-1].actor==actor and events[-1].modality=='actual'
    assert before_roles(text,IDX).speaker==actor
@pytest.mark.parametrize('text',[
'Tần Dịch nhìn Tiểu Hi nói:', 'Tần Dịch định nói, nói:', 'Tần Dịch nhìn Tiểu Hi, nàng đáp:',
'Tần Dịch nhìn Tiểu Hi, gật đầu:', 'Nhìn Tần Dịch, nói:', 'Tần Dịch nhìn Tiểu Hi, thầm nghĩ:',
'Tần Dịch nhìn Tiểu Hi, không nói:', 'Tần Dịch nhìn Tiểu Hi, Tiểu Hi hỏi.',
'Tần Dịch nhớ tới Tần Minh từng nói, hỏi:', 'Tần Dịch nhìn Tiểu Hi, một người khác nói:',
])
def test_abstain(text): assert analyze_events(text,IDX)[1] is None

def test_protection():
    text='Nhìn bóng lưng Tần Dịch càng lúc càng xa, nha hoàn Tiểu Hi tay nắm chặt chuôi kiếm, không nhịn được hỏi: '
    rows=[Segment(0,len(text),text,'narration','Người kể chuyện','rule','confirmed'),Segment(len(text),len(text)+3,'“A”','dialogue','Tần Dịch','manual','confirmed')]
    enrich_clauses(rows,IDX); assert rows[1].speaker=='Tần Dịch'
    rows[1].speaker,rows[1].method,rows[1].review=UNKNOWN,'unknown','pending'
    enrich_clauses(rows,IDX); assert rows[1].speaker=='Tiểu Hi'

def test_negated_action_is_not_negated_speech():
    events,roles=analyze_events('Tần Dịch không quay đầu lại, hai tay đút túi quần, miệng thản nhiên nói ra ba chữ:',IDX)
    assert roles.speaker=='Tần Dịch' and not roles.blocked
    assert events[0].modality=='actual'

def test_observation_target_is_not_speaker():
    events,roles=analyze_events('Tần Dịch nhìn Tiểu Hi, rồi hỏi:',IDX)
    assert roles.speaker=='Tần Dịch' and roles.listener is None and 'Tiểu Hi' in roles.mentioned
    assert events[0].target=='Tiểu Hi'
