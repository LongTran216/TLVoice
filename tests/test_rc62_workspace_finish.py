import pytest
from vnvoice.premium_visual import FINISHES, workspace_finish_style
from vnvoice.studio_palette import PALETTES
from vnvoice.preferences import save_preferences, load_preferences

@pytest.mark.parametrize('theme', PALETTES)
@pytest.mark.parametrize('finish', FINISHES)
def test_workspace_finish(theme, finish):
    p=PALETTES[theme]
    css=workspace_finish_style(p,finish,100)
    if finish=='matte': assert css==''; return
    assert 'QTabBar::tab:selected:enabled' in css
    assert 'QListWidget#studioNav::item:selected:enabled' in css
    assert 'padding' not in css and 'min-height' not in css and 'QVideo' not in css
    assert workspace_finish_style(p,finish,0)==''

@pytest.mark.parametrize('finish',['enamel','brushed','prism','velvet'])
def test_persistence(tmp_path,finish):
    path=tmp_path/'prefs.json'; save_preferences({'button_finish':finish},path)
    assert load_preferences(path)['button_finish']==finish
