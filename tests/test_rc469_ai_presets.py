from vnvoice.story_ai_presets import PRESETS, review_summary

def test_presets_explicit_budget():
    assert PRESETS == {'fast': (4, 6), 'balanced': (40, 12), 'deep': (100, 12), 'full': (2000, 12)}

def test_summary_distinguishes_checked_and_changed():
    message=review_summary(dict(submitted=12,accepted=2,calls=3,cached_calls=4,remaining_groups=5))
    for value in ('12 câu','2 đề xuất','3 lượt mới','4 lượt khôi phục','5 nhóm'):
        assert value in message

def test_empty_summary():
    assert '0 câu' in review_summary({})
