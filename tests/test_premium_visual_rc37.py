import pytest
from vnvoice.premium_visual import FINISHES, stops, button_finish_style
from vnvoice.studio_palette import PALETTES, accent_text
from vnvoice.ui_contrast import contrast_ratio
from vnvoice.preferences import save_preferences, load_preferences

@pytest.mark.parametrize('name',PALETTES)
@pytest.mark.parametrize('finish',FINISHES)
def test_stops(name,finish):
    p=PALETTES[name]
    for base,ink in [(p.accent,accent_text(p.accent)),(p.secondary,p.text)]:
        for state in ('normal','hover','pressed'):
            for _,color in stops(base,ink,finish,100,state):assert contrast_ratio(ink,color)>=4.5
    qss=button_finish_style(p,finish,100,9)
    assert ':pressed:enabled' in qss and 'border-radius: 9px' in qss
    assert 'padding:' not in qss and 'min-height:' not in qss
    assert 'recognitionRole' in button_finish_style(p,finish,scope='recognition')

def test_preferences(tmp_path):
    f=tmp_path/'settings.json';save_preferences({'button_finish':'metal','button_strength':120,'button_radius':2},f)
    p=load_preferences(f);assert (p['button_finish'],p['button_strength'],p['button_radius'])==('metal',100,3)
    save_preferences({'button_finish':'bogus'},f);assert load_preferences(f)['button_finish']=='gloss'
