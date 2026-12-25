from vnvoice.cue_alignment import propose_speech_alignment, propose_adaptive, TimingProposal, validate_selection
from vnvoice.video_tools import Cue
from vnvoice.vietnamese_alignment import AlignedWord as W
import pytest


def test_near_internal_typo():
    cues=[Cue(0,2000,'今天我们一起去学校吧')]
    words=[W('今天我们一起到学校吧',400,1600)]
    assert not propose_adaptive(cues,words)[0]
    p,m=propose_speech_alignment(cues,words)
    assert p==[TimingProposal(0,400,1600)] and m['near_rows']==[0]


def test_two_adjacent_cues_move_as_group():
    cues=[Cue(0,1000,'今天'),Cue(1000,2000,'明天')]
    words=[W('今天',500,1400),W('明天',1500,2400)]
    assert [p.row for p in propose_adaptive(cues,words)[0]]==[1]
    p,m=propose_speech_alignment(cues,words)
    assert len(p)==2 and validate_selection(cues,p)==p
    assert m['exact']==2


def test_protected_neighbor():
    cues=[Cue(0,1000,'今天'),Cue(1000,2000,'明天')]
    words=[W('今天',500,1400),W('明天',1500,2400)]
    assert not propose_speech_alignment(cues,words,{1})[0]


def test_repeated_near_match_rejected():
    cues=[Cue(0,2000,'今天我们一起去学校吧')]
    words=[W('今天我们一起到学校吧',300,900),W('今天我们一起到学校吧',1100,1800)]
    p,m=propose_speech_alignment(cues,words)
    assert not p and m['ambiguous']==1


def test_short_wrong_text_and_outside_duration():
    assert not propose_speech_alignment([Cue(0,1000,'你好')],[W('你们',400,800)])[0]
    assert not propose_speech_alignment([Cue(0,1000,'你好')],[W('你好',500,1400)],duration_ms=1200)[0]


def test_cancel():
    import threading
    event=threading.Event();event.set()
    with pytest.raises(InterruptedError): propose_speech_alignment([Cue(0,1000,'你好')],[W('你好',400,800)],cancel=event)


def test_karaoke_and_locked_rows():
    cues=[Cue(0,2000,'今天我们一起去学校吧')]
    cues[0].karaoke=True
    assert not propose_speech_alignment(cues,[W(cues[0].text,400,1600)])[0]


def test_far_apart_near_match_not_used():
    cues=[Cue(0,2000,'今天我们一起去学校吧')]
    assert not propose_speech_alignment(cues,[W('今天我们一起到学校吧',5000,6000)])[0]


def test_group_conflict_pruning_cascades():
    cues=[Cue(0,1000,'今天'),Cue(1000,2000,'明天'),Cue(2000,3000,'后天')]
    words=[W('今天',500,1400),W('明天',1500,2400),W('后天',2500,3400)]
    assert not propose_speech_alignment(cues,words,locked={2})[0]


def test_unchanged_reason():
    p,m=propose_speech_alignment([Cue(0,1000,'你好')],[W('你好',10,990)])
    assert not p and m['unchanged']==1
