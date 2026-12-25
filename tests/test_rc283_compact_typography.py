from vnvoice.production_caption import vertical_plan

def test_compact_latin_pitch():
    layout=dict(mode='vertical',vertical_max_columns=2,vertical_rows=4,vertical_unit='auto',vertical_gap=0)
    p=vertical_plan('Những vụ án liên quan đến thôn dân',layout,{'font_size':54,'outline':3})
    assert len(p.columns)==2
    assert p.pitch < 54*5
    assert vertical_plan('Những vụ án liên quan đến thôn dân',layout|{'vertical_gap':60},{'font_size':54,'outline':3}).pitch>p.pitch

