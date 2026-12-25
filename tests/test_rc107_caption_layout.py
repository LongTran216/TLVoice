from vnvoice.caption_layout import wrap_caption

def test_short_stays_single():
    assert wrap_caption('Càng không thể uống bừa.',len,40)=='Càng không thể uống bừa.'

def test_wrap_no_loss():
    text='Càng không thể uống bừa. Chờ tôi một chút nhé!'
    result=wrap_caption(text,len,23)
    assert '\n' in result
    assert ' '.join(result.split())==text

def test_manual():
    assert wrap_caption('Một\nhai',len,100)=='Một\nhai'

def test_width_not_count():
    measure=lambda t: sum(4 if c=='W' else 1 for c in t)
    assert '\n' in wrap_caption('WWW WWW',measure,15)

def test_long_no_truncation():
    text=' '.join(['word']*300)
    assert wrap_caption(text,len,10)==text
