import pytest
from vnvoice.cue_alignment import propose_adaptive, validate_selection, TimingProposal
from vnvoice.video_tools import Cue
from vnvoice.vietnamese_alignment import AlignedWord as W


def fixture():
    cues=[Cue(i*1000,i*1000+800,t) for i,t in enumerate(['你好','世界','再见','朋友'])]
    words=[W(c.text,c.start_ms+600,c.end_ms+600) for c in cues]
    return cues,words


def test_global_offset_and_atomic_selection():
    cues,words=fixture()
    p,m=propose_adaptive(cues,words)
    assert m['mode']=='global_offset' and m['estimated_offset_ms']==600
    assert len(p)==4
    assert validate_selection(cues,p)==p
    with pytest.raises(ValueError): validate_selection(cues,p[:1])


def test_no_extrapolation_and_locked():
    cues,words=fixture()
    p,m=propose_adaptive(cues,words[:3],locked={3})
    assert m['mode']=='local'
    assert all(x.row!=3 for x in p)


def test_ambiguous_anchor():
    cues,words=fixture()
    p,m=propose_adaptive(cues,words+[W('你好',8000,8800),W('世界',9000,9800)])
    assert m['mode']=='local'


def test_selection_protection():
    cues,_=fixture()
    with pytest.raises(ValueError): validate_selection(cues,[TimingProposal(0,0,900)],{0})
    with pytest.raises(ValueError): validate_selection(cues,[TimingProposal(3,3000,5000)],duration_ms=4000)


def test_karaoke_protection():
    cues=[Cue(0,2000,r'{\k20}你好')]
    assert not propose_adaptive(cues,[W('你好',400,1200)])[0]


def test_drift_exact_anchors():
    cues=[Cue(i*10000,i*10000+800,t) for i,t in enumerate(['你好','世界','再见','朋友','今天'])]
    words=[W(c.text,c.start_ms+300+i*200,c.end_ms+300+i*200) for i,c in enumerate(cues)]
    p,m=propose_adaptive(cues,words)
    assert m['mode']=='global_drift' and m['drift_ms_per_min']==1200
    assert len(p)==5 and validate_selection(cues,p)==p


def test_karaoke_flag_and_iterator():
    cues,words=fixture()
    cues[0].karaoke=True
    p,_=propose_adaptive(cues,iter(words))
    assert all(x.row!=0 for x in p)
