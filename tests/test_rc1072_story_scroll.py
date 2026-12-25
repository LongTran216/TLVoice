from test_rc1072_story_layout import method

def test_story_has_independent_scroll_and_no_vertical_stretch():
    code=method('_director_tab')
    assert 'return self._scroll_workspace(w)' in code
    assert 'layout.addStretch(1)' in code
    assert code.count('setMaximumSectionSize(1200)')==2

def test_dynamic_model_names_do_not_set_combo_width():
    code=method('_director_tab')
    for name in ('director_ai_mode','director_memory_mode','director_semantic_model'):
        assert f'{name}.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)' in code
