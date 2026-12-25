from vnvoice.speaker_alignment import propose_splits, analyze_review
from vnvoice.video_tools import Cue
from vnvoice.vietnamese_alignment import AlignedWord as W
from vnvoice.speaker_diarization import SpeakerTurn as T
from collections import Counter

def test_boundary_recovery():
    c=[Cue(1000,2000,'你好？ 我来了。')]
    w=[W('你好，',900,1350),W('我来了。',1450,2050)]
    t=[T(850,1400,'A'),T(1450,2100,'B')]
    assert not propose_splits(c,w,t,punctuation=True)
    p=propose_splits(c,w,t,punctuation=True,adaptive=True)[0]
    assert ''.join(x.text for x in p.parts)==c[0].text
    assert (p.parts[0].start_ms,p.parts[-1].end_ms)==(900,2050)
    assert not propose_splits([Cue(0,950,'前面'),*c],w,t,punctuation=True,adaptive=True)

def test_short_chinese():
    c=[Cue(0,2000,'好，你说。')]; w=[W('好',100,500),W('你说',650,1500)]; t=[T(0,550,'A'),T(600,2000,'B')]
    assert propose_splits(c,w,t,punctuation=True,adaptive=True)
    assert not propose_splits(c,[W('好',100,250),w[1]],t,punctuation=True,adaptive=True)

def test_separate_reasons(monkeypatch):
    import vnvoice.speaker_diarization as d
    import vnvoice.subtitle_ai as a
    monkeypatch.setattr(d,'diarize_video',lambda *a,**k:[T(0,1000,'A'),T(4000,4200,'B')])
    monkeypatch.setattr(a,'transcribe_video',lambda *a,**k: (_ for _ in ()).throw(AssertionError('no ASR')))
    r=analyze_review('v',[Cue(0,1000,'你好'),Cue(2000,3000,'你好'),Cue(4000,5000,'你好')],[],'zh','small',5,'balanced',0,'sherpa_onnx',adaptive=True)
    assert r.reasons=={'single_speaker':1,'missing_speaker':1,'weak_single_speaker':1}

def test_repeated_match_rejected():
    c=[Cue(1000,2000,'你好')]; w=[W('你',800,1000),W('好',1000,1200),W('你',1400,1600),W('好',1600,1900)]; t=[T(700,1300,'A'),T(1400,2000,'B')]; d=Counter()
    assert not propose_splits(c,w,t,punctuation=True,adaptive=True,diagnostics=d)
    assert d['ambiguous_text']==1

def test_overlap_only_between_words():
    c=[Cue(0,2000,'你好？ 我来了。')]; w=[W('你好，',100,800),W('我来了。',1000,1800)]
    t=[T(0,950,'A'),T(850,2000,'B')]
    assert not propose_splits(c,w,t,punctuation=True)
    assert propose_splits(c,w,t,punctuation=True,adaptive=True)
    assert not propose_splits(c,w,[T(0,1000,'A'),T(750,2000,'B')],punctuation=True,adaptive=True)

def test_neighbor_gap_not_shared():
    c=[Cue(0,1000,'你好再见'),Cue(1200,2300,'开始结束')]
    w=[W('你好',100,400),W('再见',500,1150),W('开始',1150,1600),W('结束',1700,2200)]
    t=[T(0,450,'A'),T(450,1150,'B'),T(1150,1650,'A'),T(1650,2300,'B')]
    p=propose_splits(c,w,t,punctuation=True,adaptive=True)
    assert [x.row for x in p]==[1]
