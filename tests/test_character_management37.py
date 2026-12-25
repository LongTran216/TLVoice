from vnvoice.character_director import (project_db,add_character,list_characters,rename_character,delete_character,save_alias,apply_aliases,Segment,plausible_name,ai_provider_request)
from vnvoice.preferences import DEFAULTS,save_preferences,load_preferences

def test_manual_character_crud(tmp_path):
    with project_db(tmp_path/'p.sqlite') as db:
        add_character(db,'Vương Dạ')
        assert ('Vương Dạ','') in list_characters(db)
        save_alias(db,'Tiểu Dạ','Vương Dạ')
        rename_character(db,'Vương Dạ','Vương Dạ mới')
        assert ('Vương Dạ mới','') in list_characters(db)
        assert dict(db.execute('SELECT alias,canonical FROM aliases'))['Tiểu Dạ']=='Vương Dạ mới'
        delete_character(db,'Vương Dạ mới')
        assert not list_characters(db)

def test_aliases():
    segments=[Segment(0,2,'hi','dialogue','Tiểu Dạ')]
    apply_aliases(segments,{'Tiểu Dạ':'Vương Dạ'})
    assert segments[0].speaker=='Vương Dạ'

def test_bad_character_names():
    assert not plausible_name('vội vàng')
    assert not plausible_name('trưởng lão đại hờ hững')
    assert plausible_name('Hạ Bình Sinh')

def test_ai_settings(tmp_path):
    values=DEFAULTS.copy();values['ai_provider']='gemini';values['ai_model_gemini']='gemini-2.5-flash'
    save_preferences(values,tmp_path/'prefs.json')
    loaded=load_preferences(tmp_path/'prefs.json')
    assert loaded['ai_provider']=='gemini'
    assert 'api_key' not in (tmp_path/'prefs.json').read_text(encoding="utf-8")
