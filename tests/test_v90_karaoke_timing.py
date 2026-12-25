from vnvoice.video_tools import karaoke_word_durations, _karaoke_text

def test_karaoke_sum_matches_duration():
    d = karaoke_word_durations('Xin chào các bạn', 2500)
    assert len(d) == 4 and sum(d) == 250

def test_karaoke_empty():
    assert karaoke_word_durations('   ', 1000) == []

def test_sweep_ass_tags():
    s = _karaoke_text('Xin chào', 1000, 'sweep')
    assert s.count('\\kf') == 2
