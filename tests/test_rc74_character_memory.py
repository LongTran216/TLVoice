from types import SimpleNamespace as C
import pytest
from vnvoice.character_memory import save,load,match,regions,vectors


def test_roundtrip(tmp_path):
    p=tmp_path/'series.json'; save(p,'A','voice','model',[[1,0],[1,.02]])
    assert match([[1,0],[1,.01]],load(p),'model')[1:] == ('A','voice')
    assert match([[1,0],[1,.01]],load(p),'other') is None
    assert match([[0,1],[.01,1]],load(p),'model') is None


def test_ambiguity(tmp_path):
    p=tmp_path/'series.json'
    for n in ('A','B'): save(p,n,'','m',[[1,0],[1,.01]])
    assert match([[1,0],[1,.01]],load(p),'m') is None

@pytest.mark.parametrize('v',[[[1,0]],[[0,0],[0,0]],[[1,0],[0,1]],[[float('nan'),0],[1,0]]])
def test_invalid(v):
    with pytest.raises(ValueError): vectors(v)


def test_regions():
    c=[C(start_ms=0,end_ms=2000,speaker='A'),C(start_ms=3000,end_ms=5000,speaker='A'),C(start_ms=4000,end_ms=4800,speaker='B'),C(start_ms=6000,end_ms=10000,speaker='A')]
    assert regions(c,'A',{0,1,3})==[(100,1900),(6500,9500)]
    assert regions(c,'A',{0})==[(100,1900)]
