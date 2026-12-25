from vnvoice.cue_alignment import propose, TimingProposal
from vnvoice.video_tools import Cue
from vnvoice.vietnamese_alignment import AlignedWord as W


def test_chinese_word_boundaries():
    assert propose([Cue(0,2000,'你好，世界',speaker='Nam')],[W('你好',400,800),W('世界',850,1200)]) == [TimingProposal(0,400,1200)]


def test_ambiguous_and_locked():
    cue=Cue(0,2000,'xin chào')
    words=[W('xin chào',300,600),W('xin chào',900,1300)]
    assert not propose([cue],words)
    assert not propose([cue],words[:1],{0})


def test_gap_and_wrong_text():
    assert not propose([Cue(0,3000,'xin chào')],[W('xin',100,300),W('chào',1500,1800)])
    assert not propose([Cue(0,3000,'xin chào')],[W('hello',100,500)])


def test_neighbor_guard():
    assert not propose([Cue(0,1000,'你好'),Cue(1000,2000,'世界')],[W('你好',900,1200)])


def test_collision():
    assert not propose([Cue(0,1000,'你好'),Cue(2000,3000,'好人')],[W('你',400,800),W('好',1100,1400),W('人',1700,2400)])
