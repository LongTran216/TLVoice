import pytest
from vnvoice.studio_palette import (PALETTES, THEME_NAMES, make_palette, palette_values, studio_palette, accent_text, import_theme, export_theme, progress_fill, media_fill, shell_colors)
from vnvoice.ui_contrast import contrast_ratio
from vnvoice.preferences import load_preferences, save_preferences

@pytest.mark.parametrize('name',list(PALETTES))
def test_palette_readability(name):
    p=PALETTES[name]
    assert name in THEME_NAMES
    for bg in (p.accent,p.accent_pressed,p.accent_hover):
        assert contrast_ratio(accent_text(p.accent),bg)>=4.5
    assert contrast_ratio(p.text,progress_fill(p))>=4.5
    assert contrast_ratio('#ffffff',media_fill(p.accent))>=4.5
    assert p.accent in shell_colors(name)

def test_custom_roundtrip(tmp_path):
    p=PALETTES['obsidian_gold']; file=tmp_path/'theme.json'
    export_theme(file,p); colors=import_theme(file)
    assert colors==palette_values(p)
    prefs=tmp_path/'settings.json'
    save_preferences({'theme':'custom','custom_theme':colors},prefs)
    loaded=load_preferences(prefs)
    assert loaded['theme']=='custom'
    assert studio_palette('custom',loaded['custom_theme'])==p
    assert p.accent in shell_colors('custom',custom=colors)

@pytest.mark.parametrize('bad',['red','#000000; background:red','#123','#zzzzzz'])
def test_invalid_color(bad):
    v=palette_values(PALETTES['dark']);v['accent']=bad
    with pytest.raises(ValueError):make_palette(v)

def test_low_contrast_and_corrupt_import(tmp_path):
    v=palette_values(PALETTES['dark']);v['text']=v['background']
    with pytest.raises(ValueError):make_palette(v)
    p=tmp_path/'bad.json';p.write_text('{"version":1,"colors":{}}')
    with pytest.raises(ValueError):import_theme(p)
    save_preferences({'theme':'custom','custom_theme':v},p)
    assert load_preferences(p)['theme']=='dark'

def test_all_presets_persist(tmp_path):
    for name in PALETTES:
        p=tmp_path/'prefs.json';save_preferences({'theme':name},p)
        assert load_preferences(p)['theme']==name
