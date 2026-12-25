from pathlib import Path
import pytest
from vnvoice.video_tools import Cue
from vnvoice.subtitle_dubbing import plan_cue_timing

def test_borrow_silence_without_overlap():
    cues=[Cue(0,1000,'A'),Cue(4000,5000,'B')]
    plan,end=plan_cue_timing(cues,[2000,500],target_duration_ms=5000)
    assert plan[0][2] == 1.0
    assert end == 5000

def test_impossible_cue_reports_error():
    with pytest.raises(ValueError,match='Câu 1'):
        plan_cue_timing([Cue(0,1000,'A')],[5120],target_duration_ms=1000,max_fit_speed=3.0)

def test_checkbox_assets_and_retry_control():
    base=Path(__file__).resolve().parents[1]/'src'/'vnvoice'
    main=(base/'main.py').read_text(encoding='utf8')
    assert '_checkbox_visibility_style()' in main
    assert 'self.video_cues.selectRow(number - 1)' in main
    assert (base/'assets'/'checkbox_on.svg').exists()
    assert (base/'assets'/'checkbox_off.svg').exists()

def test_atomic_audio_output():
    source=(Path(__file__).resolve().parents[1]/'src'/'vnvoice'/'subtitle_dubbing.py').read_text(encoding="utf-8")
    assert 'os.replace(pending, target)' in source
