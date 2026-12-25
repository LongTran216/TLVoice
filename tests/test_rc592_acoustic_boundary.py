from vnvoice.cue_alignment import propose_speech_alignment, TimingProposal
from vnvoice.video_tools import Cue
from vnvoice.vietnamese_alignment import AlignedWord as W


def run(spans, words=None, cues=None, **kwargs):
    return propose_speech_alignment(cues or [Cue(0,1000,'你好世界')], words or [W('你好世界',400,1200)],speech_spans=spans,**kwargs)


def test_boundary_extension_requires_review():
    p,m=run([(300,1350)])
    assert p==[TimingProposal(0,300,1350)]
    assert m['boundary_rows']==m['near_rows']==[0]


def test_no_vad_preserves_baseline():
    assert run([])[0]==[TimingProposal(0,400,1200)]


def test_continuous_speech_not_snapped():
    assert run([(0,2000)])[0]==run([])[0]


def test_never_shorten_words():
    assert run([(500,1100)])[0]==run([])[0]


def test_other_word_in_wing():
    assert run([(300,1350)],words=[W('你好世界',400,1200),W('啊',1250,1300)])[0]==run([])[0]


def test_locked_neighbor():
    cues=[Cue(0,1000,'你好世界'),Cue(1250,2000,'下一句')]
    p,m=run([(300,1350)],cues=cues,locked={1})
    assert p==[TimingProposal(0,400,1200)] and not m['boundary_rows']


def test_duration_limit():
    assert run([(300,1350)],duration_ms=1300)[0]==run([],duration_ms=1300)[0]


def test_independent_edge():
    assert run([(390,1350)])[0]==[TimingProposal(0,400,1350)]
