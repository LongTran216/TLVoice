import pytest
from test_rc443_presence import run

@pytest.mark.parametrize('quote',['“Chẳng lẽ là vậy?”','“Không thể nào!”','“Y Lam đã đi đâu?”'])
def test_explicit_named_thought_without_first_person(quote):
    row,_=run('Y Lam ngồi xuống. Tô Vân thầm nghĩ:',quote)
    assert row.speaker=='Tô Vân' and row.review=='suggested'

def test_pronoun_thought():
    row,_=run('Tô Vân tỉnh dậy. Hắn tự hỏi:', '“Chuyện gì xảy ra?”')
    assert row.speaker=='Tô Vân'

@pytest.mark.parametrize('lead',['Tô Vân chưa thầm nghĩ:', 'Tô Vân nhìn Y Lam thầm nghĩ:', 'Tô Vân tỉnh dậy. Một người bước vào. Hắn tự hỏi:', 'Tô Vân tỉnh dậy. Tô Vân rời đi. Tô Vân thầm nghĩ:'])
def test_ambiguous_or_unreal(lead):
    row,_=run(lead,'“Chuyện gì xảy ra?”')
    assert row.speaker=='Chưa xác định'
