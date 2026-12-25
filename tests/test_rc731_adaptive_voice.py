import pytest
from vnvoice.narration_intelligence import narration_chunks

@pytest.mark.parametrize('limit',[20,100,500,900])
def test_exact_boundary(limit):
    # A complete word ends precisely at the cap, with more text following.
    first='a '*(limit//2-1)+'ab'
    text=first+' '+'b'*limit
    assert narration_chunks(text,limit,adaptive=True)==[first,'b'*limit]

@pytest.mark.parametrize('separator',[' ','\t','\u00a0'])
def test_exact_boundary_spaces(separator):
    first='a '*49+'ab'
    assert narration_chunks(first+separator+'b'*100,100,adaptive=True)==[first,'b'*100]

def test_two_chunk_tail_after_sentence():
    first='a '*42+'a. '+'b '*6+'b'
    assert len(first)==100
    text=first+' '+'c'*100
    assert narration_chunks(text,100,adaptive=True)==[first,'c'*100]
