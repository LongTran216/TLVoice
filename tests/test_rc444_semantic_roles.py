import pytest
from test_rc443_presence import run


def test_memory_object_is_not_present():
    r,f=run('Tô Vân tỉnh dậy. Tô Vân nhớ lại Y Lam.')
    assert r.speaker=='Tô Vân' and r.review=='suggested'
    assert f.observed==('Tô Vân',) and f.mentioned_only==('Y Lam',)


def test_explicit_mental_owner_in_shared_scene():
    r,f=run('Y Lam ngồi xuống. Tô Vân tỉnh dậy. Tô Vân thầm nghĩ.')
    assert r.speaker=='Tô Vân' and f.observed==('Tô Vân','Y Lam')
    assert r.method=='context-perspective-mental-owner'

@pytest.mark.parametrize('tail',['Tô Vân nhớ lại Y Lam, Y Lam chợt nhớ ra.','Tô Vân chưa nhớ lại Y Lam.','Tô Vân nhìn Y Lam thầm nghĩ.','Tô Vân nhớ lại Y Lam đang ngồi.'])
def test_ambiguous_complement(tail):
    r,f=run('Y Lam ngồi xuống. Tô Vân tỉnh dậy. '+tail)
    assert r.speaker=='Chưa xác định'


def test_address_not_thought():
    r,f=run('Y Lam ngồi xuống. Tô Vân tỉnh dậy. Tô Vân thầm nghĩ.','“Ta hỏi ngươi.”')
    assert r.speaker=='Chưa xác định'
