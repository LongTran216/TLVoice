from vnvoice.ui_contrast import readable_foreground,contrast_ratio
from vnvoice.preferences import load_preferences,save_preferences

def test_contrast():
    assert contrast_ratio('#ffffff','#000000')>20
    assert readable_foreground('#111111','#0b1324','#ffffff')=='#ffffff'
    assert readable_foreground('#eeeeee','#0b1324','#ffffff')=='#eeeeee'

def test_preferences_dont_store_secrets(tmp_path):
    p=tmp_path/'settings.json'
    save_preferences({'theme':'dark','ai_provider':'gemini','api_key':'SECRET'},p)
    assert 'SECRET' not in p.read_text(encoding="utf-8")
    assert load_preferences(p)['ai_provider']=='gemini'
