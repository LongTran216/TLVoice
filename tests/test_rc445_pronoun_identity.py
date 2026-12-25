import pytest
from test_rc443_presence import run

@pytest.mark.parametrize('tail',['Hắn nhớ lại Y Lam.','Sau đó, hắn nghĩ đến Y Lam.','Lúc này, hắn tự nhủ.'])
def test_pronoun_mental_complement(tail):
    row,f=run('Tô Vân tỉnh dậy. '+tail)
    assert row.speaker=='Tô Vân' and row.review=='suggested'
    assert f.observed==('Tô Vân',)
    if 'Y Lam' in tail:assert f.mentioned_only==('Y Lam',)

@pytest.mark.parametrize('body', ['Y Lam ngồi xuống. Tô Vân tỉnh dậy. Hắn nhớ lại Y Lam.', 'Tô Vân tỉnh dậy. Hắn chưa nhớ lại Y Lam.', 'Tô Vân tỉnh dậy. Hắn nhớ lại Y Lam đang ngồi.', 'Tô Vân tỉnh dậy. Hắn chợt nhớ ra. Nàng nghĩ đến Y Lam.', 'Tô Vân tỉnh dậy. Một người bước vào. Hắn nhớ lại Y Lam.'])
def test_ambiguous_pronoun(body):
    row,_=run(body)
    assert row.speaker=='Chưa xác định'
