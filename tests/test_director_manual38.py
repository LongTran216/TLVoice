from vnvoice.character_director import Segment,to_turns

def test_unresolved_narrator_default():
    segments=[Segment(0,3,'A','dialogue','Chưa xác định'),Segment(3,6,'B','narration','Người kể chuyện')]
    turns=to_turns(segments,{'Người kể chuyện':'voice_1'})
    assert len(turns)==2
    assert all(t.voice=='voice_1' for t in turns)
    assert segments[0].speaker=='Chưa xác định'

def test_unresolved_skip():
    segments=[Segment(0,3,'A','dialogue','Chưa xác định'),Segment(3,6,'B','narration','Người kể chuyện')]
    assert len(to_turns(segments,{},unresolved='skip'))==1

def test_unresolved_strict():
    import pytest
    with pytest.raises(ValueError):to_turns([Segment(0,3,'A','dialogue','Chưa xác định')],{},unresolved='error')

def test_manual_speaker_works():
    segments=[Segment(0,3,'A','dialogue','Lan')]
    turns=to_turns(segments,{'Lan':'voice_lan'})
    assert turns[0].voice=='voice_lan'
