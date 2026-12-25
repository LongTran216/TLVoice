from dataclasses import dataclass
from vnvoice.subtitle_dubbing import plan_cue_timing, audit_timeline_conflicts

@dataclass
class Cue:
    start_ms:int
    end_ms:int
    text:str='lời thoại'


def test_strict_preserves_start_and_video_end():
    cues=[Cue(0,1000),Cue(1000,2000),Cue(2000,3000)]
    plan,end=plan_cue_timing(cues,[4720,3000,4000],3000,3,'strict')
    assert [p[0] for p in plan]==[0,1000,2000]
    assert end==3000
    assert audit_timeline_conflicts(cues,plan,end)==[]


def test_off_overlaps_are_reported_but_can_be_user_accepted():
    cues=[Cue(0,1000),Cue(1000,2000)]
    plan,end=plan_cue_timing(cues,[1500,500],2000,3,'off')
    assert any('chồng giọng' in x for x in audit_timeline_conflicts(cues,plan,end))
