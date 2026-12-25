from vnvoice.subtitle_dubbing import plan_cue_timing, audit_timeline_conflicts
from vnvoice.video_tools import Cue, write_ass


def test_strict_fits_long_cue_without_moving_start():
    cues = [Cue(0, 2560, 'Một câu dài'), Cue(2560, 5000, 'Câu sau')]
    plan, end = plan_cue_timing(cues, [4720, 1000], 5000, 3.0, 'strict')
    assert end == 5000
    assert plan[0][0] == 0 and plan[0][2] > 1.8
    assert plan[1][0] == 2560
    assert audit_timeline_conflicts(cues, plan, end) == []


def test_karaoke_effects(tmp_path):
    for mode, tag in [('step', r'\k'), ('sweep', r'\kf'), ('outline', r'\ko')]:
        output = write_ass([Cue(0, 2000, 'Xin chào')], tmp_path / f'{mode}.ass', karaoke=True, karaoke_effect=mode)
        assert tag in output.read_text(encoding='utf-8-sig')
