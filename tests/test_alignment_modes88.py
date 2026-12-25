from types import SimpleNamespace
import pytest
from vnvoice.subtitle_dubbing import plan_cue_timing, audit_timeline_conflicts

def cues():
    return [SimpleNamespace(start_ms=0,end_ms=1000), SimpleNamespace(start_ms=3000,end_ms=4000)]

def test_safe_rejects_excessive_speed():
    with pytest.raises(ValueError, match='Câu 1'):
        plan_cue_timing(cues(),[4500,500],5000,3.0,'safe')

def test_custom_can_fit_when_limit_sufficient():
    plan,end=plan_cue_timing(cues(),[4500,500],5000,2.0,'custom')
    assert end==5000 and plan[0][2]==1.5

def test_off_does_not_change_tempo_and_detects_overlap():
    plan,end=plan_cue_timing(cues(),[3500,500],5000,3.0,'off')
    assert plan[0][2]==1.0
    assert audit_timeline_conflicts(cues(),plan,end)

def test_off_rejects_overflow():
    with pytest.raises(ValueError,match='vượt cuối video'):
        plan_cue_timing(cues(),[500,2500],5000,3.0,'off')

def test_invalid_mode():
    with pytest.raises(ValueError,match='không hợp lệ'):
        plan_cue_timing(cues(),[500,500],5000,3.0,'bogus')
