from vnvoice.character_director import parse_story, infer_delivery

def test_emotion_is_separate_from_speaker():
    source='Tô Diễn lạnh lùng nói: “Ngươi muốn chết sao?”'
    seg=next(s for s in parse_story(source) if s.kind=='dialogue')
    assert seg.speaker == 'Tô Diễn'
    assert 'Lạnh lùng' in infer_delivery(seg,source)
    assert ''.join(s.text for s in parse_story(source)) == source

def test_negation_requires_review():
    source='Tô Diễn không giận nói: “Được.”'
    seg=next(s for s in parse_story(source) if s.kind=='dialogue')
    assert 'kiểm tra' in infer_delivery(seg,source)
