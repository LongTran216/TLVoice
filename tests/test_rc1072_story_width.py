from test_rc1072_story_layout import method

def test_story_horizontal_hints_are_ignored():
    code=method('_director_tab')
    for widget in ('w','self.director_table','self.director_voices'):
        assert f'{widget}.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)' in code

def test_voice_editor_can_shrink():
    code=method('_director_refresh')
    assert 'combo.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)' in code
    assert 'combo.setMinimumWidth(0)' in code
