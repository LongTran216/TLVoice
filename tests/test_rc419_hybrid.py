import pytest
from vnvoice.character_director import parse_story
from vnvoice.story_semantic import semantic_review
from vnvoice.story_hybrid import supports_citation
from test_rc300_semantic import fixture

@pytest.mark.parametrize('lead,expected',[
 ('Tần Dịch xua tay','Tần Dịch'),('Tiểu Hi có chút khó tin','Tiểu Hi'),
 ('Tần Dịch tức đến nổ phổi, sắc mặt tái nhợt','Tần Dịch'),
 ('Tiểu Hi nhún vai, giọng không mặn không nhạt','Tiểu Hi'),
 ('Tần Dịch định xua tay','Chưa xác định'),('Tần Dịch không xua tay','Chưa xác định'),
 ('Tần Dịch nhìn Tiểu Hi','Chưa xác định'),('Tần Dịch nhớ Tiểu Hi xua tay','Chưa xác định'),
 ('Tần Dịch xua tay với Tiểu Hi','Chưa xác định')])
def test_colon_lead(lead,expected):
    text=lead+': “Đi thôi.”'
    rows=parse_story(text,known_names=['Tần Dịch','Tiểu Hi'])
    assert ''.join(r.text for r in rows)==text
    assert next(r for r in rows if r.kind=='dialogue').speaker==expected

def test_prior_quote_not_evidence():
    text,rows=fixture()
    result,stats=semantic_review(text,rows,endpoint='x',model='x',request=lambda *a:{'speaker_id':0,'evidence':'Lan nói: “Chào.”'})
    assert result==rows and stats['accepted']==0

def test_partial_clause_rejected():
    assert not supports_citation('Lan','Lan',{'Lan':['Lan đáp.']})

def test_no_support_no_model_call():
    text,rows=fixture(); rows.pop(); text=''.join(r.text for r in rows)
    result,stats=semantic_review(text,rows,endpoint='x',model='x',request=lambda *a:pytest.fail('wasted request'))
    assert result==rows and stats['calls']==0
