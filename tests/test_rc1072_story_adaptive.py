from vnvoice.story_ai_presets import adaptive_budget, review_summary

def test_short_story():
    assert adaptive_budget(0,0)==0
    assert adaptive_budget(3,3)==6

def test_balanced_budget_scales():
    assert adaptive_budget(100,0)==40
    assert adaptive_budget(100,30)==60
    assert adaptive_budget(1000,1000)==100

def test_summary():
    assert 'ngân sách tự động 60 lượt' in review_summary({'adaptive_call_budget':60})
