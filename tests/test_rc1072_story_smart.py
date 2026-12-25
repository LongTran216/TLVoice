import ast
from types import SimpleNamespace
from test_rc1072_story_layout import method

def test_one_click_dispatch():
    import textwrap
    ns={}
    exec(textwrap.dedent(method('_director_smart')),ns)
    for mode in ('offline','balanced','deep','full','custom'):
        calls=[]
        obj=SimpleNamespace(director_ai_mode=SimpleNamespace(currentData=lambda:mode),_director_analyze=lambda:calls.append('offline'),_director_understand=lambda:calls.append('ai'))
        ns['_director_smart'](obj)
        assert calls==['offline' if mode=='offline' else 'ai']

def test_default_budget_and_disclosure():
    code=method('_director_tab')
    assert 'self.director_ai_mode.setCurrentIndex(1)' in code
    assert 'self.director_semantic_budget.setValue(40)' in code
    assert "('Phân vai thông minh',self._director_smart)" in code
    assert 'adv.addWidget(self.director_resume_ai)' in code
    assert 'adv.addWidget(_CompactCommandBar(managed))' in code
    assert 'apply_preset()' in code
