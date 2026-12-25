from vnvoice.preferences import load_preferences, save_preferences
from vnvoice.subtitle_quality import audit_cues
from vnvoice.video_tools import Cue

def test_creative_theme_persistence(tmp_path):
    f=tmp_path/'settings.json'
    settings=load_preferences(f)
    settings['theme']='creative'
    save_preferences(settings,f)
    assert load_preferences(f)['theme']=='creative'

def test_subtitle_audit():
    cues=[Cue(0,1000,'Hello'),Cue(900,1100,'x'*100)]
    issues=audit_cues(cues)
    assert any('Chồng thời gian' in item[2] for item in issues)
    assert any('Tốc độ đọc' in item[2] for item in issues)

def test_subtitle_audit_clean():
    assert audit_cues([Cue(0,3000,'Xin chào')]) == []
