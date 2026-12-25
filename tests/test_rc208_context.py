from vnvoice.speaker_alignment import analyze_review, safe_context, plan_word_regions
from vnvoice.video_tools import Cue
from vnvoice.vietnamese_alignment import AlignedWord as W
from vnvoice.speaker_diarization import SpeakerTurn as T


def test_context_recovers_transition_outside_old_cue(monkeypatch):
    import vnvoice.speaker_diarization as d
    import vnvoice.subtitle_ai as a
    # The second speaker starts at the old cue end, but its word starts
    # slightly earlier and has sufficient duration and speaker support.
    cues=[Cue(1000,2000,'你好好吧')]
    turns=[T(1000,1940,'A'),T(2000,2250,'B')]
    words=[W('你好',1100,1750),W('好吧',1940,2250)]
    monkeypatch.setattr(d,'diarize_video',lambda *a,**k:turns)
    calls=[]
    def full(*a,**k): calls.append(1); return words
    monkeypatch.setattr(a,'transcribe_video',full)
    r=analyze_review('v',cues,[],'zh','small',5,'balanced',0,'sherpa_onnx',adaptive=True)
    assert calls==[1] and len(r.proposals)==1
    assert ''.join(p.text for p in r.proposals[0].parts)==cues[0].text
    assert r.proposals[0].parts[-1].end_ms==2250


def test_context_does_not_steal_neighbor():
    cues=[Cue(1000,2000,'你好'),Cue(2000,3000,'再见')]
    assert safe_context(cues,0)==(750,2000)
    assert safe_context(cues,1)==(2000,3250)
    assert plan_word_regions(cues,{0,1},adaptive=True)==[(750,2000),(2000,3250)]


def test_context_candidate_not_automatic_split(monkeypatch):
    import vnvoice.speaker_diarization as d
    import vnvoice.subtitle_ai as a
    monkeypatch.setattr(d,'diarize_video',lambda *a,**k:[T(1000,2000,'A'),T(2000,2250,'B')])
    monkeypatch.setattr(a,'transcribe_video',lambda *a,**k:[W('你好',1100,1450),W('好吧',1500,1900)])
    r=analyze_review('v',[Cue(1000,2000,'你好好吧')],[],'zh','small',5,'balanced',0,'sherpa_onnx',adaptive=True)
    assert not r.proposals and r.reasons=={'speaker_groups':1}
