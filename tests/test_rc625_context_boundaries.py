import re
import pytest
from vnvoice.narration_intelligence import narration_chunks, prepare_narration

@pytest.mark.parametrize('adaptive',[False,True])
@pytest.mark.parametrize('phrase',['12 ki lô mét','ngày 29 tháng 2 năm 2024','lúc 8 giờ 5 phút','12 km/h','3,14 kg','25 độ C'])
def test_protected_expression(phrase, adaptive):
    for prefix in range(1,30):
        text='a'*prefix+' '+phrase+' rồi về nhà.'
        chunks=narration_chunks(text,25,semantic=True,adaptive=adaptive)
        assert any(phrase in c for c in chunks), (text,chunks)
        assert max(map(len,chunks))<=25
        assert re.sub(r'\s','',text)==re.sub(r'\s','',''.join(chunks))

def test_normalized_date_preserved():
    text='Hẹn gặp bạn ngày 29/02/2024 tại đây.'
    chunks=narration_chunks(text,25,adaptive=True,pronunciation=True)
    assert 'ngày 29 tháng 2 năm 2024' in chunks
    assert re.sub(r'\s','',prepare_narration(text,True))==re.sub(r'\s','',''.join(chunks))

def test_hard_cap_for_tiny_budget():
    text='ngày 29 tháng 2 năm 2024'
    chunks=narration_chunks(text,3,adaptive=True)
    assert max(map(len,chunks))<=3
    assert re.sub(r'\s','',text)==re.sub(r'\s','',''.join(chunks))
