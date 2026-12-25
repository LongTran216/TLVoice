from vnvoice.video_ocr import ocr_quality_warning

def test_report_latin_noise():
    rows=[dict(text=t,confidence=c) for t,c in [('HA MEATS',.24),('CERT ER Renate a',.19),('NEASERATS EY',.18)]]
    assert 'Không tìm thấy chữ Hán' in ocr_quality_warning(rows,'chi_sim+eng')

def test_valid_mixed_and_chinese():
    assert not ocr_quality_warning([dict(text='你好',confidence=.9),dict(text='OK',confidence=.9)],'chi_sim+eng')
    assert not ocr_quality_warning([dict(text='Hello',confidence=.9)],'eng')

def test_empty_and_unknown_confidence():
    assert ocr_quality_warning([], 'chi_sim')
    assert ocr_quality_warning([dict(text='你好',confidence=float('nan'))],'chi_sim')
