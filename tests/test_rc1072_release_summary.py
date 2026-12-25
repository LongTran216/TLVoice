from vnvoice.story_ai_presets import review_summary

def test_quality_visible():
    s=review_summary(dict(quality_control=dict(unresolved_before=10,unresolved_after=4),context_recovered_groups=2,targets_skipped_no_ownership=3))
    assert '10 → 4' in s and '2 nhóm phục hồi' in s and '3 câu thiếu bằng chứng' in s

def test_old_report_compatible():
    assert 'Đã xử lý' in review_summary({})
