import pytest
from vnvoice.narration_intelligence import narration_chunks

@pytest.mark.parametrize('limit',[100,500,900])
def test_avoid_third_tail(limit):
    text='a '*(int(limit*.44))+'a. '+'b '*(int(limit*.51))+'b.'
    chunks=narration_chunks(text,limit,adaptive=True)
    assert len(chunks)==2
    assert all(len(c)<=limit for c in chunks)
    assert ' '.join(chunks)==text

def test_preserve_paragraph():
    text='a '*43+'a.\n\n'+'b '*51+'b.'
    chunks=narration_chunks(text,100,adaptive=True)
    assert chunks[0]=='a '*43+'a.'

def test_protected_tail():
    text='a '*42+'a. '+'b '*4+'ngày 29 tháng 2 năm 2024 '+'c '*34+'c.'
    chunks=narration_chunks(text,100,adaptive=True)
    assert any('ngày 29 tháng 2 năm 2024' in c for c in chunks)
    assert ' '.join(chunks)==text
    assert max(map(len,chunks))<=100
