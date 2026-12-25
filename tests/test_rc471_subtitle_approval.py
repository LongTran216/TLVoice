from vnvoice.subtitle_review_apply import plan_approved, PRESETS
from vnvoice.video_tools import Cue

def proposal(i=1, **kw):
    return dict(id=i,start_ms=0,end_ms=1000,quote='hello',replacement='hi',**kw)

def test_explicit_approval_only():
    cues=[Cue(0,1000,'hello world')]
    assert plan_approved(cues,[proposal()],[]) == []
    assert plan_approved(cues,[proposal()],[1]) == [(0,'hi world')]
    assert cues[0].text == 'hello world'

def test_protected_and_stale():
    cues=[Cue(0,1000,'hello')]
    assert not plan_approved(cues,[proposal()],[1],[0])
    assert not plan_approved([Cue(1,1000,'hello')],[proposal()],[1])
    assert not plan_approved([Cue(0,1000,'hello',speaker='A')],[proposal()],[1])
    assert not plan_approved([Cue(0,1000,'hello',karaoke=True)],[proposal()],[1])

def test_duplicate_and_ambiguous():
    assert not plan_approved([Cue(0,1000,'hello')],[proposal(),proposal()],[1])
    assert not plan_approved([Cue(0,1000,'hello hello')],[proposal()],[1])

def test_presets():
    assert list(PRESETS.values()) == [(4,6),(40,8),(100,12)]
